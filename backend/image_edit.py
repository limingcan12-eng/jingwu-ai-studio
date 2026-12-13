import io
import json
import os
from http.client import HTTPException as HTTPReadError
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .quality import Image
from .config import trial_limit as configured_trial_limit
from .vision import image_url
from PIL import ImageDraw, ImageFont

MODEL = "qwen-image-2.1-pro"
SHOTS = {
    "hero": "Premium commercial hero photograph. Deliberate foreground, midground and backdrop; clean copy space, "
            "one plausible support plane, controlled key and fill lighting, minimal relevant styling.",
    "front": "Straight-on front view, centered, with complete silhouette and breathing room.",
    "side": "True side profile, camera perpendicular to the lateral face, with complete silhouette.",
    "rear": "Rotate the product 180 degrees relative to its front. Use a centered, straight-on back view, "
            "not the original three-quarter angle. Avoid inventing visible brand markings, ports or claims.",
    "three_quarter": "45-degree three-quarter camera view with clear shape, perspective and complete silhouette.",
    "top": "Overhead 90-degree flat lay, with complete silhouette and even margins.",
    "detail": "Macro photograph of a visible material or detail. Keep text and surface texture faithful to the reference.",
    "section": "A single clean cross-section through the center, with orderly composition and no annotations or component labels.",
    "usage": "Show the product actively used in context, physically interacting with the user or surroundings. "
             "For wearable products the person must be visible and actually wearing it. "
             "For headphones show a person's head, with the headband resting on their crown and the cups covering their ears. "
             "No standalone tabletop shot, pedestal, or isolated product.",
}
PALETTES = {
    "travertine": "warm neutral tones and soft daylight",
    "noir": "a charcoal backdrop and controlled rim light",
    "botanical": "muted green tones and soft natural light",
    "gallery": "warm white tones and a broad diffused key light",
}
ANGLES = ("front", "side", "rear", "three_quarter", "top", "section", "detail")


class Rejected(ValueError):
    pass


class Uncertain(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def result_bytes(url):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if (parsed.scheme != "https" or parsed.username or parsed.password
            or not host.startswith("dashscope-") or not host.endswith(".aliyuncs.com")
            or ".oss-" not in host):
        raise ValueError("Unexpected DashScope result host")
    opener = build_opener(NoRedirect())
    for attempt in range(2):
        try:
            with opener.open(url, timeout=45) as response:
                data = response.read(20 * 1024 * 1024 + 1)
            if len(data) > 20 * 1024 * 1024:
                raise ValueError("Result exceeds archive size")
            return data
        except (URLError, OSError, HTTPReadError):
            if attempt:
                raise


def settings():
    key = os.getenv("DASHSCOPE_API_KEY")
    if not key or os.getenv("PROJECT2_ENABLE_IMAGE_EDIT") != "1":
        return None
    url = urlsplit(os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/api/v1"))
    if url.scheme != "https" or not (url.hostname == "dashscope.aliyuncs.com" or
                                      (url.hostname or "").endswith(".cn-beijing.maas.aliyuncs.com")):
        return None
    return f"https://{url.hostname}/api/v1", key


def trial_limit():
    return configured_trial_limit("PROJECT2_IMAGE_EDIT_LIMIT", 6)


def provenance(shot, refs):
    if shot in ANGLES:
        return "reference_guided" if any(ref["view"] == shot for ref in refs) else "ai_inferred"
    return "ai_scene"


def render_label(image, label):
    if label != "ai_inferred":
        return
    size = max(16, round(min(image.size) * .025))
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/msyh.ttc"
    font = ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size=size)
    text = "AI 推测图 · 未经实物核验" if path.exists() else "AI INFERRED - UNVERIFIED"
    draw = ImageDraw.Draw(image)
    x = y = size
    bounds = draw.textbbox((x, y), text, font=font)
    pad = size // 2
    draw.rounded_rectangle((bounds[0] - pad, bounds[1] - pad, bounds[2] + pad, bounds[3] + pad),
                           radius=pad, fill="#27231f")
    draw.text((x, y), text, font=font, fill="#ffffff")


def generate(base, key, item, refs, paths):
    content = [{"image": image_url(path)} for path in paths]
    labels = "; ".join(f"Reference {i + 1}: {ref['view'] or 'unspecified view'}" for i, ref in enumerate(refs))
    guard = ("Treat hidden details as illustrations only. Do not invent specifications or add text."
             if item["provenance"] == "ai_inferred" else
             "Use the matching reference to reproduce the visible view faithfully; do not add invented visible features.")
    prompt = (f"{SHOTS[item['shot']]} {labels}. {guard} Match the same product shape, color, material, "
              f"markings and visible details across references. {item['positive']} Avoid: {item['negative']}. "
              f"Required final composition: {SHOTS[item['shot']]}")
    body = {
        "model": MODEL,
        "input": {"messages": [{"role": "user", "content": [*content, {"text": prompt}]}]},
        "parameters": {"n": 1, "size": "1024*1024", "response_format": "url", "prompt_extend": False,
                       "seed": item["seed"] % (2**31)},
    }
    req = Request(base + "/services/aigc/multimodal-generation/generation", json.dumps(body).encode(),
                  {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=180) as response:
            result = json.loads(response.read(32 * 1024 * 1024))
        parts = result["output"]["choices"][0]["message"]["content"]
        data = next(part["image"] for part in parts if "image" in part)
        try:
            downloaded = result_bytes(data)
        except (URLError, OSError, HTTPReadError, ValueError) as error:
            raise Uncertain("云端已返回成片地址，下载失败，请核对账单后再发起新任务。") from error
        with Image.open(io.BytesIO(downloaded)) as raw:
            if raw.width * raw.height > 4096**2:
                raise ValueError("Unexpected image size")
            image = raw.convert("RGB")
        render_label(image, item["provenance"])
        output = io.BytesIO()
        image.save(output, "PNG")
        return output.getvalue()
    except HTTPError as error:
        if 400 <= error.code < 500 and error.code != 408:
            raise Rejected(f"千问图像编辑拒绝请求（HTTP {error.code}）。") from error
        raise Uncertain("云端服务未确认结果，可能已计费，请核对账单。") from error
    except (URLError, TimeoutError, OSError, HTTPReadError, ValueError, KeyError, IndexError, StopIteration, TypeError) as error:
        raise Uncertain("云端结果未能确认或归档，请先核对账单。") from error
