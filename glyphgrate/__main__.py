"""Generate an A4 pair for four glyphs."""
from argparse import ArgumentParser

from .core import DEFAULT, LAYOUTS
from .printing import generate


def main():
    parser = ArgumentParser(prog="glyphgrate", description="GlyphGrate · 同窗四字 / A4 optical overlay")
    parser.add_argument("text", nargs="?", default=DEFAULT, help="按 01 至 04 顺序输入四个字，默认春夏秋冬")
    parser.add_argument("--edition", choices=["check", "dense", "both"], default="both")
    parser.add_argument("--paper-mm", type=float, nargs=2, default=[100, 100], metavar=("X", "Y"))
    parser.add_argument("--film-mm", type=float, nargs=2, default=[100, 100], metavar=("X", "Y"))
    parser.add_argument("-o", "--output", default="output", help="Output directory")
    args = parser.parse_args()
    editions = tuple(s for s in LAYOUTS if args.edition in ("both", s.name))
    try:
        print(generate(args.text, args.output, editions, args.paper_mm, args.film_mm))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
