"""A4 print layout. All distances are in millimetres from the top left."""
from base64 import a85encode
import os
from pathlib import Path
from secrets import token_hex

import numpy as np
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .core import CHECK, DEFAULT, LAYOUTS, PITCH, WIDTH, build, verify
from .lettering import glyphs


def bit_image(array):
    return Image.frombytes("1", (array.shape[1], array.shape[0]),
                           np.packbits(array, axis=1).tobytes())


# B 的两只圆环用于 01 / 02 / 03，两只方框只用于 04。
CIRCLES = ((26, 53), (146, 244))
SQUARES = ((46, 53), (167, 244))


def map_point(x, y, p, s):
    return ((x, y), (210-x, 297-y), (210-x, y+PITCH*s.drop),
            (x, y-PITCH*s.rise))[p]


class PrintSheet:
    def __init__(self, path, layer, pair_id, s, scale, chinese):
        self.s = s
        self.layer = layer
        self.factor = scale
        self.zh = chinese
        self.pdf = Canvas(str(path), pagesize=A4, pageCompression=1)
        self.pdf.setTitle(f"GlyphGrate / {s.name} / {pair_id} / {'AB'[layer]}")
        self.pdf.setAuthor("GlyphGrate")
        self.header(pair_id)

    def tr(self, zh, en):
        return zh if self.zh else en

    def rect(self, x, y, w, h, outline=0):
        self.pdf.setLineWidth((outline or 0.2) * mm)
        self.pdf.rect(x * mm, (297 - y - h) * mm, w * mm, h * mm,
                      stroke=bool(outline), fill=not outline)

    def line(self, x1, y1, x2, y2, width=0.2):
        self.pdf.setLineWidth(width * mm)
        self.pdf.line(x1 * mm, (297 - y1) * mm, x2 * mm, (297 - y2) * mm)

    def label(self, x, y, s, pt=10, bold=False, align="left"):
        c = self.pdf
        c.saveState()
        # 中文与拉丁字符用各自的字体，避免漏字。
        fonts = ["Han" if ord(ch) > 255 else
                 ("Helvetica-Bold" if bold else "Helvetica") for ch in s]
        span = sum(pdfmetrics.stringWidth(ch, name, pt) for ch, name in zip(s, fonts))
        pos = x * mm - span * {"left": 0, "center": 0.5, "right": 1}[align]
        c.setLineWidth(0.038 * pt)
        obj = c.beginText(pos, (297 - y) * mm)
        last = None
        for ch, name in zip(s, fonts):
            if name != last:
                obj.setFont(name, pt)
                obj.setTextRenderMode(2 if bold and name == "Han" else 0)
                last = name
            obj.textOut(ch)
        c.drawText(obj)
        c.restoreState()

    def stencil(self, mask, x, y, width, height):
        # 单色 PDF 模板掩模，1 着黑墨，0 留空。禁用插值，不在片上画白色底。
        c = self.pdf
        c.saveState()
        c.translate(x * mm, (297 - y - height) * mm)
        c.scale(width * mm, height * mm)
        data = a85encode(mask.tobytes(), wrapcol=96).decode("ascii")
        c.addLiteral(f"BI /W {mask.width} /H {mask.height} /BPC 1 /IM true "
                     f"/D [1 0] /I false /F /ASCII85Decode ID\n{data}~>\nEI")
        c.restoreState()

    def header(self, pair_id):
        c = self.pdf
        # 整页含定位标记下移 0.01 mm，防止常用 300 / 600 dpi 渲染时
        # 原点向下取整使正放和旋转的点阵相差两个打印点。
        c.translate(0, -.01*mm)
        c.translate(105*mm, 148.5*mm)
        c.scale(*self.factor)
        c.translate(-105*mm, -148.5*mm)
        s = self.s
        title = self.tr(s.title, s.name.upper())
        if self.layer:
            film = self.tr("透明片", "FILM")
            self.label(105, 12.7, f"B    /    {film}    +    V4    /    {title}    /    {pair_id}",
                       10.5, True, "center")
            return
        self.rect(17, 17.5, 13.5, 13.5)
        c.setFillGray(1)
        self.label(23.75, 27.8, "A", 23, True, "center")
        c.setFillGray(0)
        self.label(35, 24.2, self.tr("同窗四字", "GlyphGrate"), 20, True)
        self.label(35.2, 30.3, self.tr("白纸固定    /    仅移动透明片", "PAPER    /    Move the film only"), 10)
        self.label(193, 23.8, f"V4    /    {title}    /    {pair_id}", 13, True, "right")
        self.label(193, 30.3, self.tr("A4    /    单面    /    100%    /    关闭镜像", "A4    /    One side    /    100%    /    No mirroring"), 9.5, False, "right")
        self.line(17, 34.3, 193, 34.3, .32)

    def rulers(self):
        d = 1 if self.layer else -1
        self.line(55, 41, 155, 41, .15)
        self.line(9.3, 98.5, 9.3, 198.5, .15)
        for j in range(101):
            length = 2.1 if j % 10 == 0 else 1.35 if j % 5 == 0 else .65
            self.line(55+j, 41, 55+j, 41+d*length, .15)
            self.line(9.3, 98.5+j, 9.3+d*length, 98.5+j, .15)
        if self.layer:
            self.label(161, 43, "100 mm", 8.5)
            self.label(9.4, 96, "100", 7, False, "center")
        else:
            self.label(49, 41.8, "100 mm", 8.5, False, "right")
            self.label(9.4, 203, "100", 7, False, "center")

    def targets(self):
        if self.layer:
            for i, (x, y) in enumerate(CIRCLES):
                for r in (1.55, 2.5) if i == 0 else (1.55,):
                    self.pdf.setLineWidth(.2 * mm)
                    self.pdf.circle(x*mm, (297-y)*mm, r*mm)
            for x, y in SQUARES:
                self.rect(x-1.9, y-1.9, 3.8, 3.8, .23)
            return
        for p in range(4):
            for pos in (SQUARES if p == 3 else CIRCLES):
                x, y = map_point(*pos, p, self.s)
                self.line(x-2.2, y, x+2.2, y, .18)
                self.line(x, y-2.2, x, y+2.2, .18)
                sign = -1 if x < 32 or 130 < x < 153 or 160 < x < 180 else 1
                self.label(x + 6.1*sign, y+1.05, f"0{p+1}", 9.4, True, "center")

    def bars(self):
        # 正反均中心对称。位移 1 个整格正好是校准条的一个周期。
        pitch = PITCH/2
        for i in range(-20, 21):
            if i % 2 == self.layer:
                for y in (52.5, 244.5):
                    height = 4 if self.layer else 9.8
                    cy = y if self.layer else y-1.32
                    self.rect(105+(i-.5)*pitch, cy-height/2, pitch, height)
        k = 17 if self.layer else 27
        for j in range(-k, k+1):
            if j % 2 == self.layer:
                for x in (13.6, 196.4):
                    self.rect(x-1.65, 148.5+(j-.5)*pitch, 3.3, pitch)
        if self.layer:
            return
        for off in (-WIDTH/2, WIDTH/2):
            for y in (58.1, 238.9):
                self.line(105+off, y-1.2, 105+off, y+1.2, .34)
            for x in (14.4, 195.6):
                self.line(x-1.2, 148.5+off, x+1.2, 148.5+off, .34)

    def footer(self):
        self.label(17, 252.7, self.tr("圆环套住同号十字。切换到 04 时改用两个方框，微调到四边条纹中间同时变黑。", "Align both rings with the same number. Use squares for 04. Darken the four striped guides."), 10, True)
        self.line(17, 260, 193, 260, .32)
        for x, name, desc in ((17, self.tr("01    正放", "01    Align"), self.tr("印面向上", "Ink up")),
                             (57, self.tr("02    转半圈", "02    Rotate 180°"), self.tr("印面向上", "Ink up")),
                             (101, self.tr("03    左右翻面", "03    Flip left to right"), self.tr("印面贴纸，对准 03", "Ink down, align 03")),
                             (150, self.tr("04    从正放上移", "04    Slide up from 01"), self.tr("上移 ", "Up ") + f"{self.s.rise*PITCH:.3f} mm")):
            self.label(x, 268, name, 11, True)
            self.label(x, 274, desc, 9.5)
        self.label(17, 280.6, self.tr("两层横尺、竖尺均为 100 mm。四边短线限定同一读窗，观察时让两层贴平。", "Both rulers should measure 100 mm. Keep the film flat and read inside the edge marks."), 9.1)

    def write(self, a):
        h, w = np.array(a.shape)*PITCH
        self.stencil(bit_image(a), 105-w/2, 148.5-h/2, w, h)
        self.targets()
        self.rulers()
        self.bars()
        if not self.layer:
            self.footer()
        self.pdf.showPage()
        self.pdf.save()


