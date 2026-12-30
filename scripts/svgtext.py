"""Turn text into SVG path data, so GitHub (which serves README SVGs as <img> through camo)
renders the brand fonts without loading any font file.

Shaping uses HarfBuzz (kerning, ligatures); outlines come from fontTools.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONTS = {
    "pixel": "PixelDisplay-Regular.subset.ttf",    # Press Start 2P subset, renamed (OFL Reserved Font Name)
    "medium": "Manrope-Medium.subset.ttf",
    "bold": "Manrope-Bold.subset.ttf",
    "xbold": "Manrope-ExtraBold.subset.ttf",
}


@dataclass
class _Font:
    tt: TTFont
    hb_font: hb.Font
    upem: int


@lru_cache(maxsize=None)
def _load(name: str) -> _Font:
    path = FONT_DIR / FONTS[name]
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    font = hb.Font(face)
    tt = TTFont(str(path))
    return _Font(tt, font, face.upem)


def _fmt(v: float) -> str:
    s = f"{v:.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    return "0" if s == "-0" else s


class _RoundingPen(SVGPathPen):
    """SVGPathPen that writes one decimal place to keep files small."""

    def __init__(self, glyphSet):
        super().__init__(glyphSet, ntos=_fmt)


def measure(text: str, font: str, size: float, tracking: float = 0.0) -> float:
    """Advance width of `text` in px. `tracking` is in em (e.g. -0.02)."""
    f = _load(font)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f.hb_font, buf, {"kern": True, "liga": True})
    scale = size / f.upem
    total = sum(p.x_advance for p in buf.glyph_positions) * scale
    return total + tracking * size * max(len(buf.glyph_infos) - 1, 0)


def path(text: str, font: str, size: float, x: float, y: float,
         anchor: str = "start", tracking: float = 0.0) -> str:
    """SVG path `d` for `text` with its baseline at y. anchor: start | middle | end."""
    f = _load(font)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(f.hb_font, buf, {"kern": True, "liga": True})
    scale = size / f.upem
    width = measure(text, font, size, tracking)
    if anchor == "middle":
        x -= width / 2
    elif anchor == "end":
        x -= width
    glyph_set = f.tt.getGlyphSet()
    order = f.tt.getGlyphOrder()
    pen = _RoundingPen(glyph_set)
    cursor = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gname = order[info.codepoint]
        gx = x + (cursor + pos.x_offset) * scale
        gy = y - pos.y_offset * scale
        # font units are y-up; SVG is y-down
        tpen = TransformPen(pen, (scale, 0, 0, -scale, gx, gy))
        glyph_set[gname].draw(tpen)
        cursor += pos.x_advance + tracking * f.upem
    return pen.getCommands()
