"""Exercise the path from paired PDFs to the offline demo."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from pypdf import PdfReader

from glyphgrate.core import DENSE
from glyphgrate.preview import viewer
from glyphgrate.printing import generate
from glyphgrate.verify import summary


class ViewerTest(TestCase):
    def test_published_demo(self):
        sample = Path(__file__).resolve().parents[1] / "examples" / "seasons"
        self.assertEqual(viewer(sample), (sample / "preview.html").read_text(encoding="utf-8"))

    def test_portable_demo(self):
        fonts = {"GLYPHGRATE_LABEL_FONT": "", "GLYPHGRATE_FONT": "missing.ttf"}
        with TemporaryDirectory() as tmp, patch.dict(os.environ, fonts):
            batch = generate("夏冬春秋", output=tmp, layouts=(DENSE,))
            paper = PdfReader(str(batch / "A-v4-dense.pdf"))
            self.assertIn("GlyphGrate", paper.pages[0].extract_text())
            summary(batch, DENSE, "夏冬春秋", verbose=False)
            doc = viewer(batch)
            self.assertEqual(doc.count('"masks":'), 1)
            self.assertNotIn("/*DATA*/[]", doc)
            self.assertNotIn("夏冬春秋", doc)
