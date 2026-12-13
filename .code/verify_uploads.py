"""Verify upload validation and real generation through the running studio."""

import io
import json
import sys
from tempfile import mkdtemp
from pathlib import Path
from urllib.error import HTTPError

from verify_real import ROOT, call, eventually

sys.path.insert(0, str(ROOT))
from backend.quality import Image

BASE = "http://127.0.0.1:5173"


def json_api(path, body=None, mime="application/json"):
    return json.loads(call(BASE + path, body, mime))


def reject(image, mime, status, fragment):
    try:
        json_api("/api/uploads", image, mime)
    except HTTPError as error:
        assert error.code == status, error.code
        detail = json.load(error)["detail"]
        assert fragment in detail, detail
    else:
        raise AssertionError("Expected upload rejection")


def main():
    parent = ROOT / "data" / "verification"
    parent.mkdir(parents=True, exist_ok=True)
    fixtures = Path(mkdtemp(prefix="uploads-", dir=parent))
    print(fixtures.relative_to(ROOT), flush=True)
    original = (ROOT / "frontend/public/samples/travertine.png").read_bytes()
    with Image.open(io.BytesIO(original)) as photo:
        jpeg = io.BytesIO()
        webp = io.BytesIO()
        photo.convert("RGB").save(jpeg, "JPEG", quality=94)
        photo.convert("RGB").save(webp, "WEBP", quality=93)
    jpeg, webp = jpeg.getvalue(), webp.getvalue()
    trailer = jpeg + b"metadata after JPEG end marker"
    (fixtures / "jpeg-with-trailer.jpg").write_bytes(trailer)
    (fixtures / "actual-webp.jpg").write_bytes(webp)
    if "--before" in sys.argv:
        reject(trailer, "image/jpeg", 422, "Invalid JPEG markers")
        reject(webp, "image/jpeg", 422, "Invalid JPEG markers")
        print("Old rejection reproduced with valid JPEG and mislabeled WebP.")
        return

    cases = [
        (jpeg, "image/jpeg", "JPEG", "image/jpeg"),
        (trailer, "application/octet-stream", "JPEG", "image/jpeg"),
        (original, "image/jpeg", "PNG", "image/png"),
        (webp, "image/webp", "WEBP", "image/png"),
        (webp, "image/jpeg", "WEBP", "image/png"),
    ]
    uploads = []
    for content, header, detected, stored in cases:
        row = json_api("/api/uploads", content, header)
        assert row["source_format"] == detected and row["media_type"] == stored, row
        uploads.append(row["id"])
    for truncated, mime in [
        (jpeg[:len(jpeg) // 2], "image/jpeg"),
        (original[:-1], "image/png"),
        (webp[:len(webp) // 2], "image/webp"),
    ]:
        reject(truncated, mime, 422, "图片已损坏")
    reject(b"Not an image", "image/jpeg", 415, "无法识别")
    reject(b"", "application/octet-stream", 422, "图片文件为空")
    print("Upload format, mislabeling and Chinese errors passed.", flush=True)

    jobs = []
    for index, label in [(1, "JPEG 尾随数据"), (4, "WebP 误标 JPEG")]:
        jobs.append(json_api("/api/batches", {
            "upload_id": uploads[index], "product": f"商品图 · 上传回归 {label}",
            "styles": ["gallery"], "category": "验收测试",
        })["id"])
    for job in jobs:
        path = f"/api/batches/{job}"
        final = eventually(lambda: json_api(path), lambda batch: batch["done"])
        assert final["counts"] == {"succeeded": 1}, final
        item, = final["items"]
        with Image.open(io.BytesIO(call(BASE + item["image_url"]))) as result:
            result.load()
            assert result.format == "PNG" and result.size == (1024, 1024), result.size
        print(job, item["image_url"], item["generation_seconds"], flush=True)


if __name__ == "__main__":
    main()
