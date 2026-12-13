"""Creative static ad layouts and local foreground preparation."""

import io
import json
import re
import time
from threading import Lock
from urllib.error import URLError
from uuid import uuid4

from . import ad_art, ad_render, comfy
from .config import DATA, ROOT
from .quality import Image
from PIL import ImageDraw, ImageOps

PALETTES = {
    "portal": ("#201422", "#f8ecdf", "#663c4a", "#ebad85", "FORM"),
    "orbit": ("#101c32", "#ecf3f6", "#244c72", "#89c9ef", "ORBIT"),
    "diagonal": ("#153d31", "#f4ebd7", "#29594a", "#f28c63", "In Focus"),
}
cutout_lock = Lock()


def choose(category, product):
    label = f"{category or ''} {product}".lower()
    if re.search(r"耳机|数码|电子|headphones?|camera|digital", label):
        return "portal"
    if re.search(r"香水|护肤|玻璃|化妆|perfume|fragrance|skincare|glass", label):
        return "orbit"
    return "diagonal"


def archived_cutout(asset_id):
    folder = ROOT / "data/comfy/output/project2/foreground"
    return next(iter(sorted(folder.glob(f"{asset_id}_*.png"))), None)


def fetch_cutout(source, mime):
    graph = json.loads(comfy.STUDIO_TEMPLATE)
    graph = {node: graph[node] for node in ("8", "17", "21", "22", "23", "24")}
    graph["17"]["inputs"]["image"] = comfy.upload(source, mime)
    graph["8"]["class_type"] = "PreviewImage"
    del graph["8"]["inputs"]["filename_prefix"]
    identifier = comfy.read_json("/prompt", {"prompt": graph})["prompt_id"]
    deadline = time.monotonic() + 95
    while time.monotonic() < deadline:
        result = comfy.history(identifier)
        if result:
            foreground = result.get("outputs", {}).get("8", {}).get("images", [])
            if foreground:
                return comfy.image_bytes(foreground[0])
            break
        time.sleep(.75)
    raise RuntimeError("本地商品抠图暂不可用，请检查 ComfyUI 或选择标准排版。")


def subject(asset_id, metadata):
    folder = DATA / "advertising" / "foreground"
    folder.mkdir(parents=True, exist_ok=True)
    cached = folder / f"{asset_id}.png"
    with cutout_lock:
        if cached.is_file():
            with Image.open(cached) as foreground:
                return foreground.convert("RGBA")
        source_path = DATA / "uploads" / metadata["source"]
        prior = archived_cutout(asset_id)
        try:
            with Image.open(source_path) as original:
                foreground = original.convert("RGBA")
            if foreground.getchannel("A").getextrema()[0] > 32:
                content = prior.read_bytes() if prior else fetch_cutout(source_path, metadata["mime"])
                with Image.open(io.BytesIO(content)) as masked:
                    alpha = masked.convert("RGBA").getchannel("A")
                if foreground.size != alpha.size:
                    raise ValueError("Subject and mask dimensions differ")
                foreground.putalpha(alpha)
            if metadata["source_floor"]:
                floor = round(foreground.height*metadata["source_floor"]/100)
                foreground = foreground.crop((0, 0, foreground.width, floor))
            foreground = ad_art.trim(foreground)
        except (OSError, URLError, comfy.ComfyRejected, ValueError, KeyError) as error:
            raise RuntimeError("无法准备主体透明图，请检查原图和 ComfyUI，或选择标准排版。") from error
        temporary = folder / f"{uuid4()}.png"
        foreground.save(temporary)
        temporary.replace(cached)
        return foreground


