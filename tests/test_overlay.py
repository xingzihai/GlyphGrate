"""同窗四字的 V4 验收。安装 Poppler 后可附加核对 300 / 600 dpi 栅格。"""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import io
import shutil
import subprocess
import unittest
import numpy as np
from PIL import Image

from glyphgrate import core as m
from glyphgrate import verify as v
from glyphgrate.lettering import glyphs
from glyphgrate.printing import generate

REFERENCE = Path(__file__).resolve().parents[1] / "examples" / "seasons"


class TestV4(unittest.TestCase):
    def check_pair(self, t, s):
        a, b = m.build(t, s)
        m.verify(a, b, t, s)
        expected = np.where(t, s.ink, s.back)
        np.testing.assert_array_equal(v.measure(a, b, s)*8*s.unit, expected)
        for step in range(1, s.rise):
            ink = v.measure(a, b, s, travel=step)[3]
            np.testing.assert_allclose(ink, s.neutral/(s.unit*8))

    def test_inputs_and_edges(self):
        for s in m.LAYOUTS:
            for state in product([False, True], repeat=4):
                t = np.broadcast_to(np.array(state)[:, None, None], (4, 24, s.cols))
                self.check_pair(t, s)
            y, x = np.indices((24, s.cols))
            t = np.stack((x == 0, y == 23, x == s.cols-1, y == 0))
            for i in range(4):
                self.check_pair(np.roll(t, i, axis=0), s)
            self.check_pair(m.coins(t.shape), s)

    def test_independent_choices(self):
        # 改字后相应翻转独立随机位，B 应逐点相同。固定随机位改字，A 应不变。
        for s in m.LAYOUTS:
            t = m.coins((4, 24, s.cols))
            empty = np.zeros_like(t)
            z = np.pad(t, ((0, 0), (1, 1), (1, 1)))
            masks = [z[p] for p in range(4) for _ in range(1 if s==m.CHECK else 2)]
            bits = [m.coins(z[0].shape) for _ in masks]
            with patch.object(m, "coins", side_effect=bits):
                a, b = m.build(t, s)
            with patch.object(m, "coins", side_effect=bits):
                a2, _ = m.build(empty, s)
            with patch.object(m, "coins", side_effect=[i ^ j for i, j in zip(bits, masks)]):
                _, b2 = m.build(empty, s)
            np.testing.assert_array_equal(a, a2)
            np.testing.assert_array_equal(b, b2)

    def test_same_read_window(self):
        for s in m.LAYOUTS:
            a, b = v.read_pair(REFERENCE, s)
            for pose in range(4):
                view = m.window(a, b, s, pose)
                self.assertEqual(view.shape, (192, 192))
                if s == m.CHECK:
                    target = glyphs(m.DEFAULT, s)[pose]
                    bg = ~np.repeat(np.repeat(target, 8, 0), 6, 1)
                    grid = np.indices(view.shape).sum(0)%2 == 0
                    np.testing.assert_array_equal(view[bg], grid[bg])
            # 对连续平移，每格黑量在各象限为双线性函数。
            # 九个端点的所有背景与笔画差均为正，则整个矩形中均为正。
            report = v.summary(REFERENCE, s, m.DEFAULT, verbose=False)
            self.assertGreater(report[.2][1], 0)

    def test_custom_and_compensation(self):
        with TemporaryDirectory() as tmp:
            folder = generate("冬秋夏春", Path(tmp), film_size=(100.2, 99.9))
            for s in m.LAYOUTS:
                a, b = v.read_pair(folder, s)
                m.verify(a, b, glyphs("冬秋夏春", s), s)
        for t in ("夏春秋冬", "冬春夏秋"):
            self.assertEqual(glyphs(t, m.CHECK).shape, (4, 24, 32))
        with self.assertRaises(ValueError):
            glyphs("春夏春冬", m.DENSE)

    @unittest.skipUnless(shutil.which("pdftoppm"), "需要 Poppler")
    def test_reference_raster(self):
        for s, side, dpi in product(m.LAYOUTS, "AB", [300, 600]):
            with self.subTest(edition=s.name, side=side, dpi=dpi):
                path = REFERENCE / f"{side}-v4-{s.name}.pdf"
                expected = v.read_pdf(path, s)
                px = dpi//30
                w, h = s.shape[1]*px, s.shape[0]*px
                x = round(105*dpi/25.4-w/2)
                y = round(148.51*dpi/25.4-h/2)
                args = ["pdftoppm", "-r", str(dpi), "-x", str(x), "-y", str(y),
                        "-W", str(w), "-H", str(h), "-gray", "-singlefile", str(path)]
                content = subprocess.check_output(args, stderr=subprocess.PIPE)
                im = np.asarray(Image.open(io.BytesIO(content))) < 128
                np.testing.assert_array_equal(im, expected.repeat(px, axis=0).repeat(px, axis=1))


if __name__ == "__main__":
    unittest.main()
