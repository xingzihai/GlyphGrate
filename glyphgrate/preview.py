"""Generate a standalone, offline viewer from a pair of print PDFs."""
from argparse import ArgumentParser
from base64 import b64encode
import json
from pathlib import Path

import numpy as np

from .core import LAYOUTS, PITCH
from .verify import read_pair


def viewer(folder):
    editions = []
    for s in LAYOUTS:
        if not (Path(folder) / f"A-v4-{s.name}.pdf").is_file():
            continue
        pair = read_pair(folder, s)
        masks = [b64encode(np.packbits(mask).tobytes()).decode("ascii") for mask in pair]
        editions.append(dict(name=s.title, width=s.shape[1], height=s.shape[0],
                             step=s.rise, drop=s.drop, unit=s.unit, pitch=PITCH,
                             contrast=(s.back-s.ink)/(8*s.unit), masks=masks))
    if not editions:
        raise ValueError("No PDF pair found in this directory.")
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/[]", json.dumps(editions, separators=(",", ":")))


def main():
    parser = ArgumentParser(description="GlyphGrate offline preview")
    parser.add_argument("folder", type=Path)
    parser.add_argument("-o", "--output", type=Path,
                        help="Destination HTML file (default: preview.html inside the folder)")
    args = parser.parse_args()
    dest = args.output or args.folder / "preview.html"
    if dest.suffix.lower() != ".html":
        parser.error("Choose a destination ending in .html")
    try:
        html = viewer(args.folder)
        dest.write_text(html, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(dest)


if __name__ == "__main__":
    main()
