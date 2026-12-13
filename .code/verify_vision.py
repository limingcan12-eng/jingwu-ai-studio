"""Check the live proxy, or exercise an explicitly authorized vision provider."""

import json
import sys
from urllib.error import HTTPError
from urllib.request import Request

from verify_real import OPENER, ROOT, call, eventually

BASE = "http://127.0.0.1:5173"


def api(path, body=None, mime="application/json"):
    if path == "/api/vision/analyze":
        request = Request(BASE + path, json.dumps(body).encode(), {"Content-Type": mime})
        with OPENER.open(request, timeout=190) as response:
            return json.load(response)
    return json.loads(call(BASE + path, body, mime))


def main():
    provider = api("/api/vision/status")
    image = ROOT / "frontend/public/samples/noir.png"
    if "--packaging" in sys.argv:
        image = ROOT / "data/verification/library-v4e5sxog/coffee-source.png"
    upload = api("/api/uploads", image.read_bytes(), "application/octet-stream")
    payload = {"upload_id": upload["id"], "style": "botanical" if "--packaging" in sys.argv else "travertine"}
    if not provider["configured"] or (provider["requires_paid_consent"] and "--allow-paid" not in sys.argv):
        try:
            api("/api/vision/analyze", payload)
        except HTTPError as error:
            assert error.code == (403 if provider["configured"] else 503), error.code
            assert json.load(error)["detail"]
        else:
            raise AssertionError("An unapproved analysis was accepted.")
        print("Real upload and analysis availability gate verified. No inference requested.")
        return

    if provider["requires_paid_consent"]:
        payload["allow_paid"] = True
    result = api("/api/vision/analyze", payload)
    brief = result["brief"]
    assert result["schema_version"] == 1 and result["upload_id"] == upload["id"]
    batch = api("/api/batches", {
        "upload_id": upload["id"], "styles": [payload["style"]], "product": brief["product"], "category": brief["category"],
        "prompt": brief["positive_prompt"], "negative_prompt": brief["negative_prompt"], "workflow": "studio",
    })
    final = eventually(lambda: api("/api/batches/" + batch["id"]), lambda state: state["done"])
    assert final["counts"] == {"succeeded": 1}, final
    item, = final["items"]
    assert call(BASE + item["image_url"]).startswith(b"\x89PNG")
    output = ROOT / "data" / ("vision-verification-packaging.json" if "--packaging" in sys.argv else "vision-verification.json")
    output.write_text(json.dumps({"result": result, "batch": final}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Real image analysis, shooting plan and generation verified.", item["image_url"])


if __name__ == "__main__":
    main()
