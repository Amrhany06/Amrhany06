"""Build the profile SVGs: header, section headings, project cards, stack badges and contact buttons.

Run after changing copy:  python scripts/build_assets.py        (writes assets/)
Colours come from scripts/theme.py, logo paths from scripts/icons.py. Every SVG is self-contained: text is
converted to paths, animation is CSS only, there are no scripts or external files. Motion never passes over
text and stops under prefers-reduced-motion. The languages card is built by scripts/languages_card.py.

Sizes: project cards are 408 px wide, so two sit side by side in a wide README column and they stack one per row
(scaled to the column) on narrow screens. Badges are shown at their natural size.

It also rewrites the project block in README.md (between the "projects" comments). See projects_block().
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

import svgtext
import theme
from icons import ICONS
from pixelkit import Art, contrast, frame, notch, pixel_arrow, svg, t, w, wrap, ybounds

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
PAL, SCN = theme.PALETTE, theme.SCENE

NAME = "Amr Hany"
ROLE = "AI Engineer · Software Engineer"
OPEN_LINES = ["Open to Summer 2027 software", "engineering and ML internships"]
OPEN = " ".join(OPEN_LINES)

# Copy from facts.md only.
PROJECTS = [
    dict(key="teamup", title="TeamUP Campus", accent="a1", art="teamup",
         desc="Students find verified opportunities, form teams and book mentors. "
              "114 typed operations and 90 server handlers behind one API route.",
         tags=["React", "TypeScript", "Firebase", "Live"]),
    dict(key="gridrescue", title="GridRescue", accent="a2", art="grid",
         desc="Ranks which US county power outages will escalate in the next 3 hours, "
              "at 3.6x the base rate on a held-out year.",
         tags=["PySpark", "XGBoost", "SHAP", "96.2M outage records"]),
    dict(key="segel", title="Segel", accent="a3", art="segel",
         desc="Patient-owned health records with Gemini OCR and an offline NFC/QR emergency card. "
              "I led the team of 4.",
         tags=["Next.js", "Firebase", "Gemini", "Top 10% at IMPACT ECU Hackathon"]),
    dict(key="roadsentinel", title="RoadSentinel AI", accent="a4", art="road",
         desc="Road incident detection prototype: YOLOv8 and ByteTrack vehicle tracking feed an XGBoost "
              "crash-triage model. I led the team of 4.",
         tags=["YOLOv8", "ByteTrack", "XGBoost", "Streamlit"]),
    dict(key="mission-el-gheet", title="MISSION EL GHEET", accent="a1", art="sprout",
         desc="Voice-first crop rotation planner. I built the Promise Test engine that checks "
              "a farmer's plan four seasons ahead.",
         tags=["NASA Space Apps 2026", "Team lead of 5"]),
    dict(key="pulsemetrics", title="PulseMetrics-V3", accent="a2", art="pulse",
         desc="StatsD-inspired metrics collector in Go, a course team project. "
              "My part: the UDP receiver and bounded queue.",
         tags=["Go", "Team project"]),
]

# Core tools (facts.md). Logo key in icons.ICONS, or None for a plain badge.
BADGES = [
    ("Python", "python"), ("C++", "cplusplus"), ("TypeScript", "typescript"),
    ("PyTorch", "pytorch"), ("scikit-learn", "scikitlearn"), ("XGBoost", None), ("PySpark", "apachespark"),
    ("React", "react"), ("Next.js", "nextdotjs"), ("Firebase", "firebase"), ("Streamlit", "streamlit"),
    ("Git", "git"),
]

HEADINGS = {"stack": "Stack", "projects": "Featured projects", "results": "Results",
            "languages": "Languages", "activity": "Contributions", "contact": "Contact"}

# Full-width (800-unit) images shrink to the README column: 308 px on a 390 px phone (x0.385).
# 29 units is the smallest text on them (11.2 px there).
SMALL = 29


# ------------------------------------------------------------------ frame: stepped corners, outer + inner border

def panel_frame(x, y, wd, h, c, acc, s=8, th=3):
    bg = f'<path d="{notch(x, y, wd, h, s)}" fill="{c["panel"]}"/>'
    border = frame(x, y, wd, h, s, th, c["outer"]) + frame(x + 2 * th, y + 2 * th, wd - 4 * th, h - 4 * th, s - 2, th, acc)
    return bg, border


def chip(x, y, cw, h, c, acc):
    return f'<path d="{notch(x, y, cw, h, 3)}" fill="{c["tile"]}"/>' + frame(x, y, cw, h, 3, 2, acc)


def art_tile(x, y, s, c):
    return f'<path d="{notch(x, y, s, s, 4)}" fill="{c["tile"]}"/>' + frame(x, y, s, s, 4, 2, c["dim"])


# ------------------------------------------------------------------ header scene

def pixel_disc(cx, cy, r, u=4):
    d = []
    for yy in range(-r, r, u):
        half = round(math.sqrt(max(r * r - (yy + u / 2) ** 2, 0)) / u) * u
        if half:
            d.append(f"M{cx - half},{cy + yy}h{2 * half}v{u}h{-2 * half}z")
    return "".join(d)


def ridge(width, base, harm, step=8, bottom=360):
    """Stepped hill silhouette (8 px stairs)."""
    d = f"M0,{bottom}"
    for x in range(0, width + step, step):
        y = base + sum(a * math.sin(2 * math.pi * k * x / width + ph) for k, a, ph in harm)
        d += f"V{round(y / 8) * 8}H{min(x + step, width)}"
    return d + f"V{bottom}Z"


def conifer(x, y, s, color):
    rows = [(5, 0), (4, 1), (4, 2), (3, 3), (3, 4), (2, 5), (2, 6), (1, 7), (1, 8)]
    d = "".join(f"M{x - n * s},{y - (i + 2) * s}h{2 * n * s}v{s}h{-2 * n * s}z" for n, i in rows)
    d += f"M{x - s // 2},{y - 2 * s}h{s}v{2 * s}h{-s}z"
    return f'<path d="{d}" fill="{color}"/>'


# A figure in the water right of the text box, side view facing right, in four movement phases.
# Pixel keys: A and B head colours, U upper body (above the waterline), L lower body, S and W lower-body colours above and
# below the waterline, T trail. Rows 0-4 are above the waterline.
FIGURE = [
    # phase 1: long and flat
    ["........................",
     "........................",
     "........................",
     ".................AAA....",
     ".TT..SSSSUUUUUUUUAAAB...",
     "T..LLWWWWLLLLLLLLLL.LLLL",
     ".LLLLLL.................",
     "........................",
     "........................",
     "........................"],
    # phase 2: head and shoulders raised
    ["................AAA.....",
     "...............AAAAB....",
     "................UUUU....",
     "............UUUUUU.LL...",
     "T.......SSSUUUUU...LLTT.",
     ".T..LLWWWWLLLL...LL.....",
     "LLLLLL..................",
     "........................",
     "........................",
     "........................"],
    # phase 3: gathered
    ["........................",
     "........................",
     ".................AAA....",
     "................AAAAB...",
     "...LLL...SSSUUUUU...LLLL",
     "....LL..WWWWLLLL........",
     ".....LLLWW..............",
     "......LL................",
     "........................",
     "........................"],
    # phase 4: extended, with a trail
    ["........................",
     "........................",
     "........................",
     "..................AAA...",
     "TTT....SSSSUUUUUUUAAAB..",
     ".T.LLLLWWWWLLLLLLL..LLLL",
     "LLLLL...................",
     "LL......................",
     "........................",
     "........................"],
]
assert all(len(r) == 24 for f in FIGURE for r in f) and all(len(f) == 10 for f in FIGURE)
STILL = 1          # pose shown when motion is reduced, and before animation starts (phase 2)
PHASE = 1.0        # seconds per phase
DRIFT = 12         # px of slow drift to the right and back; x stays within 560-788 (box ends by 548, frame at 796)


def lake_figure(s, x0, y0, u=9):
    """The figure stays near one spot (always in view); its phases and the drifting ripples carry the motion."""
    cols = {"A": s["head_a"], "B": s["head_b"], "U": s["body_hi"], "L": s["body_lo"], "S": s["lower_hi"], "W": s["lower_lo"], "T": s["trail"]}
    n = len(FIGURE)
    out = ['<g class="dr">']
    for k, rows in enumerate(FIGURE):
        d = {ch: [] for ch in cols}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in d:
                    d[ch].append(f"M{x0 + i * u},{y0 + j * u}h{u}v{u}h{-u}z")
        vis = "" if k == STILL else ' visibility="hidden"'
        delay = -(n * PHASE - k * PHASE) if k else 0
        out.append(f'<g class="ph" style="animation-delay:{delay:.2f}s"{vis}>'
                   + "".join(f'<path d="{"".join(v)}" fill="{cols[ch]}"/>' for ch, v in d.items() if v) + "</g>")
    out.append("</g>")
    cyc = n * PHASE
    css = (f".ph{{animation:ph {cyc:.2f}s steps(1) infinite}}"
           f"@keyframes ph{{0%{{visibility:visible}}{100 / n:.0f}%,100%{{visibility:hidden}}}}"
           f".dr{{animation:dr 12s steps(6) infinite}}"
           f"@keyframes dr{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX({DRIFT}px)}}}}")
    return "".join(out), css


def header_text(c, x, top):
    """Name, role and internship lines, shifted so the ink of the block starts exactly at `top`.
    Returns (svg, width, height)."""
    lines = [(NAME, "pixel", 46, 0, c["ink"]), (ROLE, "bold", SMALL, 50, c["role"]),
             (OPEN_LINES[0], "bold", SMALL, 93, c["open"]), (OPEN_LINES[1], "bold", SMALL, 129, c["open"])]
    lo, hi = math.inf, -math.inf
    for text, font, size, base, _ in lines:
        a, b = ybounds(svgtext.path(text, font, size, 0, base))
        lo, hi = min(lo, a), max(hi, b)
    width = max(w(text, font, size) for text, font, size, _, _ in lines)
    out = "".join(t(text, font, size, x, top - lo + base, col) for text, font, size, base, col in lines)
    return out, width, hi - lo


def header(mode):
    """Pixel lake: sky bands, moon or sun, drifting clouds, hills with pines, rippling water and a figure
    in the water. The text sits in an opaque box; everything that moves stays outside it."""
    c, s, W, H = PAL[mode], SCN[mode], 800, 400
    rnd = random.Random(4)
    g, css = [], ""
    for (y0, y1), col in zip([(0, 150), (150, 190), (190, 222), (222, 300)], s["sky"]):
        g.append(f'<rect y="{y0}" width="{W}" height="{y1 - y0}" fill="{col}"/>')
    if s["night"]:  # stars joined into a small graph (static)
        stars = [(560, 40), (604, 28), (640, 58), (596, 84), (700, 128), (744, 36), (560, 112), (760, 150)]
        g.append('<path d="M560,40L604,28L640,58L596,84L560,40M640,58L700,128M604,28L744,36" stroke="'
                 + s["star"] + '" stroke-opacity=".35" stroke-width="2" fill="none"/>')
        g += [f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="{s["star"]}"/>' for x, y in stars]
    g.append(f'<path d="{pixel_disc(690, 88, 28)}" fill="{s["orb"]}"/>')
    # clouds drift in the band above the text box (y < 68)
    cl = []
    for cx, cy, k in ((120, 22, 1.0), (430, 42, 0.8), (760, 18, 0.9)):
        u = 8
        for dx, dy, n in ((0, 1, 6), (1, 0, 3), (2, 1, 4), (-1, 2, 9)):
            cl.append(f"M{cx + dx * u * k:.0f},{cy + dy * u}h{n * u * k:.0f}v{u}h{-n * u * k:.0f}z")
    g.append(f'<g class="cl"><path d="{"".join(cl)}" fill="{s["cloud"]}"/>'
             f'<path transform="translate({W},0)" d="{"".join(cl)}" fill="{s["cloud"]}"/></g>')
    css += f".cl{{animation:cl 60s steps(100) infinite}}@keyframes cl{{to{{transform:translateX(-{W}px)}}}}"
    g.append(f'<path d="{ridge(W, 236, [(2, 14, 0.6), (5, 6, 1.4)])}" fill="{s["hill_far"]}"/>')
    g.append(f'<path d="{ridge(W, 268, [(3, 10, 2.2), (7, 5, 0.3)])}" fill="{s["hill_near"]}"/>')
    for x in (568, 610, 652, 704, 750):
        g.append(conifer(x, 292 - rnd.choice((0, 8)), 6, s["tree"]))
    g.append(f'<rect y="292" width="{W}" height="{H - 292}" fill="{s["water"]}"/>')
    rip = "".join(f"M{x},{y}h{rnd.choice((16, 24, 32))}v4h-{16}z"
                  for y in (304, 320, 336, 352, 368, 384) for x in range(rnd.randint(0, 40), W + 80, 96))
    g.append(f'<g class="rp"><path d="{rip}" fill="{s["ripple"]}" fill-opacity=".7"/></g>')
    css += ".rp{animation:rp 4s steps(8) infinite alternate}@keyframes rp{to{transform:translateX(-32px)}}"
    ref = "".join(f"M{690 - wd // 2},{y}h{wd}v4h{-wd}z" for y, wd in ((300, 40), (380, 28), (390, 20)))
    g.append(f'<path class="rf" d="{ref}" fill="{s["reflect"]}"/>')
    css += ".rf{animation:rf 2.4s steps(2) infinite}@keyframes rf{50%{opacity:.45}}"
    # text box: equal padding on all four sides inside the inner border
    bx, by, pad, border = 28, 74, 18, 12
    _, tw, th = header_text(c, 0, 0)
    bw, bh = round(tw + 2 * (pad + border)), round(th + 2 * (pad + border))
    assert by + bh <= 316 and bx + bw <= 548, f"text box too big ({bx + bw}, {by + bh})"
    assert 560 + 24 * 9 + DRIFT <= 790, "figure would reach the frame"
    fig, fcss = lake_figure(s, 560, 300)        # x 560-776, right of the text box (which ends by x 548)
    css += fcss
    g.append(fig)
    bg, brd = panel_frame(bx, by, bw, bh, c, c["a2"])
    txt, _, _ = header_text(c, bx + border + pad, by + border + pad)
    body = [f'<defs><clipPath id="hc"><path d="{notch(0, 0, W, H, 8)}"/></clipPath></defs>',
            f'<g clip-path="url(#hc)">{"".join(g)}</g>', bg, txt, brd, frame(0, 0, W, H, 8, 4, c["outer"])]
    return svg(W, H, "".join(body), f"{NAME}. {ROLE}. {OPEN}.", css)


# ------------------------------------------------------------------ section heading: pixel title + a plain thin rule

def heading(mode, text):
    c, W, H = PAL[mode], 800, 50
    size = 30
    x1 = 2 + w(text, "pixel", size) + 24
    body = t(text, "pixel", size, 2, 40, c["ink"]) + f'<rect x="{x1:.0f}" y="26" width="{W - x1:.0f}" height="2" fill="{c["line"]}"/>'
    return svg(W, H, body, text)


# ------------------------------------------------------------------ project art (16 x 16 grid)

def art(kind, c, ox, oy, u=8):
    a, css = Art(ox, oy, u), ""
    if kind == "grid":  # county risk heatmap; one tile escalates, a ranking scan sweeps the rows
        lv = [[0, 1, 0, 0], [1, 2, 1, 0], [0, 2, 3, 1], [0, 1, 2, 0]]
        cols = [c["dim"], c["a4"], c["a1"], c["a3"]]
        for j in range(4):
            for i in range(4):
                a.r(i * 4, j * 4, 3, 3, cols[lv[j][i]], "hot" if lv[j][i] == 3 else "")
        a.r(0, 0, 15, 1, c["a2"], "scan")
        css = (".hot{animation:hot 2.2s steps(1) infinite}@keyframes hot{50%{opacity:.35}}"
               f".scan{{animation:scan 3.2s steps(4) infinite}}@keyframes scan{{to{{transform:translateY({16 * u}px)}}}}")
    elif kind == "teamup":  # three nodes joined into a team, lighting up in turn
        a.line(3, 3, 12, 3, c["dim"]); a.line(2, 4, 7, 12, c["dim"]); a.line(13, 4, 8, 12, c["dim"])
        for i, (x, y, col) in enumerate(((1, 2, c["a1"]), (11, 2, c["a2"]), (6, 11, c["a3"]))):
            a.r(x, y, 3, 3, col, "nd", f"animation-delay:{i * 0.8}s")
        css = ".nd{animation:nd 2.4s steps(1) infinite}@keyframes nd{0%{opacity:1}33%{opacity:.4}}"
    elif kind == "segel":  # a health record card: cross, lines, a QR corner
        a.r(1, 2, 14, 1, c["muted"]); a.r(1, 13, 14, 1, c["muted"]); a.r(1, 2, 1, 12, c["muted"]); a.r(14, 2, 1, 12, c["muted"])
        a.r(4, 5, 2, 6, c["a3"], "pl"); a.r(2, 7, 6, 2, c["a3"], "pl")
        for y in (5, 7, 9):
            a.r(9, y, 4, 1, c["dim"])
        for x, y in ((10, 11), (12, 11), (11, 12), (12, 12)):
            a.r(x - 1, y - 1, 1, 1, c["a4"])
        css = ".pl{animation:pl 2s steps(2) infinite alternate}@keyframes pl{from{opacity:.55}}"
    elif kind == "road":  # road in perspective, centre-line dashes moving, a tracked vehicle in a detection box
        a.line(1, 15, 6, 2, c["dim"]); a.line(14, 15, 9, 2, c["dim"])
        a.parts.append('<g class="dash">')
        for y in (0, 4, 8, 12, 16):
            a.r(7, y - 4, 1, 2, c["a2"])
        a.parts.append("</g>")
        a.r(5, 9, 4, 3, c["a4"])
        for (x, y, wd, ht) in ((4, 8, 2, 1), (4, 8, 1, 2), (8, 8, 2, 1), (9, 8, 1, 2),
                               (4, 12, 2, 1), (4, 11, 1, 2), (8, 12, 2, 1), (9, 11, 1, 2)):
            a.r(x, y, wd, ht, c["a3"])
        css = f".dash{{animation:dash 1.2s steps(4) infinite}}@keyframes dash{{to{{transform:translateY({4 * u}px)}}}}"
    elif kind == "sprout":  # a crop, and a marker stepping through four seasons ahead
        for x in range(0, 16, 2):
            a.r(x, 12, 1, 1, c["dim"])
        a.r(7, 5, 1, 7, c["a1"]); a.r(5, 6, 2, 1, c["a1"]); a.r(4, 5, 1, 1, c["a1"])
        a.r(8, 4, 2, 1, c["a1"]); a.r(10, 3, 1, 1, c["a1"]); a.r(6, 9, 1, 1, c["a1"]); a.r(8, 8, 2, 1, c["a1"])
        for i, col in enumerate((c["a4"], c["a1"], c["a2"], c["a3"])):
            a.r(i * 4, 14, 3, 2, col)
        a.r(0, 13, 3, 1, c["ink"], "sea")
        css = f".sea{{animation:sea 4s steps(4) infinite}}@keyframes sea{{to{{transform:translateX({16 * u}px)}}}}"
    elif kind == "pulse":  # a metrics line, and a bounded queue filling slot by slot
        pts = [(0, 7), (2, 7), (3, 4), (5, 4), (6, 8), (8, 8), (9, 2), (10, 2), (11, 6), (13, 6), (14, 5), (15, 5)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            a.line(x0, y0, x1, y1, c["a4"])
        for i in range(5):
            x = i * 3 + 1
            a.r(x, 11, 2, 1, c["muted"]); a.r(x, 14, 2, 1, c["muted"])
            a.r(x, 12, 2, 2, c["a2"], "q", f"animation-delay:{i * 0.5}s")
        css = ".q{animation:q 3s steps(1) infinite}@keyframes q{0%{opacity:0}10%{opacity:1}85%{opacity:1}100%{opacity:0}}"
    return a.svg(), css


# ------------------------------------------------------------------ project cards (408 x H, shown at 408 px)

CW = 408
TITLE, DESC, CHIP = 25, 17, 15         # on a 390 px phone (308 px column) these render at 18.9 / 12.8 / 11.3 px
CHIP_H, LINE = 30, 24


def chips(tags, x0, y0, maxw, c, acc):
    out, x, y = [], x0, y0
    for tag in tags:
        cw = w(tag, "bold", CHIP) + 22
        if x > x0 and x + cw > x0 + maxw:
            x, y = x0, y + CHIP_H + 8
        out.append(chip(x, y, cw, CHIP_H, c, acc))
        out.append(t(tag, "bold", CHIP, x + 11, y + CHIP_H / 2 + CHIP * 0.36, c["ink"]))
        x += cw + 8
    return "".join(out), y + CHIP_H


def card_layout(p, c, acc):
    tx = 114
    tl = wrap(p["title"], "xbold", TITLE, CW - tx - 26)
    ty0 = 71 - (len(tl) - 1) * 15
    parts = [t(ln, "xbold", TITLE, tx, ty0 + i * 30, c["ink"], tracking=-0.01) for i, ln in enumerate(tl)]
    y = 140
    for ln in wrap(p["desc"], "medium", DESC, CW - 52):
        parts.append(t(ln, "medium", DESC, 26, y, c["body"]))
        y += LINE
    ch, bottom = chips(p["tags"], 26, y - 6, CW - 52 - 30, c, acc)
    return "".join(parts) + ch, bottom


def card_height():
    c = PAL["dark"]
    return max(card_layout(p, c, c["a1"])[1] for p in PROJECTS) + 26


def card(mode, p, H):
    c = PAL[mode]
    acc = c[p["accent"]]
    content, _ = card_layout(p, c, acc)
    artsvg, css = art(p["art"], c, 30, 30, u=4)
    bg, border = panel_frame(0, 0, CW, H, c, acc, s=6, th=3)
    body = bg + art_tile(22, 22, 80, c) + artsvg + content + pixel_arrow(CW - 34, H - 38, 4, c["arrow"]) + border
    return svg(CW, H, body, f'{p["title"]}: {p["desc"]} ({", ".join(p["tags"])})', css)


# ------------------------------------------------------------------ stack badges (shown at natural size)

BH, BTXT = 36, 15


def badge(mode, label, icon):
    c = PAL[mode]
    x = 12
    parts = []
    if icon:
        parts.append(f'<path transform="translate({x},{(BH - 18) / 2}) scale(.75)" d="{ICONS[icon]}" fill="{c["ink"]}"/>')
        x += 18 + 8
    else:
        x += 2
    parts.append(t(label, "bold", BTXT, x, BH / 2 + BTXT * 0.36, c["ink"]))
    W = round(x + w(label, "bold", BTXT) + 14)
    body = f'<path d="{notch(0, 0, W, BH, 3)}" fill="{c["panel"]}"/>' + "".join(parts) + frame(0, 0, W, BH, 3, 2, c["a1"])
    return svg(W, BH, body, label), W


def slug(label):
    return {"C++": "cpp", "Next.js": "nextjs"}.get(label, label.lower())


# ------------------------------------------------------------------ contact buttons (static)

def button(mode, kind):
    c, W, H = PAL[mode], 340, 96
    acc = c["a1"] if kind == "email" else c["a4"]
    label = "Email" if kind == "email" else "LinkedIn"
    a = Art(30, 22, 5)
    if kind == "email":
        a.r(0, 1, 10, 1, acc); a.r(0, 8, 10, 1, acc); a.r(0, 1, 1, 8, acc); a.r(9, 1, 1, 8, acc)
        a.line(1, 2, 4, 5, acc); a.line(8, 2, 5, 5, acc)
    else:
        a.r(0, 0, 10, 1, acc); a.r(0, 9, 10, 1, acc); a.r(0, 0, 1, 10, acc); a.r(9, 0, 1, 10, acc)
        a.r(2, 2, 2, 2, acc); a.r(1, 5, 4, 3, acc); a.r(6, 3, 2, 1, acc); a.r(6, 5, 2, 1, acc)
    bg, border = panel_frame(0, 0, W, H, c, acc, s=6, th=3)
    body = bg + a.svg() + t(label, "xbold", 34, 104, 60, c["ink"]) + pixel_arrow(W - 44, H / 2 - 15, 6, c["arrow"]) + border
    return svg(W, H, body, label)


# ------------------------------------------------------------------ project links and the README project block

# GitHub strips CSS from a README, but keeps <source media="..."> on pictures. That is enough to put every
# project's links under its own card in both layouts:
#   two columns (window >= 1280 px):  card 1 | card 2, then links 1 | links 2
#   one column (narrower):            card 1, links 1, card 2, links 2
# So the links of a left-hand card appear twice in the source, and the copy that is out of place shrinks to a
# transparent 1 px image. Spacers are transparent too. Nothing may have whitespace around it: a space would
# add about 4 px and break the row. README column: 846 px from a 1300 px window, 829 px or more at 1280 px.
LW, LH, LGAP = 132, 34, 8               # link image (button plus gap to its right), button height
GAPS = {"1": 1, "6": 6, "24": 24, "line": 846}
LINKS = {
    "teamup": [("live", "https://teamupcampus.vercel.app"), ("private", None)],
    "gridrescue": [("live", "https://gridrescue.streamlit.app"), ("code", "https://github.com/Amrhany06/GridRescue")],
    "segel": [("live", "https://segel-webapp.vercel.app"), ("code", "https://github.com/Amrhany06/segel")],
    "roadsentinel": [("live", "https://roadsentinal-ai.streamlit.app"),
                     ("code", "https://github.com/Amrhany06/RoadSentinel-AI")],
    "mission-el-gheet": [("team", "https://github.com/mahmodhafez/MISSION-EL-GHEET")],
    "pulsemetrics": [("code", "https://github.com/Amrhany06/PulseMetrics-V3")],
}
LINK_LABELS = {"live": "Live app", "code": "Code", "team": "Team repo", "private": "Private code"}
WIDE, NARROW = "(min-width: 1280px)", "(max-width: 1279.98px)"


def link_button(mode, kind):
    c, label = PAL[mode], LINK_LABELS[kind]
    bw, size = LW - LGAP, 15
    if kind == "private":               # a plain note, not a button
        body = t(label, "medium", size, 6, LH / 2 + size * 0.36, c["muted"])
    else:
        acc = c["a1"] if kind == "live" else c["a4"]
        tw = w(label, "bold", size)
        x = (bw - tw - 8 - 9) / 2
        body = (f'<path d="{notch(0, 0, bw, LH, 3)}" fill="{c["panel"]}"/>'
                + t(label, "bold", size, x, LH / 2 + size * 0.36, c["ink"])
                + pixel_arrow(x + tw + 8, LH / 2 - 7.5, 3, c["arrow"]) + frame(0, 0, bw, LH, 3, 2, acc))
    return svg(LW, LH + 14, body, label)


def gap_svg(width):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 1" width="{width}" height="1">'
            f'<path d="M0,0h{width}v1H0z" fill="none"/></svg>\n')


def _source(media, name):
    return f'<source media="{media}" srcset="assets/{name}.svg">'


def _picture(name, alt, extra="", width=""):
    size = f' width="{width}"' if width else ""
    return ("<picture>" + extra + _source("(prefers-color-scheme: dark)", f"{name}-dark")
            + _source("(prefers-color-scheme: light)", f"{name}-light")
            + f'<img src="assets/{name}-dark.svg"{size} alt="{alt}"></picture>')


def _gap(*sources):
    return "<picture>" + "".join(_source(m, n) for m, n in sources) + '<img src="assets/gap-1.svg" alt=""></picture>'


# Forces a new row between about 600 and 1280 px, where a card leaves room beside it. 1 px elsewhere.
BREAK = _gap((WIDE, "gap-1"), ("(min-width: 600px)", "gap-line"))
GUTTER = _gap(("(min-width: 1300px)", "gap-24"), (WIDE, "gap-6"))


def _links(p, hide="", tail=""):
    """The links of one project. `hide` is the media query in which they shrink to 1 px; `tail` goes in the last link."""
    items, extra = LINKS[p["key"]], _source(hide, "gap-1") if hide else ""
    out, last = [], max(i for i, (_, url) in enumerate(items) if url)
    for i, (kind, url) in enumerate(items):
        if not url:
            continue
        inner = _picture(f"link-{kind}", f'{p["title"]}: {LINK_LABELS[kind].lower()}', extra)
        if i == last:
            inner += "".join(_picture(f"link-{k}", LINK_LABELS[k].lower(), extra) for k, u in items if not u) + tail
        out.append(f'<a href="{url}">{inner}</a>')
    return "".join(out)


def _card(p, tail):
    alt = f'{p["title"]}: {p["desc"]} {", ".join(p["tags"])}.'
    return f'<a href="{LINKS[p["key"]][0][1]}">{_picture("card-" + p["key"], alt, width=CW)}{tail}</a>'


def pad_width(p):
    """Width that puts the right-hand links exactly under the right-hand card (row 1 has 1 px leftovers)."""
    n = len(LINKS[p["key"]])
    return CW + 2 + n - n * LW


def projects_block():
    rows = []
    for left, right in zip(PROJECTS[::2], PROJECTS[1::2]):
        pad = _gap((WIDE, f"gap-{pad_width(left)}"))
        rows.append(_card(left, BREAK) + _links(left, hide=WIDE, tail=BREAK + GUTTER) + _card(right, BREAK)
                    + _links(left, hide=NARROW, tail=pad + GUTTER) + _links(right, tail=BREAK))
    return "<p>" + "".join(rows) + "</p>"


def write_readme():
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- projects:start[^\n]*-->\n).*?(\n<!-- projects:end -->)",
                     lambda m: m[1] + projects_block() + m[2], text, flags=re.S)
    assert n == 1, "README.md needs one projects:start / projects:end pair"
    path.write_text(new, encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ main

def save(path: Path, content: str):
    path.write_text(content, encoding="utf-8", newline="\n")
    kb = path.stat().st_size / 1024
    assert kb < 150, f"{path.name}: {kb:.1f} KB"
    return kb


def contrast_report():
    for mode, c in PAL.items():
        pairs = [("ink/panel", c["ink"], c["panel"]), ("body/panel", c["body"], c["panel"]),
                 ("muted/panel", c["muted"], c["panel"]), ("ink/bg", c["ink"], c["bg"]), ("ink/tile", c["ink"], c["tile"]),
                 ("role/panel", c["role"], c["panel"]), ("open/panel", c["open"], c["panel"])]
        print(f"  {mode}: " + ", ".join(f"{n} {contrast(a, b):.2f}" for n, a, b in pairs))


def main():
    OUT.mkdir(exist_ok=True)
    sizes, widths = {}, {}
    H = card_height()
    for mode in PAL:
        sizes[f"header-{mode}"] = save(OUT / f"header-{mode}.svg", header(mode))
        for key, text in HEADINGS.items():
            save(OUT / f"h-{key}-{mode}.svg", heading(mode, text))
        for p in PROJECTS:
            sizes[f"card-{p['key']}-{mode}"] = save(OUT / f"card-{p['key']}-{mode}.svg", card(mode, p, H))
        for label, icon in BADGES:
            content, widths[label] = badge(mode, label, icon)
            save(OUT / f"badge-{slug(label)}-{mode}.svg", content)
        for kind in ("email", "linkedin"):
            save(OUT / f"btn-{kind}-{mode}.svg", button(mode, kind))
        for kind in LINK_LABELS:
            save(OUT / f"link-{kind}-{mode}.svg", link_button(mode, kind))
    for name, width in {**GAPS, **{str(pad_width(p)): pad_width(p) for p in PROJECTS[::2]}}.items():
        save(OUT / f"gap-{name}.svg", gap_svg(width))
    write_readme()
    big = sorted(sizes.items(), key=lambda kv: -kv[1])[:3]
    print(f"card height {H}; badge widths {widths}; largest " + ", ".join(f"{n} {kb:.1f} KB" for n, kb in big))
    contrast_report()


if __name__ == "__main__":
    main()
