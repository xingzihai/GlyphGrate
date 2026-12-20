"""Reproducible season samples and optional local fonts for custom text."""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Each group of six hex digits describes one row of the 24 x 24 print sample.
# Keep the reference independent of the machine's font and rasterizer versions.
SEASONS = {
    "春": (
        "0000000000000018001ffff81ffff80030000ffff00ffff0"
        "00600000e0003ffffc0381c00381c007ffe01ffff83b00dc"
        "3300cc03ffc00300c00300c003ffc003ffc0000000000000"
    ),
    "夏": (
        "0000000000003ffffc1ffff800380007ffe006006007ffe0"
        "06006006006007ffe006006007ffe000e00001ffc007ffc0"
        "1fc1c038e700003e0001ff803fc3fc38003c000000000000"
    ),
    "秋": (
        "00000000000001c1803fc1803f0180030180030180031d8c"
        "3fd9983fd9980719980799b00fd1b00fc3c01b43c03303c0"
        "330660230660030e30031c3803381c03300c000000000000"
    ),
    "冬": (
        "00000000000000600000e00001ffe001ffc00381c00fc380"
        "1ce700183e00003c0001ff800fc3f03f00fc387008003e00"
        "00078000010003e00001fc00001f80000380000000000000"
    ),
}


def choose_font(ch):
    custom = os.getenv("GLYPHGRATE_FONT")
    if custom:
        return ImageFont.truetype(str(Path(custom).expanduser()), 178,
                                  index=int(os.getenv("GLYPHGRATE_FONT_INDEX", "0")))
    choices = [
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
        ("/System/Library/Fonts/PingFang.ttc", 0),
        ("C:/Windows/Fonts/msyh.ttc", 0),
    ]
    if ch.isascii():
        choices.extend([("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
                        ("/System/Library/Fonts/Supplemental/Arial.ttf", 0),
                        ("C:/Windows/Fonts/arial.ttf", 0)])
    for path, index in choices:
        if Path(path).is_file():
            return ImageFont.truetype(path, 178, index=index)
    raise ValueError("请指定字库 · Set GLYPHGRATE_FONT to a local TTF, OTF or TTC file.")


def render(ch, font):
    x, y, right, bottom = font.getbbox(ch)
    tile = Image.new("L", (192, 192))
    ImageDraw.Draw(tile).text((96-(x+right)//2, 96-(y+bottom)//2), ch,
                              font=font, fill=255, stroke_width=1)
    return np.asarray(tile.resize((24, 24), Image.Resampling.BOX)) >= 124


def letter(ch):
    if ch in SEASONS:
        packed = np.frombuffer(bytes.fromhex(SEASONS[ch]), np.uint8)
        return np.unpackbits(packed).reshape(24, 24).astype(bool)
    font = choose_font(ch)
    bitmap = render(ch, font)
    if not bitmap.any() or np.array_equal(bitmap, render("\uffff", font)):
        raise ValueError(f"字库不含 {ch}. Select a different GLYPHGRATE_FONT.")
    return bitmap


def glyphs(text, layout):
    if len(text) != 4 or len(set(text)) != 4 or any(
            not ((c.isascii() and c.isalnum()) or "\u4e00" <= c <= "\u9fff")
            for c in text):
        raise ValueError("请输入四个不同的常用汉字、英文字母或数字")
    rows = []
    for c in text:
        m = letter(c)
        if layout.cols != 24:
            m = np.asarray(Image.fromarray(m).resize((layout.cols, 24),
                                                     Image.Resampling.NEAREST))
        rows.append(m)
    if len(set(x.tobytes() for x in rows)) < 4:
        raise ValueError("两个字符在此分辨率下字形相同，请更换")
    return np.stack(rows)
