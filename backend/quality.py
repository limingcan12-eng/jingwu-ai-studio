import io
import json
import sys
from os import fstat

import numpy as np

from .config import COMFY_PILLOW_PATH

try:
    from PIL import Image
except ModuleNotFoundError as error:
    if error.name != "PIL" or not (COMFY_PILLOW_PATH / "PIL").is_dir():
        raise
    sys.path.append(str(COMFY_PILLOW_PATH))
    from PIL import Image

MIN_SIDE = 768
SHARPNESS_THRESHOLD = 45.0
MAX_PIXELS = 4096 * 4096
PNG_END = bytes.fromhex("0000000049454e44ae426082")


def invalid(reason):
    return {"integrity": "failed", "width": None, "height": None, "resolution": None,
            "sharpness_score": None, "sharpness": None, "hints": [reason]}


def inspect_png(content):
    try:
        if not content.endswith(PNG_END):
            return invalid("PNG is incomplete or has an invalid end marker.")
        with Image.open(io.BytesIO(content), formats=["PNG"]) as image:
            width, height = image.size
            if width * height > MAX_PIXELS:
                return invalid("Image exceeds the 16 megapixel inspection limit.")
            image.verify()
        with Image.open(io.BytesIO(content), formats=["PNG"]) as image:
            image.load()
            grayscale = image.convert("L")
            grayscale.thumbnail((512, 512), Image.Resampling.LANCZOS)
            values = np.asarray(grayscale, dtype=np.float32)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return invalid("PNG decoding or integrity verification failed.")
    sharpness = None
    if min(values.shape) >= 3:
        center = values[1:-1, 1:-1]
        laplacian = values[:-2, 1:-1] + values[2:, 1:-1] + values[1:-1, :-2] + values[1:-1, 2:] - 4 * center
        sharpness = round(float(laplacian.var()), 2)
    hints = []
    resolution = "passed" if min(width, height) >= MIN_SIDE else "low_resolution"
    clarity = "unavailable" if sharpness is None else "passed" if sharpness >= SHARPNESS_THRESHOLD else "review"
    if resolution != "passed":
        hints.append(f"Short side is below {MIN_SIDE} px.")
    if clarity != "passed":
        hints.append("Review fine product details and edges at full size. Low texture can reduce this score.")
    return {"integrity": "passed", "width": width, "height": height, "resolution": resolution,
            "sharpness_score": sharpness, "sharpness": clarity, "hints": hints}


def save_report(db, prompt_id, stat, report):
    db.execute("""
        INSERT INTO image_quality VALUES (?, ?, ?, ?)
        ON CONFLICT(prompt_id) DO UPDATE SET
            file_size=excluded.file_size, modified_ns=excluded.modified_ns, report=excluded.report
    """, (prompt_id, stat.st_size, stat.st_mtime_ns, json.dumps(report)))


def report_for(db, prompt_id, path):
    try:
        with path.open("rb") as image:
            stat = fstat(image.fileno())
            cached = db.execute("SELECT * FROM image_quality WHERE prompt_id=?", (prompt_id,)).fetchone()
            if cached and (cached["file_size"], cached["modified_ns"]) == (stat.st_size, stat.st_mtime_ns):
                return json.loads(cached["report"])
            report = inspect_png(image.read())
    except OSError:
        return invalid("Archived image is missing or cannot be read.")
    save_report(db, prompt_id, stat, report)
    return report
