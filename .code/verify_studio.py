"""Run three paired studio comparisons against the running website proxy."""

import io
import json
import sys
from pathlib import Path

from verify_real import ROOT, call, eventually

sys.path.insert(0, str(ROOT))
from backend.quality import Image
from PIL import ImageDraw, ImageFont

API = "http://127.0.0.1:5173"
DATA = ROOT / "data"
EARLIER = DATA / "verification/library-v4e5sxog"


def api(route, body=None, mime="application/json"):
    return json.loads(call(API + route, body, mime))


def main():
    samples = [
        ("耳机", "米白色头戴耳机", "travertine",
         DATA / "studio/uploads/d797aadf-113c-4545-9452-43f8bd33cff5.jpg",
         DATA / "studio/results/d84e165c-b0fe-4b00-8303-21aeff64ac2d.png"),
        ("香水", "luxury perfume bottle", "travertine",
         Path(r"D:\ComfyUI\ComfyUI_windows_portable\ComfyUI\input\sdxl_simple_00002_.png"),
         DATA / "results/8c218c77-7719-40d3-8798-3ac75893b467.png"),
        ("带文字包装", "kraft roasted coffee bag", "botanical",
         EARLIER / "coffee-source.png", EARLIER / "api/results/d83d257b-59d0-48f3-8f33-2c6d8d896dbb.png"),
    ]
    target = DATA / "studio-quality-review"
    target.mkdir(exist_ok=True)
    jobs = []
    previous_run = json.loads((target / "results.json").read_text(encoding="utf-8")) if {"--refine", "--botanical"}.intersection(sys.argv) else []
    for row, (label, product, style, source, previous) in enumerate(samples):
        with Image.open(previous) as image:
            prompt = json.loads(image.info["prompt"])
            seed = prompt["12"]["inputs"]["seed"]
            baseline = image.size
        floor = {"香水": 88, "带文字包装": 75}.get(label)
        if previous_run and (floor is None or ("--botanical" in sys.argv and style != "botanical")):
            job = api("/api/batches/" + previous_run[row]["batch"])
        else:
            uploaded = api("/api/uploads", source.read_bytes(), "application/octet-stream")
            job = api("/api/batches", {
                "upload_id": uploaded["id"], "product": product, "category": "保真棚拍验收",
                "styles": [style], "seed": seed, "workflow": "studio", "source_floor": floor,
            })
        assert job["workflow"] == "studio"
        jobs.append((label, source, previous, job["id"], seed, baseline))
    evidence = []
    board = Image.new("RGB", (1950, 2080), "#f6f2eb")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 29)
    for column, label in enumerate(("上传原图", "原版重绘", "保真棚拍")):
        draw.text((30 + column * 640, 24), label, font=font, fill="#26211a")
    for row, (label, source, previous, key, seed, baseline) in enumerate(jobs):
        final = eventually(lambda: api(f"/api/batches/{key}"), lambda state: state["done"], 320)
        assert final["counts"] == {"succeeded": 1}, final
        item, = final["items"]
        assert item["seed"] == seed
        content = call(API + item["image_url"])
        new = target / f"studio-{row + 1}.png"
        new.write_bytes(content)
        for column, file in enumerate((source, previous, new)):
            with Image.open(file) as image:
                photo = image.convert("RGB")
                if column == 2:
                    assert photo.size == ((1152, 768) if baseline[0] > baseline[1] else (1024, 1024))
                    size = photo.size
                photo.thumbnail((610, 600), Image.Resampling.LANCZOS)
                box_x = 30 + column * 640
                box_y = 104 + row * 655
                board.paste(photo, (box_x + (610 - photo.width) // 2, box_y + (600 - photo.height) // 2))
        draw.text((30, 71 + row * 655), f"{label}  ·  同一种子 {seed}", font=font, fill="#6b553a")
        record = {"sample": label, "batch": key, "seed": seed, "image": item["image_url"],
                  "size": size, "seconds": item["generation_seconds"]}
        evidence.append(record)
        print(json.dumps(record, ensure_ascii=True), flush=True)
    board.save(target / "comparison.jpg", quality=93)
    (target / "results.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
