import json
import random
import time
from collections import Counter
from contextlib import asynccontextmanager
from threading import Event, Thread
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints, model_validator
from starlette.concurrency import run_in_threadpool

from . import ads, comfy, image_edit, library, review, store, studio, vision, worker
from .config import DATA, MAX_IMAGES, MAX_UPLOAD, STYLES
from .uploads import FORMATS, InvalidUpload, prepare_image

ImageStyle = Literal["travertine", "noir", "botanical", "gallery"]
ProductName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ShotType = Literal["hero", "front", "side", "rear", "three_quarter", "top", "detail", "section", "usage"]
ReferenceView = Literal["front", "side", "rear", "three_quarter", "top", "detail", "section"]


class Reference(BaseModel):
    upload_id: UUID
    view: ReferenceView | None = None


class BatchRequest(BaseModel):
    upload_id: UUID
    product: ProductName
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    styles: list[ImageStyle] = Field(default_factory=lambda: ["travertine"], min_length=1, max_length=len(STYLES))
    count_per_style: int = Field(default=1, ge=1, le=MAX_IMAGES)
    prompt: str = Field(default="", max_length=2000)
    negative_prompt: str = Field(default="", max_length=2000)
    seed: int | None = Field(default=None, ge=0, le=2**32 - 1)
    workflow: Literal["legacy", "studio", "qwen_edit"] = "legacy"
    source_floor: int | None = Field(default=None, ge=10, le=100)
    shot: ShotType = "hero"
    reference_view: ReferenceView | None = None
    additional_references: list[Reference] = Field(default_factory=list, max_length=3)
    allow_paid: bool = False

    @model_validator(mode="after")
    def validate_batch(self):
        if len(set(self.styles)) != len(self.styles):
            raise ValueError("Styles must be distinct.")
        if len(self.styles) * self.count_per_style > MAX_IMAGES:
            raise ValueError(f"A batch may contain up to {MAX_IMAGES} images.")
        return self


@asynccontextmanager
async def lifespan(_app):
    store.initialize()
    with store.connect() as db:
        db.execute("UPDATE ad_exports SET status='failed',error='服务重启，请重新导出。' WHERE status='running'")
    stop = Event()
    thread = Thread(target=worker.run, args=(stop,), name="comfy-worker", daemon=True)
    thread.start()
    reviewer = Thread(target=review.run, args=(stop,), name="review-worker", daemon=True)
    reviewer.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=32)
        reviewer.join(timeout=3)


app = FastAPI(title="AI Product Image Studio", version="0.3.0", lifespan=lifespan)
app.include_router(library.router)
app.include_router(vision.router)
app.include_router(review.router)
app.include_router(ads.router)


@app.get("/api/health")
def health():
    try:
        comfy.read_json("/queue")
    except (OSError, ValueError, comfy.ComfyRejected):
        return {"api": "ok", "comfyui": "unavailable"}
    return {"api": "ok", "comfyui": "connected"}


@app.get("/api/styles")
def list_styles():
    return [{"id": style, "prompt": prompt} for style, prompt in STYLES.items()]


def cloud_remaining(db):
    reserved = db.execute("""
        SELECT COUNT(*) FROM attempts a JOIN items i ON i.id=a.item_id
        JOIN image_edit_jobs e ON e.batch_id=i.batch_id
    """).fetchone()[0]
    return max(0, image_edit.trial_limit() - reserved)


@app.get("/api/image-edit/status")
def image_edit_status():
    with store.connect() as db:
        enabled = bool(image_edit.settings())
        return {"enabled": enabled, "model": image_edit.MODEL,
                "remaining": cloud_remaining(db) if enabled else 0, "price_per_image_cny": "0.25"}


def upload_path(upload_id):
    return next((p for p in (DATA / "uploads").glob(str(upload_id) + ".*") if p.suffix in (".png", ".jpg")), None)


