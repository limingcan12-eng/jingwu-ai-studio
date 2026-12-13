import json
import logging
import time
from threading import Event

from . import comfy, image_edit, quality, studio
from .config import DATA
from .store import connect

log = logging.getLogger(__name__)
LIVE = ("submitting", "submitted", "running", "uncertain")


def read_items():
    with connect() as db:
        return db.execute("""
            SELECT a.*, i.seed, i.positive, i.negative, i.style, i.workflow_version,
                   b.source, b.mime, b.workflow, b.source_floor, e.shot, e.provenance, e.refs
            FROM attempts a JOIN items i ON i.id = a.item_id JOIN batches b ON b.id = i.batch_id
            LEFT JOIN image_edit_jobs e ON e.batch_id=b.id
            WHERE a.status IN ('queued','submitting','submitted','running','uncertain')
            ORDER BY a.enqueued, i.position
        """).fetchall()


def fail(item, message, timings=(None, None)):
    with connect() as db:
        db.execute("""
            UPDATE attempts SET status='failed', error=?, finished=?,
                queue_seconds=?, generation_seconds=? WHERE prompt_id=?
        """, (message, time.time(), *timings, item["prompt_id"]))


def send(item):
    is_studio = item["workflow"] == "studio"
    if item["workflow_version"] != (comfy.STUDIO_VERSION if is_studio else comfy.WORKFLOW_VERSION):
        fail(item, "Workflow version changed. Create a batch using the active template.")
        return
    path = DATA / "uploads" / item["source"]
    try:
        dimensions = studio.canvas(path) if is_studio else None
    except OSError:
        fail(item, "商品原图无法解码，请重新上传。")
        return
    try:
        uploaded = comfy.upload(path, item["mime"])
    except (comfy.ComfyRejected, FileNotFoundError) as error:
        fail(item, str(error))
        return
    with connect() as db:
        result = db.execute("""
            UPDATE attempts SET status='submitting', dispatched=?
            WHERE prompt_id=? AND status='queued'
        """, (time.time(), item["prompt_id"]))
        if result.rowcount != 1:
            return
    try:
        response = comfy.submit(item, uploaded, dimensions)
    except comfy.ComfyRejected as error:
        fail(item, str(error))
        return
    if response.get("prompt_id") != item["prompt_id"]:
        return
    with connect() as db:
        db.execute("UPDATE attempts SET status='submitted' WHERE prompt_id=?", (item["prompt_id"],))


def finish(item, result):
    status = result.get("status", {})
    events = {name: fields for name, fields in status.get("messages", [])}
    started = events.get("execution_start", {}).get("timestamp")
    ended = next((events[name].get("timestamp") for name in
                  ("execution_success", "execution_error", "execution_interrupted") if name in events), None)
    submitted = item["dispatched"]
    timings = (
        max(0, started / 1000 - submitted) if started and submitted else None,
        max(0, (ended - started) / 1000) if started and ended else None,
    )
    if status.get("status_str") != "success":
        failure = events.get("execution_error", {})
        message = failure.get("exception_message") or status.get("status_str") or "ComfyUI 生成失败。"
        if failure.get("node_type") == "LoadImage" or "cannot identify image file" in message.lower():
            message = "商品原图无法解码，请重新上传有效图片。"
        fail(item, message, timings)
        return
    images = result.get("outputs", {}).get("7", {}).get("images", [])
    if len(images) != 1:
        fail(item, f"Expected one image from node 7, received {len(images)}.", timings)
        return
    try:
        image = comfy.image_bytes(images[0])
        if item["workflow"] == "studio":
            cutouts = result.get("outputs", {}).get("8", {}).get("images", [])
            if len(cutouts) != 1:
                fail(item, "ComfyUI 未返回商品透明图层。", timings)
                return
            cutout = comfy.image_bytes(cutouts[0])
    except comfy.ComfyRejected as error:
        fail(item, f"ComfyUI finished but the image could not be retrieved: {error}", timings)
        return
    if item["workflow"] == "studio":
        try:
            image = studio.compose(image, cutout, DATA / "uploads" / item["source"], item["style"], item["source_floor"])
        except (OSError, ValueError) as error:
            fail(item, str(error), timings)
            return
    archive_result(item, image, timings)


