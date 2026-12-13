import math
import shutil
import subprocess
import wave
from array import array
from pathlib import Path

from .quality import Image
from PIL import ImageDraw, ImageFont, ImageOps

FONTS = Path("C:/Windows/Fonts")


def typography(draw, text, x, y, width, size, color, serif=False, lines=5):
    font = ImageFont.truetype(str(FONTS / ("simsun.ttc" if serif else "msyh.ttc")), size)
    rows = []
    for string in text.splitlines() or [""]:
        row = ""
        for char in string:
            if row and draw.textlength(row + char, font=font) > width:
                rows.append(row)
                row = ""
            row += char
        rows.append(row)
    for row in rows[:lines]:
        draw.text((x, y), row, fill=color, font=font)
        y += round(size * 1.4)
    return y


def photo(canvas, path, bounds, matte):
    x, y, w, h = bounds
    with Image.open(path) as original:
        image = ImageOps.contain(original.convert("RGB"), (w, h), Image.Resampling.LANCZOS)
    ImageDraw.Draw(canvas).rectangle((x, y, x + w, y + h), fill=matte)
    canvas.paste(image, (x + (w - image.width) // 2, y + (h - image.height) // 2))


def still(draft, paths, kind, destination):
    width, height = {"poster": (1600, 2000), "detail": (1600, 2550), "flyer": (2480, 3508)}[kind]
    canvas = Image.new("RGB", (width, height), "#24211e" if kind == "poster" else "#f2ede4")
    draw = ImageDraw.Draw(canvas)
    margin = round(width * .065)
    light = kind == "poster"
    ink, gold = ("#f9efdb", "#d8b37d") if light else ("#28221b", "#8b693d")
    typography(draw, draft.brand, margin, round(height * .035), width - 2 * margin, round(width * .027), gold, lines=1)
    draw.line((margin, height * .082, width - margin, height * .082), fill=gold, width=max(2, width // 600))
    typography(draw, draft.headline, margin, round(height * .103), width - 2 * margin, round(width * .073), ink, True, 2)
    if kind == "poster":
        photo(canvas, paths[0], (margin, 520, width - 2 * margin, 1130), "#312b24")
        typography(draw, draft.tagline, margin, 1710, width - 2 * margin, 43, ink, lines=2)
        typography(draw, draft.product + "  /  " + draft.cta, margin, 1880, width - 2 * margin, 28, gold, lines=1)
    else:
        top = round(height * .23)
        photo(canvas, paths[0], (margin, top, width - 2 * margin, round(height * .31)), "#e0d6c6")
        y = round(height * .56)
        typography(draw, draft.description, margin, y, width - 2 * margin, round(width * .026), ink, lines=3)
        y = round(height * .65)
        gap = round(width * .03)
        column = (width - 2 * margin - gap) // 2
        for index, path in enumerate(paths[1:3]):
            x = margin + index * (column + gap)
            photo(canvas, path, (x, y, column, round(height * .19)), "#ded5c8")
            label = draft.captions[index + 1] if len(draft.captions) > index + 1 else ""
            typography(draw, label, x, y + round(height * .193), column, round(width * .023), ink, lines=2)
        draw.line((margin, height * .88, width - margin, height * .88), fill=gold, width=2)
        typography(draw, "  /  ".join(draft.facts) or draft.tagline, margin, round(height * .9),
                   width - 2 * margin, round(width * .023), ink, lines=2)
        typography(draw, draft.cta, margin, round(height * .96), width - 2 * margin, round(width * .021), gold, lines=1)
    canvas.save(destination, "PDF" if destination.suffix == ".pdf" else "PNG", resolution=300, dpi=(300, 300))


def sound(path, duration):
    rate = 24000
    chords = ((130.81, 196, 261.63), (110, 164.81, 220), (146.83, 220, 293.66))
    samples = array("h")
    for index in range(rate * duration):
        t = index / rate
        part = min(2, int(t * 3 / duration))
        gain = min(1, t, duration - t) * (.65 + .35 * math.sin(t * 1.57) ** 2)
        samples.append(int(1050 * gain * sum(math.sin(2 * math.pi * pitch * t) for pitch in chords[part])))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(samples.tobytes())


def run(*arguments):
    tool = shutil.which("ffmpeg")
    if not tool:
        raise RuntimeError("找不到现有 FFmpeg。")
    result = subprocess.run([tool, "-hide_banner", "-loglevel", "error", "-y", *map(str, arguments)],
                            capture_output=True, timeout=145)
    if result.returncode:
        raise RuntimeError("FFmpeg 无法处理该素材或导出视频。")


def video(draft, paths, directory, voice=None):
    count = 3
    durations = [draft.duration // count] * count
    durations[-1] += draft.duration % count
    parts = []
    for index, duration in enumerate(durations):
        canvas = Image.new("RGB", (1080, 1920), "#211d19" if index != 1 else "#342a23")
        draw = ImageDraw.Draw(canvas)
        typography(draw, draft.brand, 80, 105, 920, 32, "#d9b887", lines=1)
        draw.line((80, 190, 1000, 190), fill="#d9b887", width=2)
        photo(canvas, paths[min(index, len(paths) - 1)], (80, 370, 920, 920), "#312922")
        typography(draw, draft.headline if index == 0 else draft.product, 80, 1360, 920, 77, "#fff2de", True, 2)
        typography(draw, draft.captions[index], 80, 1570, 920, 45, "#f1d6b5", lines=3)
        frame, segment = directory / f"frame-{index}.png", directory / f"segment-{index}.mp4"
        canvas.save(frame)
        run("-i", frame, "-vf",
            f"zoompan=z='1+0.00022*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={duration*24}:s=1080x1920:fps=24,"
            f"fade=t=in:d=0.33,fade=t=out:st={duration-.34}:d=0.34,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", 20, "-threads", 3, segment)
        parts.append(segment)
    sequence = directory / "sequence.txt"
    sequence.write_text("".join(f"file '{part.name}'\n" for part in parts), encoding="ascii")
    target = directory / "video.mp4"
    args = ["-f", "concat", "-safe", 1, "-i", sequence]
    if draft.music:
        track = directory / "score.wav"
        sound(track, draft.duration)
        args += ["-i", track]
    if voice:
        args += ["-i", voice]
    if draft.music and voice:
        args += ["-filter_complex", "[1:a]volume=0.28[m];[2:a]apad[v];[m][v]amix=duration=longest[a]",
                 "-map", "0:v", "-map", "[a]", "-c:a", "aac"]
    elif voice:
        args += ["-map", "0:v", "-map", "1:a:0", "-af", "apad", "-c:a", "aac"]
    elif draft.music:
        args += ["-map", "0:v", "-map", "1:a:0", "-c:a", "aac"]
    run(*args, "-t", draft.duration, "-c:v", "copy", "-movflags", "+faststart", target)
