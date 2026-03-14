from __future__ import annotations

import io
import tempfile
import os
from importlib.resources import files

from PIL import Image, ImageDraw, ImageFont

CANVAS_W = 4500
CANVAS_H = 5400
TARGET_FILL = 0.80  # fill 80% of canvas width

_FONT_PATH: str | None = None


def _get_font_path() -> str:
    global _FONT_PATH
    if _FONT_PATH and os.path.exists(_FONT_PATH):
        return _FONT_PATH
    font_data = files("tshirt.fonts").joinpath("DejaVuSans-Bold.ttf").read_bytes()
    tmp = tempfile.NamedTemporaryFile(suffix=".ttf", delete=False)
    tmp.write(font_data)
    tmp.close()
    _FONT_PATH = tmp.name
    return _FONT_PATH


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_get_font_path(), size)


def _measure(draw: ImageDraw.ImageDraw, text: str, font) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def render_text(text: str, subscript: str | None = None) -> bytes:
    """Render *text* centred on a white canvas; return PNG bytes."""
    img = Image.new("RGB", (CANVAS_W, CANVAS_H), "white")
    draw = ImageDraw.Draw(img)

    # Binary-search for the largest font size that fits within 80% of width
    # and 80% of height.
    lo, hi = 20, 1200
    best_size = lo
    target_w = int(CANVAS_W * TARGET_FILL)
    target_h = int(CANVAS_H * TARGET_FILL)

    # Handle multi-line text
    lines = text.splitlines() or [""]

    while lo <= hi:
        mid = (lo + hi) // 2
        font = _load_font(mid)
        widths = [_measure(draw, line, font)[0] for line in lines]
        line_h = _measure(draw, lines[0], font)[1]
        total_h = line_h * len(lines) + mid // 4 * (len(lines) - 1)  # spacing
        if max(widths) <= target_w and total_h <= target_h:
            best_size = mid
            lo = mid + 1
        else:
            hi = mid - 1

    font = _load_font(best_size)
    line_h = _measure(draw, lines[0], font)[1]
    spacing = best_size // 4
    block_h = line_h * len(lines) + spacing * (len(lines) - 1)

    # Reserve space for subscript if provided
    sub_font_size = max(20, best_size * 2 // 5)
    sub_font = _load_font(sub_font_size) if subscript else None
    sub_gap = best_size if subscript else 0
    sub_h = _measure(draw, subscript, sub_font)[1] if subscript else 0
    total_content_h = block_h + sub_gap + sub_h if subscript else block_h

    y = (CANVAS_H - total_content_h) // 2
    for line in lines:
        w, _ = _measure(draw, line, font)
        x = (CANVAS_W - w) // 2
        draw.text((x, y), line, fill="black", font=font)
        y += line_h + spacing

    if subscript and sub_font:
        y += sub_gap - spacing  # undo last spacing, add full gap
        w, _ = _measure(draw, subscript, sub_font)
        x = (CANVAS_W - w) // 2
        draw.text((x, y), subscript, fill="black", font=sub_font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
