import io

from .quality import Image, PNG_END
from PIL import ImageOps, UnidentifiedImageError

FORMATS = {"JPEG": (".jpg", "image/jpeg"), "PNG": (".png", "image/png"), "WEBP": (".webp", "image/webp")}
CORRUPT = "图片已损坏或文件不完整，请重新导出或选择另一张图片。"


class InvalidUpload(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def prepare_image(content):
    # Pillow determines the real format and decodes pixels before the file enters the queue.
    stream = io.BytesIO(content)
    try:
        source = Image.open(stream, formats=tuple(FORMATS))
    except Image.DecompressionBombError as error:
        raise InvalidUpload(422, "图片尺寸过大，单边最大支持 4096 像素。") from error
    except (OSError, ValueError, SyntaxError) as error:
        known_header = (
            content.startswith((b"\xff\xd8", b"\x89PNG\r\n\x1a\n"))
            or (content[:4] == b"RIFF" and content[8:12] == b"WEBP")
        )
        if known_header or not isinstance(error, UnidentifiedImageError):
            raise InvalidUpload(422, CORRUPT) from error
        raise InvalidUpload(415, "无法识别图片内容，请选择有效的 JPG、JPEG、PNG 或 WebP 图片。") from error

    try:
        with source:
            detected = source.format
            if min(source.size) < 64 or max(source.size) > 4096:
                raise InvalidUpload(422, "图片的宽和高须在 64 至 4096 像素之间。")
            source.verify()
            # Pillow stops at the IEND header; confirm that its checksum is present.
            if detected == "PNG" and stream.read(4) != PNG_END[-4:]:
                raise InvalidUpload(422, CORRUPT)
        with Image.open(io.BytesIO(content), formats=(detected,)) as image:
            image.load()
            needs_png = (
                detected == "WEBP" or image.getexif().get(274, 1) != 1
                or (detected == "JPEG" and image.mode not in ("L", "RGB"))
                or getattr(image, "is_animated", False)
            )
            if not needs_png:
                return content, detected, detected
            oriented = ImageOps.exif_transpose(image)
            transparent = "A" in oriented.getbands() or "transparency" in oriented.info
            normalized = oriented.convert("RGBA" if transparent else "RGB")
            output = io.BytesIO()
            normalized.save(output, format="PNG")
            return output.getvalue(), detected, "PNG"
    except InvalidUpload:
        raise
    except (OSError, ValueError, SyntaxError) as error:
        raise InvalidUpload(422, CORRUPT) from error