def generate(text=DEFAULT, output="output", layouts=LAYOUTS, paper=(100., 100.), film_size=(100., 100.)):
    if any(not 95 <= p <= 105 for p in (*paper, *film_size)):
        raise ValueError("请用毫米输入未补偿样张横、竖两把 100 mm 标尺的实际长度")
    label = Path(os.getenv("GLYPHGRATE_LABEL_FONT",
                           "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf")).expanduser()
    if label.is_file():
        pdfmetrics.registerFont(TTFont("Han", str(label)))
    elif os.getenv("GLYPHGRATE_LABEL_FONT"):
        raise ValueError(f"Missing label font: {label}")
    masks = {}
    for s in layouts:
        t = glyphs(text, s)
        a, b = build(t, s)
        verify(a, b, t, s)
        masks[s] = (a, b)
    batch = token_hex(3).upper()
    folder = Path(output) / f"v4-{batch}"
    folder.mkdir(parents=True, exist_ok=False)
    for s, pair in masks.items():
        for i, mask in enumerate(pair):
            scale = tuple(100 / v for v in (paper, film_size)[i])
            name = folder / f"{'AB'[i]}-v4-{s.name}.pdf"
            PrintSheet(name, i, batch+("-C" if s == CHECK else "-D"), s, scale, label.is_file()).write(mask)
    return folder
