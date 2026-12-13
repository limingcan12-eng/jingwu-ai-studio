"""Render layered campaign artwork from an existing transparent product cutout."""

import random
from pathlib import Path

import numpy as np
from .quality import Image
from PIL import ImageDraw, ImageEnhance, ImageFilter, ImageFont

WIDTH, HEIGHT = 1440, 1800
FONTS = Path("C:/Windows/Fonts")
SANS, BOLD, SERIF = "bahnschrift.ttf", "impact.ttf", "georgiai.ttf"
CN, CN_SERIF = "msyh.ttc", "simsun.ttc"


def rgb(value):
    return tuple(bytes.fromhex(value.removeprefix("#")))


def typography(canvas, xy, copy, size, color, font=SANS, **style):
    face = ImageFont.truetype(str(FONTS / font), size)
    ImageDraw.Draw(canvas).text(xy, copy, fill=color, font=face, **style)


def fitted(canvas, xy, copy, size, width, color, font):
    draw = ImageDraw.Draw(canvas)
    face = ImageFont.truetype(str(FONTS / font), size)
    measured = max(1, draw.textlength(copy, font=face))
    typography(canvas, xy, copy, max(12, min(size, int(size*width/measured))), color, font)


def glow(base, lights, seed=12):
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    pixels = np.empty((HEIGHT, WIDTH, 3), dtype=np.float32)
    pixels[:] = rgb(base)
    for center, spread, color, strength in lights:
        intensity = np.exp(-((x-center[0])/spread[0])**2 - ((y-center[1])/spread[1])**2)
        pixels += intensity[..., None] * np.array(rgb(color)) * strength
    noise = np.random.default_rng(seed).normal(0, 1.6, (HEIGHT, WIDTH, 1))
    return Image.fromarray(np.uint8(np.clip(pixels+noise, 0, 255))).convert("RGBA")


def composite(canvas, layer, blur=0):
    canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)


def product_shape(source, height, rotation):
    ratio = min(height/source.height, WIDTH*.93/source.width)
    product = source.resize((max(1, round(source.width*ratio)), max(1, round(source.height*ratio))),
                            Image.Resampling.LANCZOS)
    return product.rotate(rotation, Image.Resampling.BICUBIC, expand=True)


def subject(canvas, image, center, edge, brightness=1):
    position = (round(center[0]-image.width/2), round(center[1]-image.height/2))
    if brightness != 1:
        adjusted = ImageEnhance.Brightness(image.convert("RGB")).enhance(brightness).convert("RGBA")
        adjusted.putalpha(image.getchannel("A"))
        image = adjusted
    aura = Image.new("RGBA", canvas.size)
    aura.paste(rgb(edge), position, image.getchannel("A"))
    composite(canvas, aura, 34)
    canvas.alpha_composite(image, position)
    return image, position


def rail(canvas, points, color, width=4, softness=20):
    beam = Image.new("RGBA", canvas.size)
    ImageDraw.Draw(beam).line(points, fill=color, width=width, joint="curve")
    composite(canvas, beam, softness)
    composite(canvas, beam)


def sparks(canvas, seed, box, palette, streak=False):
    rng = random.Random(seed)
    layer = Image.new("RGBA", canvas.size)
    draw = ImageDraw.Draw(layer)
    for index in range(84):
        x = rng.randrange(box[0], box[2])
        y = rng.randrange(box[1], box[3])
        radius = rng.choices([1, 2, 3, 6, 9], [32, 27, 18, 6, 2])[0]
        color = (*rgb(palette), rng.randrange(45, 190))
        if streak and index % 7 == 0:
            draw.line((x, y, x + 7*radius, y - 2*radius), fill=color, width=radius)
        else:
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
    composite(canvas, layer, 6)
    composite(canvas, layer)


def header(canvas, brand, label, tone):
    fitted(canvas, (72, 72), brand, 30, 990, tone, CN)
    typography(canvas, (1368, 72), label, 24, tone, anchor="ra")
    ImageDraw.Draw(canvas).line((72, 122, 1368, 122), fill=tone, width=1)


def closing(canvas, headline, name, tone):
    fitted(canvas, (73, 1577), headline, 66, 1288, tone, CN_SERIF)
    fitted(canvas, (78, 1670), name, 29, 1280, tone, CN)


def portal(source, copy, footer=True):
    canvas = glow("09080d", [((830, 840), (560, 565), "692542", .77),
                            ((1170, 1150), (290, 510), "bd5632", .63)])
    edge = (247, 159, 106, 218)
    vanishing = (825, 745)
    for point in ((-80, 330), (-80, 1580), (1520, 160), (1520, 1610)):
        rail(canvas, [point, vanishing], (217, 121, 84, 76), 2)
    rear = [(183, 526), (1113, 297), (1276, 1128), (355, 1378), (183, 526)]
    rail(canvas, rear, edge, 5)
    rail(canvas, [(308, 579), (1054, 396), (1182, 1080), (448, 1268), (308, 579)],
         (241, 169, 126, 115), 2)
    fitted(canvas, (67, 300), copy["word"], 350, 1270, "#efd9c3", copy["typeface"])
    sparks(canvas, 92, (118, 466, 1360, 1490), "ffb985")
    image = product_shape(source, 1210, -13)
    subject(canvas, image, (793, 951), "764e5e", 1.02)
    rail(canvas, [(355, 1378), (547, 1326)], (255, 189, 143, 242), 7)
    rail(canvas, [(1123, 1169), (1276, 1128), (1231, 896)], (255, 180, 120, 255), 7)
    sparks(canvas, 32, (258, 1160, 1290, 1510), "ffbf8b", True)
    header(canvas, copy["brand"], "01 / PORTAL", "#f4ddca")
    if footer:
        closing(canvas, copy["headline"], copy["name"], "#f4ddca")
    return canvas


