"""Validate the authorized AI plan and create deliverable headphone ads."""

import json
from urllib.error import HTTPError
from urllib.request import Request

from verify_real import OPENER, ROOT, eventually

BASE = "http://127.0.0.1:5173"


def call(path, body=None, method=None):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    request = Request(BASE + path, data, {"Content-Type": "application/json"}, method=method)
    with OPENER.open(request, timeout=130) as response:
        return response.read()


def api(path, body=None, method=None):
    return json.loads(call(path, body, method))


def main():
    target = ROOT / "data/advertising-case"
    target.mkdir(exist_ok=True)
    brief = {
        "brand": "镜物 JINGWU STUDIO · 视觉案例",
        "product": "米白色头戴式耳机",
        "facts": ["米白色外观", "头戴式造型"],
        "confirmed": True,
        "headline": "留一刻，给自己",
        "tagline": "在日常里，留一段自己的时间。",
        "description": "柔和米白与简洁轮廓，置于自然光与炭黑背景之间。",
        "cta": "探索这组耳机视觉",
        "captions": ["自然光落在轮廓上", "让日常留一段自己的时间", "镜物 · 商品视觉案例"],
        "images": ["68c1a193-5397-4348-98db-1ea72a91ee65",
                   "c57d8f55-d6b1-4fc2-92d5-d588166df936",
                   "5aa1a886-598e-47d6-a8ef-78f6546ec3f9"],
        "duration": 20, "music": True,
    }
    try:
        api("/api/ads", {**brief, "description": "续航 60 小时"})
    except HTTPError as error:
        assert error.code == 422
    else:
        raise AssertionError("Unverified performance unexpectedly accepted")
    cached = target / "plan.json"
    if cached.is_file():
        plan = json.loads(cached.read_text(encoding="utf-8"))
    else:
        plan = api("/api/ads/plan", {"draft": brief, "allow_paid": True})
        cached.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    saved = target / "campaign.json"
    campaign = json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else api("/api/ads", plan["draft"])
    key = campaign["id"]
    edited = {
        **plan["draft"],
        "headline": "米白之间，自有回响",
        "tagline": "柔和米白，勾勒日常的头戴轮廓。",
        "description": "米白色与头戴式轮廓构成这一组视觉。洞石暖光刻画外形，炭黑底色衬托佩戴场景。",
        "cta": "查看镜物耳机视觉案例",
        "captions": ["暖光之下，米白轮廓浮现。", "佩戴场景 · AI 广告演绎", "米白之间，自有回响。"],
    }
    updated = api("/api/ads/" + key, edited, "PUT")
    assert updated["draft"]["cta"] == edited["cta"]
    (target / "campaign.json").write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")
    preview = call(f"/api/ads/{key}/preview/poster")
    assert preview.startswith(b"\x89PNG")
    outputs = {}
    for kind in ("poster", "detail", "flyer", "video"):
        outputs[kind] = api(f"/api/ads/{key}/export/{kind}", {})["id"]
    directory = dict(poster="poster.png", detail="product-detail.png", flyer="flyer-a4.pdf", video="commercial-20s.mp4")
    for kind, export_id in outputs.items():
        row = eventually(lambda: next((r for r in api(f"/api/ads/{key}/exports") if r["id"] == export_id), {}),
                         lambda r: r.get("status") in ("succeeded", "failed"), 420)
        assert row["status"] == "succeeded", row
        content = call(f"/api/ads/{key}/files/{export_id}")
        assert len(content) > 1000
        if kind == "poster":
            assert content == preview
        (target / directory[kind]).write_bytes(content)
        print(kind, directory[kind], len(content), flush=True)
    print("campaign", key, "usage", json.dumps(plan["usage"]), flush=True)


if __name__ == "__main__":
    main()