@app.post(
    "/api/uploads",
    status_code=201,
    openapi_extra={"requestBody": {"required": True, "content": {
        mime: {"schema": {"type": "string", "format": "binary"}}
        for mime in ("application/octet-stream", "image/png", "image/jpeg", "image/webp")
    }}},
)
async def upload(request: Request):
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "图片超过 12 MiB，请压缩后再试。")
        content.extend(chunk)
    if not content:
        raise HTTPException(422, "图片文件为空，请重新选择图片。")
    try:
        image, source_format, stored_format = await run_in_threadpool(prepare_image, content)
    except InvalidUpload as error:
        raise HTTPException(error.status, str(error)) from error
    extension, mime = FORMATS[stored_format]
    upload_id = str(uuid4())
    await run_in_threadpool((DATA / "uploads" / (upload_id + extension)).write_bytes, image)
    return {"id": upload_id, "bytes": len(content), "media_type": mime, "source_format": source_format}


def batch_view(db, batch_id):
    batch = db.execute("SELECT id, product, category, created, workflow FROM batches WHERE id=?", (batch_id,)).fetchone()
    if batch is None:
        raise HTTPException(404, "Batch not found.")
    items = [dict(row) for row in store.current_items(db, batch_id)]
    edit = db.execute("SELECT shot, provenance, refs FROM image_edit_jobs WHERE batch_id=?", (batch_id,)).fetchone()
    counts = Counter(item["status"] for item in items)
    settled = counts["succeeded"] + counts["failed"] + counts["uncertain"]
    decided = counts["succeeded"] + counts["failed"]
    for item in items:
        if item["status"] == "succeeded":
            item["image_url"] = f"/api/images/{item['prompt_id']}"
    return {
        **dict(batch), "items": items, "counts": counts, "total": len(items),
        "settled": settled, "percent": round(100 * settled / len(items)),
        "done": settled == len(items), "provider": image_edit.MODEL if edit else "local_comfyui",
        "api_charged": None if edit else False,
        **({"shot": edit["shot"], "provenance": edit["provenance"],
            "reference_count": len(json.loads(edit["refs"]))} if edit else {}),
        "success_rate": counts["succeeded"] / decided if decided else None,
    }


