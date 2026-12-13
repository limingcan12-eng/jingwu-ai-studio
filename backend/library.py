from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal
from uuid import UUID
from zipfile import ZIP_STORED, ZipFile

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from . import quality, store
from .config import DATA

router = APIRouter(prefix="/api", tags=["Image library"])
LOCAL = "local_comfyui"
MAX_ZIP_BYTES = 256 * 1024 * 1024
JOINS = """ JOIN items i ON i.id = a.item_id
            JOIN batches b ON b.id = i.batch_id
            LEFT JOIN image_edit_jobs e ON e.batch_id=b.id """
Status = Literal["queued", "submitting", "submitted", "running", "uncertain", "succeeded", "failed"]


class Filters(BaseModel):
    category: str | None = Field(default=None, max_length=80)
    product: str | None = Field(default=None, max_length=120)
    style: str | None = Field(default=None, max_length=40)


class Page(Filters):
    limit: int = Field(default=24, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class ArchiveRequest(BaseModel):
    image_ids: list[UUID] = Field(min_length=1, max_length=50)


def selection(filters, status=None):
    conditions = []
    params = []
    if filters.category is not None:
        conditions.append("COALESCE(b.category, '') = ? COLLATE NOCASE")
        params.append(filters.category.strip())
    if filters.product:
        conditions.append("instr(lower(b.product), lower(?)) > 0")
        params.append(filters.product.strip())
    if filters.style:
        conditions.append("i.style = ?")
        params.append(filters.style.strip())
    if status:
        conditions.append("a.status = ?")
        params.append(status)
    return (" WHERE " + " AND ".join(conditions) if conditions else ""), params


def image_path(prompt_id):
    return DATA / "results" / (str(prompt_id) + ".png")


def asset(prompt_id, *, require_valid=True):
    with store.connect() as db:
        row = db.execute("SELECT status FROM attempts WHERE prompt_id=?", (str(prompt_id),)).fetchone()
        if row is None or row["status"] != "succeeded":
            raise HTTPException(404, "Image not found.")
        path = image_path(prompt_id)
        report = quality.report_for(db, str(prompt_id), path)
    if require_valid and report["integrity"] != "passed":
        raise HTTPException(409, {"image_id": str(prompt_id), "quality": report})
    return path, report


def page_for(filters, status):
    clause, params = selection(filters, status)
    base = " FROM latest_attempts a " + JOINS + clause
    with store.connect() as db:
        total = db.execute("SELECT count(*)" + base, params).fetchone()[0]
        rows = db.execute("""
            SELECT a.prompt_id AS image_id, a.number AS attempt, a.status,
                   a.enqueued, a.finished, a.queue_seconds, a.generation_seconds,
                   a.error AS failure_reason, i.id AS item_id, i.batch_id, i.style, i.seed,
                   b.product, b.category, e.shot, e.provenance
        """ + base + " ORDER BY a.enqueued DESC, i.position, i.id LIMIT ? OFFSET ?",
            (*params, filters.limit, filters.offset)).fetchall()
        results = []
        for row in rows:
            record = dict(row)
            if row["status"] == "succeeded":
                image_id = row["image_id"]
                base_url = f"/api/images/{image_id}"
                report = quality.report_for(db, image_id, image_path(image_id))
                record.update(quality=report, quality_url=base_url + "/quality")
                if report["integrity"] == "passed":
                    record.update(preview_url=base_url, download_url=base_url + "/download")
            results.append(record)
    return {"total": total, "limit": filters.limit, "offset": filters.offset, "items": results}


@router.get("/images")
def images(filters: Annotated[Page, Query()]):
    return page_for(filters, "succeeded")


@router.get("/history")
def history(filters: Annotated[Page, Query()], status: Status | None = None):
    return page_for(filters, status)


@router.get("/categories")
def categories():
    with store.connect() as db:
        rows = db.execute("""
            SELECT b.category, COUNT(DISTINCT b.id) AS batches,
                   SUM(a.status = 'succeeded') AS images
            FROM latest_attempts a
        """ + JOINS + " GROUP BY b.category ORDER BY b.category COLLATE NOCASE").fetchall()
    return [dict(row) for row in rows]


@router.post("/images/zip", response_class=FileResponse)
def download_archive(payload: ArchiveRequest):
    entries = [asset(image_id)[0] for image_id in dict.fromkeys(payload.image_ids)]
    if sum(path.stat().st_size for path in entries) > MAX_ZIP_BYTES:
        raise HTTPException(413, "Selected images exceed the 256 MiB archive limit.")
    with NamedTemporaryFile(dir=DATA, suffix=".zip", delete=False) as temporary:
        archive_path = Path(temporary.name)
    try:
        with ZipFile(archive_path, "w", compression=ZIP_STORED) as archive:
            for path in entries:
                archive.write(path, arcname=path.name)
    except Exception:
        archive_path.unlink(missing_ok=True)
        raise
    return FileResponse(archive_path, media_type="application/zip", filename="product-images.zip",
                        background=BackgroundTask(archive_path.unlink, missing_ok=True))


@router.get("/images/{prompt_id}", response_class=FileResponse)
def preview(prompt_id: UUID):
    path, _ = asset(prompt_id)
    return FileResponse(path, media_type="image/png")


@router.get("/images/{prompt_id}/download", response_class=FileResponse)
def download(prompt_id: UUID):
    path, _ = asset(prompt_id)
    return FileResponse(path, media_type="image/png", filename=path.name)


@router.get("/images/{prompt_id}/quality")
def image_quality(prompt_id: UUID):
    _, report = asset(prompt_id, require_valid=False)
    return report


@router.get("/statistics")
def statistics(filters: Annotated[Filters, Query()]):
    clause, params = selection(filters)
    with store.connect() as db:
        rows = db.execute("""
            SELECT a.status, COUNT(*) AS count, COUNT(a.generation_seconds) AS timed,
                   SUM(a.generation_seconds) AS generation_seconds,
                   SUM(a.queue_seconds) AS queue_seconds
            FROM latest_attempts a
        """ + JOINS + clause + " GROUP BY a.status", params).fetchall()
        billing = db.execute("""
            SELECT bill.provider, bill.currency, bill.amount
            FROM attempts a
        """ + JOINS + " LEFT JOIN attempt_billing bill ON bill.prompt_id=a.prompt_id " + clause,
            params).fetchall()
    counts = Counter({row["status"]: row["count"] for row in rows})
    decided = counts["succeeded"] + counts["failed"]
    totals = defaultdict(Decimal)
    providers = defaultdict(lambda: Counter(attempts=0, unpriced_attempts=0, confirmed_attempts=0))
    for row in billing:
        provider = row["provider"] or LOCAL
        entry = providers[provider]
        entry["attempts"] += 1
        if provider != LOCAL:
            if row["amount"] is None:
                entry["unpriced_attempts"] += 1
            else:
                entry["confirmed_attempts"] += 1
                totals[row["currency"]] += Decimal(row["amount"])
    timed = sum(row["timed"] for row in rows)
    seconds = sum(row["generation_seconds"] or 0 for row in rows)
    return {
        "counts": counts, "total": sum(counts.values()),
        "success_rate": counts["succeeded"] / decided if decided else None,
        "generation_seconds": round(seconds, 3) if timed else None,
        "average_generation_seconds": round(seconds / timed, 3) if timed else None,
        "queue_seconds": round(sum(row["queue_seconds"] or 0 for row in rows), 3)
        if any(row["queue_seconds"] is not None for row in rows) else None,
        "billing": {
            "providers": [{"provider": name, **values, "mode": "local" if name == LOCAL else "paid_api",
                           "api_cost_status": "not_applicable" if name == LOCAL else
                           "unconfirmed" if values["unpriced_attempts"] else "confirmed"}
                          for name, values in sorted(providers.items())],
            "confirmed_totals_by_currency": {currency: format(value, "f") for currency, value in sorted(totals.items())},
        },
    }
