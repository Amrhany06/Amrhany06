"""Drawing helpers shared by build_assets.py and languages_card.py (text as paths, stepped frames, pixel art).
Colours live in theme.py."""
from __future__ import annotations

import svgtext

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def t(text, font, size, x, y, fill, anchor="start", tracking=0.0):
    return f'<path d="{svgtext.path(text, font, size, x, y, anchor, tracking)}" fill="{fill}"/>'


def w(text, font, size, tracking=0.0):
    return svgtext.measure(text, font, size, tracking)


def wrap(text, font, size, max_w):
    lines, cur = [], ""
    for word in text.split():
        cand = (cur + " " + word).strip()
        if cur and w(cand, font, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def notch(x, y, wd, h, s):
    """Rectangle with stepped (two-pixel) corners."""
    pts = [(x + 2 * s, y), (x + wd - 2 * s, y), (x + wd - 2 * s, y + s), (x + wd - s, y + s), (x + wd - s, y + 2 * s),
           (x + wd, y + 2 * s), (x + wd, y + h - 2 * s), (x + wd - s, y + h - 2 * s), (x + wd - s, y + h - s),
           (x + wd - 2 * s, y + h - s), (x + wd - 2 * s, y + h), (x + 2 * s, y + h), (x + 2 * s, y + h - s),
           (x + s, y + h - s), (x + s, y + h - 2 * s), (x, y + h - 2 * s), (x, y + 2 * s), (x + s, y + 2 * s),
           (x + s, y + s), (x + 2 * s, y + s)]
    return "M" + "L".join(f"{a:g},{b:g}" for a, b in pts) + "Z"


def frame(x, y, wd, h, s, th, color):
    """Stepped frame of thickness th."""
    return (f'<path d="{notch(x, y, wd, h, s)}{notch(x + th, y + th, wd - 2 * th, h - 2 * th, s)}" '
            f'fill="{color}" fill-rule="evenodd"/>')


def box(x, y, wd, h, th, color):
    """Square-cornered frame of thickness th."""
    return (f'<path d="M{x},{y}h{wd}v{h}h{-wd}zM{x + th},{y + th}v{h - 2 * th}h{wd - 2 * th}v{-(h - 2 * th)}z" '
            f'fill="{color}" fill-rule="evenodd"/>')


def pixel_arrow(x, y, u, color):
    """Static link cue: a stepped right-pointing triangle."""
    rows = [1, 2, 3, 2, 1]
    d = "".join(f"M{x},{y + i * u}h{n * u}v{u}h{-n * u}z" for i, n in enumerate(rows))
    return f'<path d="{d}" fill="{color}"/>'


def svg(width, height, body, title, css=""):
    title = esc(title)
    style = (css + REDUCED) if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{title}"><title>{title}</title>'
            + (f"<style>{style}</style>" if style else "") + body + "</svg>\n")


class Art:
    """16 x 16 pixel-art grid."""

    def __init__(self, ox, oy, u=8):
        self.ox, self.oy, self.u, self.parts = ox, oy, u, []

    def r(self, cx, cy, cw, ch, color, cls="", style=""):
        a = f' class="{cls}"' if cls else ""
        s = f' style="{style}"' if style else ""
        u = self.u
        self.parts.append(f'<rect{a}{s} x="{self.ox + cx * u}" y="{self.oy + cy * u}" width="{cw * u}" height="{ch * u}" fill="{color}"/>')

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.r(x0, y0, 1, 1, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def svg(self):
        return "".join(self.parts)


def _lum(h):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def ybounds(d):
    """Vertical extent of an absolute SVG path (as produced by svgtext.path)."""
    import re
    ys = []
    for cmd, args in re.findall(r"([MLQCTVHZ])([^MLQCTVHZ]*)", d):
        nums = [float(n) for n in re.findall(r"-?[\d.]+(?:e-?\d+)?", args)]
        if cmd == "V":
            ys += nums
        elif cmd in "MLQCT":
            ys += nums[1::2]
    return min(ys), max(ys)
