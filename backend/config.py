import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("PROJECT2_DATA_DIR", ROOT / "data" / "studio")).resolve()
COMFY_URL = os.environ.get("PROJECT2_COMFY_URL", "http://127.0.0.1:8188").rstrip("/")
WORKFLOW = ROOT / "workflows" / "product-background.sdxl.api.json"
MAX_UPLOAD = 12 * 1024 * 1024
MAX_IMAGES = 12
COMFY_PILLOW_PATH = Path(os.environ.get(
    "PROJECT2_PILLOW_PATH",
    r"D:\ComfyUI\ComfyUI_windows_portable\python_embeded\Lib\site-packages",
))
STYLES = {
    "travertine": "warm ivory travertine pedestal, beige studio, soft side sunlight",
    "noir": "charcoal studio, dark slate pedestal, narrow rim light and subtle reflections",
    "botanical": "muted eucalyptus green backdrop, soft foliage shadows, matte natural stone",
    "gallery": "warm white gallery, simple sculptural platform, diffuse daylight",
}


def trial_limit(variable, maximum):
    """Disable requests when their configured count cannot be read."""
    try:
        return max(0, min(maximum, int(os.environ.get(variable, "0"))))
    except ValueError:
        return 0