@app.post("/api/batches", status_code=202)
def create_batch(payload: BatchRequest):
    path = upload_path(payload.upload_id)
    if path is None:
        raise HTTPException(404, "Upload not found.")
    batch = str(uuid4())
    now = time.time()
    mime = "image/png" if path.suffix == ".png" else "image/jpeg"
    total = len(payload.styles) * payload.count_per_style
    cloud = payload.workflow == "qwen_edit"
    if cloud and not payload.allow_paid:
        raise HTTPException(403, "请确认本批次的云端调用费用。")
    if cloud and not image_edit.settings():
        raise HTTPException(503, "云端图像编辑服务暂未启用。")
    if not cloud and (payload.shot != "hero" or payload.additional_references):
        raise HTTPException(422, "多参考图与高级镜头需使用千问图像编辑。")
    references = [{"file": path.name, "view": payload.reference_view}]
    for reference in payload.additional_references:
        extra = upload_path(reference.upload_id)
        if extra is None:
            raise HTTPException(404, "附加参考图不存在，请重新上传。")
        if extra.name in {ref["file"] for ref in references}:
            raise HTTPException(422, "请勿重复添加同一张参考图。")
        references.append({"file": extra.name, "view": reference.view})
    if payload.seed is None:
        seeds = random.SystemRandom().sample(range(2**32), total)
    else:
        seeds = [(payload.seed + offset) % 2**32 for offset in range(total)]
    negative = ", ".join(filter(None, (
        "low quality, blurry, distorted product, duplicate product, clutter, unrealistic shadows,"
        " watermark, unintended text, noise, artifacts", payload.negative_prompt.strip(),
    )))
    with store.connect() as db:
        if cloud:
            db.execute("BEGIN IMMEDIATE")
            if total > cloud_remaining(db):
                raise HTTPException(409, "本轮批准的云端出图额度不足。")
        db.execute("""INSERT INTO batches (id, product, source, mime, created, category, workflow, source_floor)
                      VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                   (batch, payload.product, path.name, mime, now, payload.category, payload.workflow, payload.source_floor))
        if cloud:
            db.execute("INSERT INTO image_edit_jobs VALUES (?, ?, ?, ?)",
                       (batch, payload.shot, image_edit.provenance(payload.shot, references), json.dumps(references)))
        styles = [style for style in payload.styles for _ in range(payload.count_per_style)]
        for position, (style, seed) in enumerate(zip(styles, seeds, strict=True)):
            item_id = str(uuid4())
            positive = ", ".join(filter(None, (
                f"Professional commercial product photography of {payload.product}",
                STYLES[style], payload.prompt.strip(),
                "photorealistic, preserve original product silhouette, refined contact shadows",
            )))
            version = comfy.WORKFLOW_VERSION
            item_negative = negative
            if cloud:
                version = image_edit.MODEL
                seed %= 2**31
                if payload.shot == "usage":
                    positive = ", ".join(filter(None, (
                        f"Commercial lifestyle photography of {payload.product} being used",
                        image_edit.PALETTES[style], payload.prompt.strip(),
                    )))
                    item_negative += ", product on display stand, product-only still life"
            if payload.workflow == "studio":
                positive = ", ".join(filter(None, (
                    "Editorial product photography BACKGROUND ONLY, completely empty studio set",
                    studio.SCENES[style], payload.prompt.strip(),
                    "level continuous surface in the lower third, unobstructed empty center and foreground,"
                    " no objects, soft tonal transitions, believable natural materials, subtle depth",
                )))
                item_negative += ", merchandise, objects, product, people, props, pedestal edge in foreground, distracting patterns"
                version = comfy.STUDIO_VERSION
            db.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (item_id, batch, position, style, seed, positive, item_negative, version))
            db.execute("""
                INSERT INTO attempts (prompt_id, item_id, number, status, enqueued)
                VALUES (?, ?, 1, 'queued', ?)
            """, (str(uuid4()), item_id, now))
        return batch_view(db, batch)


@app.get("/api/batches")
def list_batches(limit: Annotated[int, Field(ge=1, le=100)] = 25):
    with store.connect() as db:
        ids = db.execute("SELECT id FROM batches ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
        return [batch_view(db, row["id"]) for row in ids]


@app.get("/api/batches/{batch_id}")
def get_batch(batch_id: UUID):
    with store.connect() as db:
        return batch_view(db, str(batch_id))


@app.get("/api/batches/{batch_id}/source", response_class=FileResponse)
def get_batch_source(batch_id: UUID):
    with store.connect() as db:
        row = db.execute("SELECT source, mime FROM batches WHERE id=?", (str(batch_id),)).fetchone()
    if row is None:
        raise HTTPException(404, "Batch not found.")
    path = DATA / "uploads" / row["source"]
    if not path.is_file():
        raise HTTPException(404, "Source image not found.")
    return FileResponse(path, media_type=row["mime"])


@app.get("/api/batches/{batch_id}/items/{item_id}/attempts")
def list_attempts(batch_id: UUID, item_id: UUID):
    with store.connect() as db:
        if not db.execute("SELECT 1 FROM items WHERE id=? AND batch_id=?", (str(item_id), str(batch_id))).fetchone():
            raise HTTPException(404, "Item not found.")
        rows = db.execute("SELECT * FROM attempts WHERE item_id=? ORDER BY number", (str(item_id),))
        return [dict(row) for row in rows]


@app.post("/api/batches/{batch_id}/items/{item_id}/retry", status_code=202)
def retry(batch_id: UUID, item_id: UUID):
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM image_edit_jobs WHERE batch_id=?", (str(batch_id),)).fetchone():
            raise HTTPException(409, "云端任务请重新新建并确认费用。")
        items = store.current_items(db, str(batch_id))
        item = next((item for item in items if item["id"] == str(item_id)), None)
        if item is None:
            raise HTTPException(404, "Item not found.")
        if item["status"] != "failed":
            raise HTTPException(409, "Only confirmed failures can be retried.")
        db.execute("""
            INSERT INTO attempts (prompt_id, item_id, number, status, enqueued)
            VALUES (?, ?, ?, 'queued', ?)
        """, (str(uuid4()), str(item_id), item["attempt"] + 1, time.time()))
        return batch_view(db, str(batch_id))