def archive_result(item, image, timings):
    report = quality.inspect_png(image)
    if report["integrity"] == "failed":
        fail(item, report["hints"][0], timings)
        return
    target = DATA / "results" / (item["prompt_id"] + ".png")
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(image)
    temporary.replace(target)
    with connect() as db:
        quality.save_report(db, item["prompt_id"], target.stat(), report)
        db.execute("""
            UPDATE attempts SET status='succeeded', error=NULL, finished=?,
                queue_seconds=?, generation_seconds=? WHERE prompt_id=?
        """, (time.time(), *timings, item["prompt_id"]))


def cloud_uncertain(item, detail):
    with connect() as db:
        db.execute("UPDATE attempts SET status='uncertain', error=?, finished=? WHERE prompt_id=?",
                   (detail, time.time(), item["prompt_id"]))


def send_cloud(item):
    config = image_edit.settings()
    if not config:
        fail(item, "云端图像编辑服务暂未启用。")
        return
    refs = json.loads(item["refs"])
    paths = [DATA / "uploads" / ref["file"] for ref in refs]
    if any(not path.is_file() for path in paths):
        fail(item, "一张或多张参考原图已缺失。")
        return
    started = time.time()
    with connect() as db:
        changed = db.execute("""
            UPDATE attempts SET status='running',dispatched=?,observed_running=?
            WHERE prompt_id=? AND status='queued'
        """, (started, started, item["prompt_id"])).rowcount
        if not changed:
            return
        db.execute("INSERT INTO attempt_billing (prompt_id,provider) VALUES (?,?)",
                   (item["prompt_id"], image_edit.MODEL))
    try:
        image = image_edit.generate(*config, item, refs, paths)
        archive_result(item, image, (max(0, started - item["enqueued"]), time.time() - started))
    except image_edit.Rejected as error:
        fail(item, str(error))
    except (image_edit.Uncertain, OSError) as error:
        cloud_uncertain(item, str(error))


def reconcile(item, pending, running):
    prompt_id = item["prompt_id"]
    result = comfy.history(prompt_id)
    if result is not None:
        finish(item, result)
        return False
    with connect() as db:
        if prompt_id in running:
            db.execute("""
                UPDATE attempts SET status='running', error=NULL,
                    observed_running=COALESCE(observed_running, ?) WHERE prompt_id=?
            """, (time.time(), prompt_id))
        elif prompt_id in pending:
            db.execute("UPDATE attempts SET status='submitted', error=NULL WHERE prompt_id=?", (prompt_id,))
        elif time.time() - item["dispatched"] > 90:
            db.execute("""
                UPDATE attempts SET status='uncertain', error=? WHERE prompt_id=?
            """, ("ComfyUI has no queue or history entry for this prompt; checking continues.", prompt_id))
            return False
    return True


def tick():
    items = read_items()
    if not items:
        return
    local = [item for item in items if item["workflow"] != "qwen_edit" and item["status"] in LIVE]
    queue = comfy.read_json("/queue") if local else {"queue_pending": [], "queue_running": []}
    pending = {task[1] for task in queue["queue_pending"]}
    running = {task[1] for task in queue["queue_running"]}
    busy = False
    for item in local:
        busy = reconcile(item, pending, running) or busy
    for item in items:
        if item["workflow"] == "qwen_edit" and item["status"] == "running":
            cloud_uncertain(item, "服务重启后无法确认云端结果，请核对账单。")
    if not busy:
        next_item = next((item for item in items if item["status"] == "queued"), None)
        if next_item is not None:
            if next_item["workflow"] == "qwen_edit":
                send_cloud(next_item)
            else:
                if not local:
                    comfy.read_json("/queue")
                send(next_item)


def run(stop: Event):
    last_failure = None
    while not stop.is_set():
        try:
            tick()
            last_failure = None
        except Exception as error:
            description = str(error)
            if description != last_failure:
                log.warning("ComfyUI worker will check again: %s", error, exc_info=True)
            last_failure = description
        stop.wait(1.5)