def placed_photo(canvas, path, box, fill, corner=0):
    x, y, width, height = box
    with Image.open(path) as original:
        photo = ImageOps.contain(original.convert("RGB"), (width, height), Image.Resampling.LANCZOS)
    panel = Image.new("RGB", (width, height), fill)
    panel.paste(photo, ((width-photo.width)//2, (height-photo.height)//2))
    if corner:
        mask = Image.new("L", panel.size)
        ImageDraw.Draw(mask).polygon([(0, 0), (width, 0), (width, height-corner),
                                     (width-corner, height), (0, height)], fill=255)
        canvas.paste(panel, (x, y), mask)
    else:
        canvas.paste(panel, (x, y))


def print_layout(draft, paths, art, style, kind):
    dark, paper, ink, accent, _ = PALETTES[style]
    flyer = kind == "flyer"
    width, height = (2480, 3508) if flyer else (1600, 2550)
    k = width / 1600
    px = lambda n: round(n*k)
    margin = px(84)
    canvas = Image.new("RGB", (width, height), paper)
    hero = art.crop((0, 136 if flyer else 0, 1440, 1536)).convert("RGB")
    hero_height = px(1520 if not flyer else 1110)
    hero.thumbnail((width, hero_height), Image.Resampling.LANCZOS)
    # Preserve the framing of the portrait hero while letting the paper panel overlap it.
    ImageDraw.Draw(canvas).rectangle((0, 0, width, hero_height), fill=dark)
    if flyer:
        canvas.paste(hero, (width-hero.width, 0))
    else:
        hero = ImageOps.fit(art.crop((0, 0, 1440, 1450)).convert("RGB"), (width, hero_height),
                            Image.Resampling.LANCZOS, centering=(.5, .38))
        canvas.paste(hero, (0, 0))
    draw = ImageDraw.Draw(canvas)
    text = ad_render.typography
    if flyer:
        ad_art.fitted(canvas, (margin, px(96)), draft.brand, px(27), px(440), paper, ad_art.CN)
        draw.line((margin, px(206), px(456), px(206)), fill=accent, width=px(3))
        text(draw, draft.headline, margin, px(296), px(482), px(67), paper, True, 4)
        text(draw, draft.tagline, margin, px(718), px(450), px(32), paper, lines=5)
    edge_y = hero_height - px(40)
    draw.polygon([(0, edge_y + px(112)), (width, edge_y-px(38)), (width, height), (0, height)], fill=paper)
    draw.line((0, edge_y+px(106), width, edge_y-px(44)), fill=accent, width=px(7))
    body = hero_height + px(102)
    wide = width - 2*margin
    column = px(664)
    if not flyer:
        next_line = text(draw, draft.headline, margin, body, wide, px(74), dark, True, 2)
        body = next_line + px(18)
    text(draw, "商品介绍", margin, body, column, px(28), ink, lines=1)
    description_end = text(draw, draft.description, margin, body+px(54), column, px(31), dark, lines=7)
    facts_x = width - margin - column
    text(draw, "商品信息", facts_x, body, column, px(28), ink, lines=1)
    fact_y = body + px(54)
    for fact in draft.facts or [draft.product]:
        next_fact = text(draw, fact, facts_x+px(36), fact_y, column-px(40), px(25), dark, lines=3)
        draw.ellipse((facts_x, fact_y+px(10), facts_x+px(11), fact_y+px(21)), fill=ink)
        fact_y = next_fact + px(9)
    foot = height - px(129)
    supporting = paths[1:3] or paths[:1]
    body_end = max(description_end, fact_y)
    # Keep the image strip anchored to the bottom grid even when the brief is short.
    y = max(body_end+px(30), foot-px(427))
    gap = px(30)
    image_height = foot-y-px(82)
    if image_height >= px(75):
        widths = [wide] if len(supporting)==1 else [int((wide-gap)*.57), (wide-gap)-int((wide-gap)*.57)]
        x = margin
        for index, (path, card_width) in enumerate(zip(supporting, widths)):
            placed_photo(canvas, path, (x, y, card_width, image_height), dark, px(28))
            caption = draft.captions[index+1] if len(paths)>1 else draft.captions[0]
            text(draw, caption, x, y+image_height+px(13), card_width, px(24), ink, lines=2)
            x += card_width+gap
    draw.line((margin, foot, width-margin, foot), fill=ink, width=px(2))
    text(draw, draft.product, margin, foot+px(21), column, px(24), dark, lines=2)
    text(draw, draft.cta, facts_x, foot+px(21), column, px(24), ink, lines=2)
    return canvas


def still(draft, paths, metadata, kind, destination):
    design = choose(metadata["category"], draft.product) if draft.design_style == "auto" else draft.design_style
    _, paper, _, _, word = PALETTES[design]
    word = draft.art_word.strip() or word
    copy = {"word": word, "typeface": ad_art.BOLD if word.isascii() else ad_art.CN,
            "brand": draft.brand, "headline": draft.headline, "name": draft.product}
    art = ad_art.DESIGNS[design](subject(draft.images[0], metadata), copy, footer=kind=="poster")
    if kind == "poster":
        caption = draft.tagline + "  /  " + draft.cta
        ad_art.fitted(art, (78, 1721), caption, 24, 1280, paper, ad_art.CN)
        canvas = art.convert("RGB").resize((1600, 2000), Image.Resampling.LANCZOS)
    else:
        canvas = print_layout(draft, paths, art, design, kind)
    canvas.save(destination, "PDF" if destination.suffix == ".pdf" else "PNG", resolution=300, dpi=(300, 300))
