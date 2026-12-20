"""独立读取 V4 PDF 黑墨模板。平移按面积积分，旋转仅作采样估算。"""
from argparse import ArgumentParser
from base64 import a85decode
from itertools import product
from pathlib import Path
import re

import numpy as np
from pypdf import PdfReader

from . import core as m
from .lettering import glyphs


def read_pdf(path, s):
    pdf = PdfReader(str(path))
    if len(pdf.pages) != 1:
        raise ValueError("每个图层应仅有一页")
    page = pdf.pages[0]
    np.testing.assert_allclose(np.array([float(page.mediabox.width), float(page.mediabox.height)]) *
                               25.4 / 72, [210, 297], atol=.001)
    items = re.findall(rb"BI\s+/W (\d+) /H (\d+) /BPC 1 /IM true /D \[1 0\] /I false "
                       rb"/F /ASCII85Decode ID\s+(.*?)~>\s+EI", page.get_contents().get_data(), re.S)
    if len(items) != 1:
        raise ValueError("没有找到唯一的单色模板")
    width, height, data = items[0]
    w, h = int(width), int(height)
    if (h, w) != s.shape:
        raise ValueError("点阵尺寸与版本不符")
    packed = np.frombuffer(a85decode(data), np.uint8).reshape(h, (w+7)//8)
    return np.unpackbits(packed, axis=1)[:, :w].astype(bool)


def read_pair(folder, s):
    return tuple(read_pdf(Path(folder)/f"{layer}-v4-{s.name}.pdf", s) for layer in "AB")


def measure(a, b, s, dx=0., dy=0., travel=None):
    """四个姿态的固定单元平均覆盖率。dx、dy 单位为毫米，travel 单位为小格。"""
    frames = (b, np.rot90(b, 2), np.fliplr(b), b)
    up = (0, 0, -s.drop, s.rise if travel is None else travel)
    result = []
    for view, jump in zip(frames, up):
        # 对同一组平行、等距、无扩墨的方格，四邻域权重等于实际交叠面积。
        x = s.unit - dx/m.PITCH
        y = 8 + jump - dy/m.PITCH
        coverage = np.zeros((m.SIDE, m.SIDE))
        for i, j in product((int(x), int(x)+1), (int(y), int(y)+1)):
            weight = (1-abs(x-i))*(1-abs(y-j))
            if weight > 0:
                top = view[j:j+m.SIDE, i:i+m.SIDE]
                coverage += (a[s.roi] | top) * weight
        result.append(coverage.reshape(24, 8, s.cols, s.unit).mean((1, 3)))
    return np.stack(result)


def tilt(a, b, s, degrees, n=12):
    """对读窗中心旋转后的 B 逐格 n × n 采样。"""
    theta = np.deg2rad(degrees)
    sn, cs = np.sin(theta), np.cos(theta)
    y, x = np.indices((m.SIDE,)*2) - m.SIDE/2
    frames = np.stack((b, np.rot90(b, 2), np.fliplr(b), b))
    up = np.array([0, 0, -s.drop, s.rise])[:, None, None]
    sel = np.arange(4)[:, None, None]
    acc = np.zeros((4, m.SIDE, m.SIDE))
    for i, j in product((np.arange(n)+.5)/n, repeat=2):
        u = np.floor((x+i)*cs+(y+j)*sn+b.shape[1]/2).astype(int)
        v = np.floor((y+j)*cs-(x+i)*sn+b.shape[0]/2).astype(int)
        acc += a[s.roi] | frames[sel, v+up, u]
    return acc.reshape(4, 24, 8, s.cols, s.unit).mean((2, 4))/(n*n)


def metrics(z, t):
    """每个姿态分别给出平均差和最窄差，单位为百分点。"""
    table = []
    for cells, target in zip(z, t):
        bg, fg = cells[~target], cells[target]
        table.append([bg.mean()-fg.mean(), bg.min()-fg.max()])
    return np.array(table)*100


def summary(folder, s, text, verbose=True):
    a, b = read_pair(folder, s)
    target = glyphs(text, s)
    m.verify(a, b, target, s)
    total = 8*s.unit
    exact = np.where(target, s.ink, s.back)/total
    np.testing.assert_allclose(measure(a, b, s), exact)
    # 平移在整数小格处折线转折。端点和中间点另加 101 个等间距位置验证。
    mid = s.neutral/total
    worst = 0
    for x in np.linspace(0, s.rise, 101):
        value = measure(a, b, s, travel=x)[3]
        pred = mid + max(1-x, 0)*(exact[0]-mid) + max(1-s.rise+x, 0)*(exact[3]-mid)
        worst = max(worst, float(abs(value-pred).max()))
    if worst > 1e-12:
        raise ValueError("平移过渡与消隐设计不符")
    if verbose:
        print(f"{s.title}   {s.cols} × 24 单元   101 个平移位置最大绝对误差 {worst:.3g}")
        print(f"理想平均差  {metrics(exact, target)[:,0].mean():.3f} pp")
    report = {}
    for x in (.1, .2, .3):
        results = np.stack([metrics(measure(a, b, s, dx, dy), target)
                            for dx, dy in product((-x, 0, x), repeat=2)])
        corners = results[[0, 2, 6, 8]]
        report[x] = [float(corners[:, :, 0].mean()), float(results[:, :, 1].min())]
        if verbose:
            print(f"双轴 ±{x} mm    四角四姿态平均差 {report[x][0]:.3f} pp"
                  f"    整个范围最窄差 {report[x][1]:.3f} pp")
    if verbose:
        for angle in (.05, .10, .20):
            z = np.vstack([metrics(tilt(a, b, s, r), target) for r in (angle, -angle)])
            print(f"双向 {angle:.2f}°    平均差 {z[:,0].mean():.3f} pp"
                  f"    最窄差 {z[:,1].min():.3f} pp")
    return report


def main():
    cli = ArgumentParser(prog="glyphgrate-verify", description="回读打印稿，复核叠片效果与对位误差")
    cli.add_argument("folder", type=Path)
    cli.add_argument("text", default=m.DEFAULT, nargs="?")
    args = cli.parse_args()
    variants = [s for s in m.LAYOUTS if (args.folder/f"A-v4-{s.name}.pdf").is_file()]
    if not variants:
        cli.error("请指定有 V4 打印文件的目录")
    for layout in variants:
        summary(args.folder, layout, args.text)


if __name__ == "__main__":
    main()
