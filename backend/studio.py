import io

import numpy as np

from .quality import Image
from PIL import ImageDraw, ImageFilter

SCENES = {
    "travertine": "warm ivory and beige limestone studio, matte travertine worktop across the full width, warm sunlight from upper left, subtle architectural shadows at edges",
    "noir": "charcoal studio, dark matte slate worktop across the full width, controlled key light from upper left, soft graphite gradients and grazing rim light",
    "botanical": "muted eucalyptus green studio, matte pale natural stone worktop across the full width, soft leaf shadows cast at the edges by light from upper left",
    "gallery": "warm white gallery, matte cream worktop across the full width, diffused softbox light from upper left, clean layered off-white tones",
}


def canvas(path):
    with Image.open(path) as source:
        ratio = source.width / source.height
    if ratio >= 1.2:
        return 1152, 768
    if ratio <= 1 / 1.2:
        return 768, 1152
    return 1024, 1024


def compose(background, cutout, source_path, style, source_floor=None):
    with Image.open(io.BytesIO(background)) as image:
        scene = image.convert("RGBA")
    with Image.open(io.BytesIO(cutout)) as image, Image.open(source_path) as source:
        if image.mode != "RGBA" or image.size != source.size:
            raise ValueError("抠图结果缺少有效的透明遮罩。")
        foreground = source.convert("RGBA")
        if foreground.getchannel("A").getextrema()[0] == 255:
            foreground.putalpha(image.getchannel("A"))
        if source_floor is not None:
            foreground = foreground.crop((0, 0, foreground.width, round(foreground.height * source_floor / 100)))

    alpha = foreground.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value >= 72 else 0).getbbox()
    if not bounds or (bounds[2] - bounds[0]) * (bounds[3] - bounds[1]) < alpha.width * alpha.height * .005:
        raise ValueError("未识别到可用的商品主体，请尝试背景更干净的原图。")
    foreground = foreground.crop(bounds)
    width, height = scene.size
    scale = min(width * .76 / foreground.width, height * .66 / foreground.height, 1.4)
    foreground = foreground.resize(
        (max(1, round(foreground.width * scale)), max(1, round(foreground.height * scale))),
        Image.Resampling.LANCZOS,
    )
    x = (width - foreground.width) // 2
    baseline = round(height * (.92 if style == "botanical" else .82))
    y = baseline - foreground.height

    # Project the lowest visible parts onto the surface and soften the falloff.
    alpha = np.asarray(foreground.getchannel("A"))
    points = np.flatnonzero(np.any(alpha[-max(3, foreground.height // 13):] >= 128, axis=0))
    if not points.size:
        points = np.array([foreground.width // 3, foreground.width * 2 // 3])
    left, right = x + int(points.min()), x + int(points.max())
    span = max(right - left, round(width * .035))
    center = (left + right) / 2
    for opacity, expansion, drift, depth, blur in (
        (69, .24, .05, .038, .020),
        (107, .035, .005, .008, .005),
    ):
        shade = Image.new("L", scene.size)
        half = span * (.5 + expansion)
        offset = width * drift
        ImageDraw.Draw(shade).ellipse(
            (center - half + offset, baseline - height * depth * .35,
             center + half + offset, baseline + height * depth), fill=opacity,
        )
        layer = Image.new("RGBA", scene.size, (30, 24, 19))
        layer.putalpha(shade.filter(ImageFilter.GaussianBlur(max(1, width * blur))))
        scene.alpha_composite(layer)

    scene.alpha_composite(foreground, (x, y))
    output = io.BytesIO()
    scene.convert("RGB").save(output, format="PNG")
    return output.getvalue()