def orbital(source, copy, footer=True):
    canvas = glow("071528", [((637, 881), (560, 642), "1c4c9b", 1.5),
                            ((1124, 1080), (400, 480), "1465ae", .95)])
    ring = Image.new("RGBA", canvas.size)
    pen = ImageDraw.Draw(ring)
    for index in range(7):
        pad = 50*index
        pen.ellipse((85+pad, 255+pad, 1370-pad, 1520-pad),
                    outline=(113, 211, 255, 165-index*15), width=2)
    composite(canvas, ring, 8)
    composite(canvas, ring)
    fitted(canvas, (73, 236), copy["word"], 366, 1280, "#a8e8ff", copy["typeface"])
    image = product_shape(source, 1110, 18)
    subject(canvas, image, (760, 961), "3278ad", .97)
    arc = Image.new("RGBA", canvas.size)
    pen = ImageDraw.Draw(arc)
    pen.arc((-220, 585, 1690, 1350), 14, 156, fill=(158, 225, 255, 255), width=8)
    pen.arc((-220, 612, 1690, 1392), 14, 155, fill=(98, 173, 228, 195), width=3)
    composite(canvas, arc, 15)
    composite(canvas, arc)
    sparks(canvas, 81, (130, 970, 1348, 1480), "a3e4ff", True)
    header(canvas, copy["brand"], "02 / ORBIT", "#bfe9ff")
    if footer:
        closing(canvas, copy["headline"], copy["name"], "#e1f4ff")
    return canvas


def cut(source, copy, footer=True):
    canvas = glow("165840", [((700, 420), (620, 540), "3a8059", .8),
                            ((795, 1480), (510, 450), "224632", .8)])
    draw = ImageDraw.Draw(canvas)
    draw.polygon(((0, 0), (1440, 0), (1440, 689), (0, 1200)), fill="#ede5cf")
    draw.polygon(((0, 1200), (1440, 689), (1440, 740), (0, 1259)), fill="#f98255")
    words = copy["word"].split(maxsplit=1)
    typography_font = CN_SERIF if copy["typeface"] == CN else SERIF
    fitted(canvas, (73, 240), words[0], 272, 1200, "#203629", typography_font)
    if len(words) > 1:
        fitted(canvas, (84, 495), words[1], 245, 1150, "#203629", typography_font)
    rails = Image.new("RGBA", canvas.size)
    draw = ImageDraw.Draw(rails)
    for index in range(17):
        y = 1040+index*22
        draw.line((0, y+445, 1440, y-65), fill=(236, 225, 190, 69-index*3), width=2)
    composite(canvas, rails)
    image = product_shape(source, 1115, -24)
    subject(canvas, image, (881, 960), "313b1e", 1.04)
    rail(canvas, [(0, 1424), (480, 1254), (680, 1183)], (247, 237, 199, 216), 3, 9)
    rail(canvas, [(1170, 1009), (1440, 913)], (247, 237, 199, 238), 3, 9)
    header(canvas, copy["brand"], "03 / DIAGONAL", "#203629")
    if footer:
        closing(canvas, copy["headline"], copy["name"], "#fff4d9")
    return canvas


DESIGNS = {"portal": portal, "orbit": orbital, "diagonal": cut}


def trim(source):
    alpha = source.getchannel("A")
    box = alpha.point(lambda value: 255 if value > 32 else 0).getbbox()
    if not box or alpha.getextrema()[0] > 32:
        raise ValueError("主体透明蒙版不可用。")
    return source.crop(box)


def prepare(source_path, destination, copy):
    destination.mkdir(parents=True, exist_ok=True)
    with Image.open(source_path) as original:
        source = trim(original.convert("RGBA"))
    source.save(destination / "subject.png")
    copy = {**copy, "typeface": BOLD if copy["word"].isascii() else CN}
    for name, render in DESIGNS.items():
        poster = render(source, copy).convert("RGB")
        poster.save(destination / f"{name}.png")
        poster.thumbnail((440, 550))
        poster.save(destination / f"{name}-preview.jpg", quality=94)


def cli():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subject", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--headline", required=True)
    parser.add_argument("--word", default="FORM")
    parser.add_argument("--brand", default="JINGWU STUDIO")
    args = parser.parse_args()
    prepare(args.subject, args.output, vars(args))
