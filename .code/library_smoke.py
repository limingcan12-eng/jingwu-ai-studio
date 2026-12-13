"""Stage-three verification with two generated fixture packshots."""

import io
import json
import sys
from urllib.request import Request
from zipfile import ZipFile

from verify_real import API, OPENER, ROOT, batch, eventually, expect_error, images, json_api, upload

sys.path.insert(0, str(ROOT))
from backend.quality import Image
from PIL import ImageDraw


def packshot(product):
    canvas = Image.new("RGB", (1024, 1024), "#d7d0c5")
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((300, 760, 740, 824), fill="#b1a59a")
    if product == "mug":
        draw.ellipse((600, 446, 770, 650), fill="#264958")
        draw.ellipse((641, 482, 729, 610), fill="#d7d0c5")
        draw.rounded_rectangle((331, 352, 657, 771), radius=69, fill="#32677a")
        draw.ellipse((331, 308, 657, 420), fill="#77aabd")
        draw.ellipse((350, 324, 638, 405), fill="#213d47")
        draw.arc((350, 327, 638, 412), 5, 174, fill="#b9d8de", width=8)
        draw.rounded_rectangle((357, 426, 386, 700), radius=14, fill="#558b9d")
    else:
        draw.polygon([(343, 286), (667, 286), (706, 767), (316, 767)], fill="#a87343")
        draw.polygon([(628, 286), (667, 286), (706, 767), (645, 742)], fill="#7b5333")
        draw.rounded_rectangle((343, 275, 669, 321), radius=8, fill="#8b5e39")
        draw.rectangle((370, 445, 621, 664), fill="#e9ddc1")
        draw.ellipse((461, 471, 532, 542), fill="#72503b")
        draw.text((420, 581), "ROASTED COFFEE", fill="#453326")
    stream = io.BytesIO()
    canvas.save(stream, "PNG")
    return stream.getvalue()


def response(path, body=None):
    data = json.dumps(body).encode() if body else None
    with OPENER.open(Request(API + path, data, {"Content-Type": "application/json"}), timeout=30) as result:
        return result.headers, result.read()


def verify_library(run):
    cases = [
        ("mug", "blue ceramic coffee mug", "Kitchenware", "gallery", 319279),
        ("coffee", "kraft roasted coffee bag", "Food", "botanical", 319281),
    ]
    jobs = []
    for kind, product, category, style, seed in cases:
        fixture = packshot(kind)
        (run / f"{kind}-source.png").write_bytes(fixture)
        jobs.append(batch(upload(fixture), [style], product=product, category=category, seed=seed,
                          prompt="commercial packshot, preserve the source shape, soft light, premium studio"))
    damaged = packshot("mug")
    damaged_id = upload(damaged)
    (run / "api/uploads" / (damaged_id + ".png")).write_bytes(damaged[:33])
    jobs.append(batch(damaged_id, ["noir"], product="ceramic mug failed fixture", category="Kitchenware"))
    finals = [eventually(lambda: json_api("/api/batches/" + job["id"]), lambda state: state["done"])
              for job in jobs]
    evidence = [images(job)[0] for job in finals[:2]]
    failed = finals[-1]["items"][0]
    assert failed["status"] == "failed" and failed["error"], failed
    for (_, product, category, style, seed), result in zip(cases, evidence, strict=True):
        item, = json_api(f"/api/images?category={category}&style={style}")["items"]
        assert item["product"] == product and item["seed"] == seed and item["generation_seconds"] > 0, item
        report = json_api(item["quality_url"])
        assert report["integrity"] == report["resolution"] == "passed" and report["width"] == 1024, report
        result["quality"] = report
        headers, original = response(item["download_url"])
        assert headers["content-disposition"].startswith("attachment")
        assert original == response(item["preview_url"])[1]
        result["id"] = item["image_id"]
    assert {row["category"] for row in json_api("/api/categories")} == {"Kitchenware", "Food"}
    assert json_api("/api/images?limit=1&offset=1")["total"] == 2
    assert json_api("/api/images?product=coffee%20mug")["total"] == 1
    assert json_api("/api/images?style=noir")["total"] == 0
    history = json_api("/api/history?status=failed&category=Kitchenware")["items"]
    assert len(history) == 1 and history[0]["failure_reason"] and history[0]["status"] == "failed"
    stats = json_api("/api/statistics")
    assert stats["counts"] == {"succeeded": 2, "failed": 1} and stats["success_rate"] == 2 / 3, stats
    assert json_api("/api/statistics?category=Kitchenware")["success_rate"] == 0.5
    assert json_api("/api/statistics?category=Missing")["success_rate"] is None
    billing = stats["billing"]
    assert billing["confirmed_totals_by_currency"] == {} and billing["providers"][0]["api_cost_status"] == "not_applicable"
    ids = [result["id"] for result in evidence]
    headers, content = response("/api/images/zip", {"image_ids": ids + ids[:1]})
    assert headers["content-type"] == "application/zip"
    with ZipFile(io.BytesIO(content)) as bundle:
        assert set(bundle.namelist()) == {f"{image_id}.png" for image_id in ids} and bundle.testzip() is None
        for image_id in ids:
            assert bundle.read(f"{image_id}.png") == response(f"/api/images/{image_id}")[1]
    (run / "stage3-products.zip").write_bytes(content)
    expect_error("/api/images/zip", 404, {"image_ids": [failed["prompt_id"]]})
    path = run / "api/results" / f"{ids[0]}.png"
    saved = path.read_bytes()
    endpoint = f"/api/images/{ids[0]}/quality"
    try:
        path.write_bytes(saved[:-12])
        assert json_api(endpoint)["integrity"] == "failed"
        expect_error("/api/images/zip", 409, {"image_ids": ids})
        Image.new("RGB", (256, 256), "gray").save(path)
        report = json_api(endpoint)
        assert report["integrity"] == "passed" and report["resolution"] == "low_resolution"
        assert report["sharpness"] == "review" and report["sharpness_score"] == 0 and len(report["hints"]) == 2
    finally:
        path.write_bytes(saved)
    assert json_api(endpoint)["integrity"] == "passed"
    print("LIBRARY PASSED", json.dumps({"outputs": evidence, "statistics": stats}), flush=True)
