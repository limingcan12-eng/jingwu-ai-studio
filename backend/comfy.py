import hashlib
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from .config import COMFY_URL, WORKFLOW

TEMPLATE = WORKFLOW.read_bytes()
WORKFLOW_VERSION = hashlib.sha256(TEMPLATE).hexdigest()
STUDIO_TEMPLATE = WORKFLOW.with_name("product-studio.api.json").read_bytes()
STUDIO_VERSION = hashlib.sha256(STUDIO_TEMPLATE).hexdigest()


class ComfyRejected(Exception):
    """ComfyUI explicitly rejected a request."""


def request(path, data=None, content_type="application/json", timeout=12):
    req = Request(COMFY_URL + path, data=data, headers={"Content-Type": content_type})
    try:
        with urlopen(req, timeout=timeout) as response:
            return response.read()
    except HTTPError as error:
        if 400 <= error.code < 500:
            details = error.read(2048).decode("utf-8", errors="replace")
            raise ComfyRejected(f"ComfyUI HTTP {error.code}: {details}") from error
        raise


def read_json(path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    return json.loads(request(path, data))


def upload(path, mime):
    boundary = uuid4().hex
    headers = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{path.name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode()
    body = headers + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    result = json.loads(request("/upload/image", body, f"multipart/form-data; boundary={boundary}"))
    return "/".join(part for part in (result["subfolder"], result["name"]) if part)


def submit(item, upload_name, dimensions=None):
    graph = json.loads(STUDIO_TEMPLATE if dimensions else TEMPLATE)
    graph["17"]["inputs"]["image"] = upload_name
    graph["10"]["inputs"]["text"] = item["positive"]
    graph["11"]["inputs"]["text"] = item["negative"]
    graph["12"]["inputs"]["seed"] = item["seed"]
    graph["7"]["inputs"]["filename_prefix"] = "project2/" + item["prompt_id"]
    if dimensions:
        width, height = dimensions
        graph["19"]["inputs"].update(width=width, height=height)
        graph["8"]["inputs"]["filename_prefix"] = "project2/foreground/" + item["prompt_id"]
    return read_json("/prompt", {"prompt": graph, "prompt_id": item["prompt_id"]})


def history(prompt_id):
    return read_json(f"/history/{prompt_id}").get(prompt_id)


def image_bytes(image):
    params = {key: image[key] for key in ("filename", "subfolder", "type")}
    return request("/view?" + urlencode(params), timeout=30)
