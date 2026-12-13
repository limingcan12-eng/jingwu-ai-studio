"""Submit bounded real image-edit trials through the local website."""

import io
import json
import sys

from verify_real import ROOT, call, eventually

sys.path.insert(0, str(ROOT))
from backend.quality import Image

API = "http://127.0.0.1:5173"
TARGET = ROOT / "data/advanced-review"


def api(path, payload=None, mime="application/json"):
    return json.loads(call(API + path, payload, mime))


def upload(content):
    return api("/api/uploads", content, "application/octet-stream")["id"]


def main():
    status = api("/api/image-edit/status")
    head = ROOT / "data/studio/uploads/d797aadf-113c-4545-9452-43f8bd33cff5.jpg"
    apple = TARGET / "apple-source.jpg"
    headset = upload(head.read_bytes())
    fruit = upload(apple.read_bytes())
    with Image.open(head) as picture:
        patch = picture.crop((680, 409, 1260, 918))
        buffer = io.BytesIO()
        patch.save(buffer, "PNG")
        headset_detail = upload(buffer.getvalue())
    with Image.open(apple) as picture:
        patch = picture.crop((int(picture.width * .38), int(picture.height * .39),
                              int(picture.width * .64), int(picture.height * .66)))
        buffer = io.BytesIO()
        patch.save(buffer, "PNG")
        apple_detail = upload(buffer.getvalue())
    cases = [
        ("headphones-45", headset, "米白色头戴式耳机", "耳机", "three_quarter", "three_quarter", "travertine",
         [{"upload_id": headset_detail, "view": "detail"}],
         "One ivory headset, a premium warm ivory limestone backdrop, no accessories or plants. Quiet editorial framing."),
        ("headphones-worn", headset, "米白色头戴式耳机", "耳机", "usage", "three_quarter", "noir", [],
         "Headphones worn normally by an adult model in a quiet studio, three-quarter portrait, matte charcoal background, no jewelry."),
        ("headphones-rear", headset, "米白色头戴式耳机", "耳机", "rear", "three_quarter", "gallery", [],
         "Photograph the same headset from the back on an empty neutral studio surface. One headband only."),
        ("apple-section", fruit, "红苹果", "水果", "section", None, "gallery", [],
         "One whole red apple and one clean transverse half displaying the pale flesh and typical seed cavity. Clean matte stone; no knife."),
        ("apple-detail", fruit, "红苹果", "水果", "detail", None, "botanical",
         [{"upload_id": apple_detail, "view": "detail"}],
         "Tight macro of the visible red apple skin, natural small lenticels, elegant soft side light, no unrelated leaves."),
    ]
    if "--single" in sys.argv:
        cases = cases[:1]
    if "--remaining" in sys.argv:
        cases = cases[1:]
    if "--pilot" in sys.argv:
        cases = [cases[2], cases[3], cases[1]]
    assert status["enabled"] and status["remaining"] >= len(cases), status
    for name, source, product, category, shot, reference, style, additional, prompt in cases:
        created = api("/api/batches", {
            "upload_id": source, "product": product, "category": category, "styles": [style],
            "workflow": "qwen_edit", "shot": shot, "reference_view": reference,
            "additional_references": additional, "allow_paid": True, "prompt": prompt,
        })
        expected = {"rear": "ai_inferred", "section": "ai_inferred", "usage": "ai_scene"}
        assert created["provenance"] == expected.get(shot, "reference_guided"), created
        print("Queued", name, created["id"], flush=True)
        route = f"/api/batches/{created['id']}"
        done = eventually(lambda: api(route), lambda value: value["done"], 240)
        assert done["counts"] == {"succeeded": 1}, done
        asset = done["items"][0]["image_url"]
        content = call(API + asset + "/download")
        with Image.open(io.BytesIO(content)) as picture:
            picture.load()
            assert min(picture.size) >= 768
            if done["provenance"] == "ai_inferred":
                assert list(picture.crop((10, 10, 360, 80)).getdata()).count((39, 35, 31)) > 500
        (TARGET / f"{name}.png").write_bytes(content)
        (TARGET / f"{name}.json").write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Generated", name, asset, flush=True)


if __name__ == "__main__":
    main()
