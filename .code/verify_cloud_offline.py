"""Verify cloud integration contracts and fee guards without opening any network connection."""

import io
import json
import os
import sys
from pathlib import Path
from tempfile import mkdtemp
from unittest.mock import patch
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASE = ROOT / "data/verification"
BASE.mkdir(parents=True, exist_ok=True)
os.environ.update(PROJECT2_DATA_DIR=mkdtemp(prefix="cloud-offline-", dir=BASE),
                  PROJECT2_ENABLE_DASHSCOPE="1", PROJECT2_ENABLE_IMAGE_EDIT="1",
                  PROJECT2_IMAGE_EDIT_LIMIT="6", PROJECT2_REVIEW_LIMIT="4", PROJECT2_AD_PLAN_LIMIT="4",
                  PROJECT2_VISION_LOCAL_URL="", PROJECT2_VISION_MODEL="qwen3-vl-plus",
                  DASHSCOPE_API_KEY="offline-placeholder",
                  DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/api/v1")

from fastapi import HTTPException
from backend import ads, image_edit, main, review, store, vision, worker
from backend.config import DATA


def reject(code, action, *args):
    try:
        action(*args)
    except HTTPException as error:
        assert error.status_code == code, (code, error.status_code, error.detail)
    else:
        raise AssertionError(f"Expected {code} from {action.__name__}")


def completion(result, usage=None):
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(result)}}],
                                  "usage": usage or {}}, ensure_ascii=False).encode())


