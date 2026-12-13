"""Export and validate three real product cases through the local advertising API."""

import io
import json
import re

from verify_ads import api, call
from verify_real import ROOT, eventually
from backend.quality import Image


def main():
    target = ROOT / "data/ad-visual-review"
    target.mkdir(exist_ok=True)
    ear = json.loads((ROOT / "data/advertising-case/campaign.json").read_text(encoding="utf-8"))["draft"]
    shared = {"brand": "镜物 JINGWU STUDIO · 平面设计案例", "design_style": "auto", "confirmed": True,
              "captions": ["主视觉", "", ""], "cta": "查看镜物商品视觉案例", "facts": []}
    cases = {
        "headphones": {**ear, "brand": shared["brand"], "design_style": "auto", "art_word": "ECHO"},
        "fragrance": {**shared,
                      "product": "香水瓶", "headline": "一束光，留在瓶身",
                      "tagline": "看光线在瓶身上停留。",
                      "description": "以冷蓝光场和环形轨迹衬托瓶身轮廓，展示瓶盖造型与瓶身在不同背景中的视觉关系。",
                      "facts": ["香水瓶及瓶盖造型"], "art_word": "HALO",
                      "images": ["f6b813b9-d87e-498d-85d2-7c81e15bc468"]},
        "coffee": {**shared,
                   "product": "咖啡豆包装袋", "headline": "日常，留一刻给咖啡",
                   "tagline": "从包装上的一行字，开始今天的咖啡时光。",
                   "description": "斜切色面抬起包装轮廓，正面保留可见的 ROASTED COFFEE 字样。",
                   "facts": ["包装正面可见 ROASTED COFFEE"], "art_word": "Coffee Break",
                   "images": ["ba394e67-bf16-4e90-b7e6-c689cc51eaab"]},
    }
    manifest = target / "campaigns.json"
    campaigns = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    for name in ("fragrance", "coffee", "headphones"):
        draft = cases[name]
        if name not in campaigns:
            campaigns[name] = api("/api/ads", draft)["id"]
            manifest.write_text(json.dumps(campaigns, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            api(f"/api/ads/{campaigns[name]}", draft, "PUT")
    sizes = {"poster": (1600, 2000), "detail": (1600, 2550), "flyer": (2480, 3508)}
    names = {"poster": "poster.png", "detail": "detail.png", "flyer": "flyer-a4.pdf"}
    for name, campaign in campaigns.items():
        directory = target / name
        directory.mkdir(exist_ok=True)
        for kind, size in sizes.items():
            preview = call(f"/api/ads/{campaign}/preview/{kind}")
            with Image.open(io.BytesIO(preview)) as raster:
                assert raster.size == size, raster.size
                raster.thumbnail((430, 625))
                raster.convert("RGB").save(directory / f"{kind}-preview.jpg", quality=91)
            job = api(f"/api/ads/{campaign}/export/{kind}", {})["id"]
            row = eventually(
                lambda: next((r for r in api(f"/api/ads/{campaign}/exports") if r["id"] == job), {}),
                lambda r: r.get("status") in ("succeeded", "failed"), 130,
            )
            assert row["status"] == "succeeded", row
            result = call(f"/api/ads/{campaign}/files/{job}")
            if kind == "flyer":
                assert result.startswith(b"%PDF") and re.search(rb"/MediaBox\s*\[ 0 0 595\.2 841\.92 \]", result)
            else:
                assert result == preview, f"{kind} preview differed from exported PNG"
            (directory / names[kind]).write_bytes(result)
            print(name, kind, size, len(result), flush=True)


if __name__ == "__main__":
    main()
