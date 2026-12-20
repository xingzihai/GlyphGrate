"""Render the README graphic directly from the dense sample's PDF masks."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from glyphgrate.core import DENSE, counts, window
from glyphgrate.verify import read_pair

ROOT = Path(__file__).resolve().parents[1]
S = DENSE
BG, INK, GREEN = "#f6f5ee", "#132c29", "#00664d"


def draw_cover():
    a, b = read_pair(ROOT / "examples" / "seasons", S)
    art = Image.new("RGB", (1728, 460), BG)
    pen = ImageDraw.Draw(art)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    label = ImageFont.truetype("DejaVuSansMono.ttf", 27)
    pen.text((44, 31), "TWO SHEETS", font=title, fill=INK)
    pen.text((628, 31), "FOUR VIEWS", font=title, fill=GREEN)
    pen.text((1682, 39), "CONTRAST ENHANCED", font=label, fill=GREEN, anchor="ra")
    pen.line((588, 41, 588, 410), fill="#aabbb5", width=2)
    for x, letter, sheet in ((44, "A  PAPER", a), (314, "B  FILM", b)):
        crop = sheet[S.roi][66:126, 66:126]
        pixels = np.where(crop, 22, 255).astype(np.uint8)
        tile = Image.fromarray(pixels).resize((240, 240), Image.Resampling.NEAREST)
        art.paste(tile, (x, 104))
        pen.text((x, 370), letter, font=label, fill=INK)
    for i, tag in enumerate(("01  ALIGN", "02  ROTATE", "03  FLIP", "04  SLIDE")):
        x = 628 + 271*i
        areas = counts(window(a, b, S, i), S)
        tiles = Image.fromarray(np.where(areas == S.ink, 255, 0).astype(np.uint8))
        square = Image.new("RGB", tiles.size, INK)
        square.paste("#a3efc4", (0, 0, *tiles.size), tiles)
        art.paste(square.resize((240, 240), Image.Resampling.NEAREST), (x, 104))
        pen.text((x, 370), tag, fill=GREEN, font=label)
    art.save(ROOT / "docs" / "overview.png", optimize=True)


if __name__ == "__main__":
    draw_cover()