def main_test():
    store.initialize()
    primary, secondary = uuid4(), uuid4()
    sample = (ROOT / "frontend/public/samples/gallery.png").read_bytes()
    for key in (primary, secondary):
        (DATA / "uploads" / f"{key}.png").write_bytes(sample)

    reject(403, vision.analyze, vision.AnalysisRequest(upload_id=primary))
    reject(404, vision.analyze, vision.AnalysisRequest(upload_id=uuid4(), allow_paid=True))
    brief = {
        "product": "验收商品", "category": "器物",
        "evidence": {"appearance": "圆形", "colors": [], "materials": [], "details": [], "uncertainties": []},
        "shot": {field: "留白" for field in vision.Shot.model_fields},
        "positive_prompt": "empty studio", "negative_prompt": "duplicate object",
    }
    with patch.object(vision, "urlopen", return_value=completion(brief)) as remote:
        result = vision.analyze(vision.AnalysisRequest(upload_id=primary, allow_paid=True))
        assert result["brief"].category == "器物"
        sent = json.loads(remote.call_args.args[0].data)
        assert sent["messages"][1]["content"][0]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    with patch.object(vision, "urlopen", return_value=completion({})):
        reject(502, vision.analyze, vision.AnalysisRequest(upload_id=primary, allow_paid=True))
    print("Vision consent, multimodal response validation and malformed-response handling", flush=True)

    cloud = {"upload_id": primary, "product": "验收商品", "workflow": "qwen_edit", "shot": "section"}
    reject(403, main.create_batch, main.BatchRequest(**cloud))
    reject(422, main.create_batch, main.BatchRequest(
        **cloud, allow_paid=True, additional_references=[{"upload_id": primary, "view": "section"}]))
    saved = main.create_batch(main.BatchRequest(
        **cloud, allow_paid=True, additional_references=[{"upload_id": secondary, "view": "front"}]))
    assert saved["provenance"] == "ai_inferred" and saved["reference_count"] == 2
    item = worker.read_items()[0]
    with patch.object(image_edit, "generate", return_value=sample) as remote:
        worker.send_cloud(item)
        assert len(remote.call_args.args[-1]) == 2
    with store.connect() as db:
        assert main.batch_view(db, saved["id"])["counts"] == {"succeeded": 1}
        assert db.execute("SELECT amount FROM attempt_billing").fetchone()[0] is None
    main.create_batch(main.BatchRequest(**cloud, count_per_style=5, allow_paid=True))
    reject(409, main.create_batch, main.BatchRequest(**cloud, allow_paid=True))
    reject(409, main.retry, UUID(saved["id"]), UUID(saved["items"][0]["id"]))
    assert main.image_edit_status()["remaining"] == 0
    print("Image editing consent, references, provenance, unconfirmed billing and six-slot cap", flush=True)

    def make_local():
        batch = main.create_batch(main.BatchRequest(upload_id=primary, product="验收原片", workflow="studio"))
        image = batch["items"][0]["prompt_id"]
        worker.archive_result({"prompt_id": image}, sample, (0, 2))
        return UUID(image)

    image = make_local()
    reject(403, review.enqueue, review.Selection(image_ids=[image]))
    assert review.enqueue(review.Selection(image_ids=[image, image], allow_paid=True))["accepted"] == 1
    report = {"scores": {name: 55 for name in review.WEIGHTS}, "positive_adjustment": "soft light",
              "negative_adjustment": "duplicate parts", "reasons": ["边缘不清晰"]}
    usage = {"prompt_tokens": 100, "completion_tokens": 10}
    anchor = image
    for depth in range(3):
        with patch.object(review, "build_opener") as opener:
            opener.return_value.open.return_value = completion(report, usage)
            review.tick()
            assert opener.return_value.open.call_count == 1
        summary = review.list_reviews()
        current = next(row for row in summary["items"] if row["prompt_id"] == str(anchor))
        assert current["score"] == 55 and current["estimated_micros"] == 200
        if depth == 0:
            review.request_regeneration(anchor, review.Consent(allow_paid=True))
        if depth < 2:
            with store.connect() as db:
                anchor = UUID(db.execute("SELECT prompt_id FROM image_reviews WHERE depth=?", (depth+1,)).fetchone()[0])
            worker.archive_result({"prompt_id": str(anchor)}, sample, (0, 2))
    reject(409, review.request_regeneration, anchor, review.Consent(allow_paid=True))
    bad = make_local()
    review.enqueue(review.Selection(image_ids=[bad], allow_paid=True))
    (DATA / "results" / f"{bad}.png").write_bytes(b"bad archive")
    with patch.object(review, "evaluate") as remote:
        review.tick()
        remote.assert_not_called()
    result = review.list_reviews()
    assert result["remaining"] == 0 and result["estimated_micros"] == 600
    assert any("未发送" in (item["error"] or "") for item in result["items"])
    reject(409, review.enqueue, review.Selection(image_ids=[make_local()], allow_paid=True))
    print("Seven-axis review, deduplication, two regeneration limits, corruption and four-slot cap", flush=True)

    draft = ads.Draft(product="验收商品", brand="镜物", headline="留白", tagline="温润", description="可见外观",
                      cta="查看案例", captions=["", "", ""], images=[image])
    reject(403, ads.plan, ads.PlanRequest(draft=draft))
    copy = {field: "留白" for field in ads.CopyPlan.model_fields if field != "captions"}
    with patch.object(ads, "build_opener") as opener:
        opener.return_value.open.return_value = completion({**copy, "captions": ["", "", ""]}, usage)
        ads.plan(ads.PlanRequest(draft=draft, allow_paid=True))
        reject(409, ads.plan, ads.PlanRequest(draft=draft, allow_paid=True))
        assert opener.return_value.open.call_count == 1
    assert ads.campaigns()["ai_remaining"] == 0
    campaign = ads.create(draft)["id"]
    export = uuid4()
    with store.connect() as db:
        db.execute("INSERT INTO ad_exports VALUES (?,?,'poster','succeeded',NULL)", (str(export), str(campaign)))
    reject(404, ads.download, campaign, export)
    with patch.dict(os.environ, {"PROJECT2_REVIEW_LIMIT": "bad", "PROJECT2_IMAGE_EDIT_LIMIT": "bad",
                                 "PROJECT2_AD_PLAN_LIMIT": "bad"}):
        assert review.list_reviews()["remaining"] == main.image_edit_status()["remaining"] == ads.campaigns()["ai_remaining"] == 0
    print("Advertising consent, one-slot cap, missing file and safe invalid quotas", flush=True)
    print(DATA.relative_to(ROOT))


if __name__ == "__main__":
    with patch("socket.create_connection", side_effect=AssertionError("Unexpected network access")):
        main_test()
