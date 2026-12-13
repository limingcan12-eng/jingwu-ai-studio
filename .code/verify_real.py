"""Exercise project milestones against a real local ComfyUI instance."""

import argparse
import json
import os
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path
from tempfile import mkdtemp
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PORTABLE = Path(r"D:\ComfyUI\ComfyUI_windows_portable")
SAMPLE = PORTABLE / "ComfyUI/input/sdxl_simple_00002_.png"
API_PORT = int(os.environ.get("PROJECT2_VERIFY_API_PORT", "8001"))
API = f"http://127.0.0.1:{API_PORT}"
OPENER = build_opener(ProxyHandler({}))


def call(url, body=None, mime="application/json"):
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    with OPENER.open(Request(url, body, {"Content-Type": mime}), timeout=8) as response:
        return response.read()


def json_api(path, body=None):
    return json.loads(call(API + path, body))


def eventually(read, condition, timeout=300):
    deadline = time.monotonic() + timeout
    latest = None
    while time.monotonic() < deadline:
        try:
            latest = read()
        except (URLError, TimeoutError) as error:
            latest = str(error)
        if not isinstance(latest, str) and condition(latest):
            return latest
        time.sleep(2)
    raise RuntimeError(f"Verification timed out: {latest}")


def service(args, cwd, log_path, env=None):
    with log_path.open("wb") as log:
        return subprocess.Popen(
            args, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def start_comfy(run):
    config = run / "comfy"
    directories = ["input", "output", "temp", "user"]
    options = []
    for name in directories:
        target = config / name
        target.mkdir(parents=True, exist_ok=True)
        options.extend([f"--{name}-directory", str(target)])
    return service([
        str(PORTABLE / "python_embeded/python.exe"), "-B", "-s", "ComfyUI/main.py",
        "--windows-standalone-build", "--listen", "127.0.0.1", "--port", "8188",
        *options,
    ], PORTABLE, run / "comfy.log")


def start_api(run, log):
    env = {**os.environ, "PROJECT2_DATA_DIR": str(run / "api"),
           "PROJECT2_COMFY_URL": "http://127.0.0.1:8188",
           "PROJECT2_ENABLE_DASHSCOPE": "0", "PROJECT2_ENABLE_IMAGE_EDIT": "0"}
    return service([
        sys.executable, "-B", "-m", "uvicorn", "backend.main:app",
        "--host", "127.0.0.1", "--port", str(API_PORT),
    ], ROOT, run / log, env)


def stop(process):
    if process is not None and process.poll() is None:
        process.terminate()
        process.wait(timeout=20)


def ready(process, read):
    if process.poll() is not None:
        raise RuntimeError(f"Service exited with code {process.returncode}. See this run's logs.")
    return read()


def upload(data):
    return json.loads(call(API + "/api/uploads", data, "image/png"))["id"]


def batch(upload_id, styles, **options):
    return json_api("/api/batches", {
        "upload_id": upload_id,
        "product": "luxury perfume bottle",
        "styles": styles,
        "prompt": "commercial fragrance photography, clean packaging, architectural shadows",
        **options,
    })


def images(result):
    assert result["percent"] == 100 and result["counts"] == {"succeeded": result["total"]}, result
    outputs = []
    for item in result["items"]:
        content = call(API + item["image_url"])
        assert content.startswith(b"\x89PNG\r\n\x1a\n")
        size = struct.unpack(">II", content[16:24])
        assert size == (1024, 1024), size
        assert item["generation_seconds"] is not None and item["generation_seconds"] >= 0, item
        outputs.append({
            "style": item["style"], "seed": item["seed"], "image": item["image_url"],
            "size": size, "bytes": len(content), "generation_seconds": item["generation_seconds"],
        })
    return outputs


def expect_error(path, status, body):
    try:
        json_api(path, body)
    except HTTPError as error:
        assert error.code == status, (error.code, error.read())
    else:
        raise AssertionError(f"Expected HTTP {status} for {path}")


def main(phase, reuse_comfy=False):
    for port in ((API_PORT,) if reuse_comfy else (8188, API_PORT)):
        with socket.socket() as probe:
            probe.settimeout(2)
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Port {port} is in use. Stop the local services before verification.")
    parent = DATA / "verification"
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(mkdtemp(prefix=f"{phase}-", dir=parent))
    print("Verification directory:", run.relative_to(ROOT), flush=True)
    comfy = api = None
    try:
        if not reuse_comfy:
            comfy = start_comfy(run)
        eventually(
            lambda: json.loads(call("http://127.0.0.1:8188/queue")) if reuse_comfy
            else ready(comfy, lambda: json.loads(call("http://127.0.0.1:8188/queue"))),
            lambda state: "queue_running" in state, 150,
        )
        api = start_api(run, "api.log")
        eventually(lambda: ready(api, lambda: json_api("/api/health")),
                   lambda state: state["comfyui"] == "connected", 35)
        if phase == "library":
            from library_smoke import verify_library

            verify_library(run)
            return
        if SAMPLE.is_file():
            sample = SAMPLE.read_bytes()
        else:
            from library_smoke import packshot

            sample = packshot("mug")
        upload_id = upload(sample)
        if phase == "single":
            original = batch(upload_id, ["travertine"], seed=274139)
            url = "/api/batches/" + original["id"]
            result = eventually(lambda: json_api(url), lambda state: state["done"])
            assert original["counts"] == {"queued": 1}, original
            evidence = images(result)
            print("PHASE 1 PASSED", original["id"], json.dumps(evidence), flush=True)
        else:
            original = batch(upload_id, ["noir", "botanical"])
            url = "/api/batches/" + original["id"]
            assert original["counts"] == {"queued": 2}
            assert len({item["seed"] for item in original["items"]}) == 2
            inflight = eventually(lambda: json_api(url), lambda state: state["counts"].get("running", 0) == 1)
            assert inflight["percent"] < 100
            stop(api)
            api = start_api(run, "api-after-restart.log")
            observed = set()

            def after_restart():
                state = json_api(url)
                observed.add(state["percent"])
                return state

            result = eventually(after_restart, lambda state: state["done"])
            assert [item["prompt_id"] for item in original["items"]] == [item["prompt_id"] for item in result["items"]]
            assert 50 in observed, observed
            evidence = images(result)
            print("BATCH PASSED", original["id"], sorted(observed), json.dumps(evidence), flush=True)

            expect_error("/api/batches", 422, {
                "upload_id": upload_id, "product": "perfume", "styles": ["noir", "noir"]
            })
            damaged_id = upload(sample)
            (run / "api/uploads" / (damaged_id + ".png")).write_bytes(sample[:33])
            failed = batch(damaged_id, ["gallery"], seed=272200)
            fail_url = "/api/batches/" + failed["id"]
            result = eventually(lambda: json_api(fail_url), lambda state: state["done"])
            item = result["items"][0]
            assert item["status"] == "failed" and item["error"], result
            (run / "api/uploads" / (damaged_id + ".png")).write_bytes(sample)
            item_url = fail_url + "/items/" + item["id"]
            json_api(item_url + "/retry", {})
            expect_error(item_url + "/retry", 409, {})
            fixed = eventually(lambda: json_api(fail_url), lambda state: state["done"])
            attempts = json_api(item_url + "/attempts")
            assert [entry["status"] for entry in attempts] == ["failed", "succeeded"], attempts
            assert fixed["items"][0]["seed"] == item["seed"]
            evidence = images(fixed)
            print("RETRY PASSED", failed["id"], item["error"], json.dumps(evidence), flush=True)
    finally:
        stop(api)
        stop(comfy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["single", "batch", "library"])
    parser.add_argument("--reuse-comfy", action="store_true")
    args = parser.parse_args()
    main(args.phase, args.reuse_comfy)
