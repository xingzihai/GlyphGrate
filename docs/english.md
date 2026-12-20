# GlyphGrate

Hold the paper still and move a single transparent sheet to reveal four different characters in one square. The example shows the four seasons in Chinese. [Back to the project](../README.md)

## Try it without installing Python

Download and unpack the [project ZIP](https://github.com/xingzihai/GlyphGrate/archive/refs/heads/main.zip). Open `examples/seasons/preview.html` in a browser. Switch off contrast enhancement to see the raw overlay.

To print, choose one pair from the [examples](../examples/seasons). Start with `dense` for stronger contrast or use `check` for a regular 1:1 checkerboard. Print A on white paper and B on printer-compatible transparent film, both single-sided at 100% on A4. Turn off scaling and mirroring. Check the 100 mm rulers on each axis.

| Position | Action starting from upright | Character |
|---|---|---|
| 01 | Place the film ink-side up. Match both rings to the 01 crosses. | 春 · spring |
| 02 | Turn the film 180° in the plane. Match the 02 crosses. | 夏 · summer |
| 03 | Flip left to right, printed face down. Match the 03 crosses. | 秋 · autumn |
| 04 | Return to 01. Slide upward until the two squares match the 04 crosses. | 冬 · winter |

Fine-tune until the centers of the four striped guides turn dark together. Keep the layers flat and look from above. During a perfectly vertical slide, the cell averages become uniform at the midpoint for the checkerboard or through the middle half of the travel for the dense pair. Rotation and sideways drift can leave residual patterns.

## Generate your own

Run from the project root with Python 3.10 or later.

```sh
python -m pip install .
python -m glyphgrate
python -m glyphgrate LOVE --edition dense
python -m glyphgrate.verify examples/seasons
python -m unittest -v
```

The default characters are embedded as bitmaps. For other characters, supply four distinct CJK ideographs, ASCII letters or digits. The generator looks for local fonts. Set `GLYPHGRATE_FONT` to a TTF, OTF or TTC path and optionally set `GLYPHGRATE_FONT_INDEX` for a collection. PDF labels use English when no Chinese label font is available.

The generator prints a fresh output directory each time. Substitute that directory for `examples/seasons` below to create a viewer for your own pair.

```sh
python -m glyphgrate.preview examples/seasons -o preview.html
```

Each viewer contains both masks. Anyone with both sheets or the viewer can see every character. Use this as a paper puzzle and optical experiment. Testing so far is digital. Real print quality depends on dot gain, scale, rotation and viewing angle.

The source is available under the [MIT License](../LICENSE). See the [font credits](THIRD_PARTY.md).
