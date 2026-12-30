"""Languages card for the profile README, in the profile's own style (no third-party stats service).

In GitHub Actions:  python scripts/languages_card.py            (reads GITHUB_TOKEN, GITHUB_REPOSITORY_OWNER)
Offline / preview:  python scripts/languages_card.py --from-json langs.json

Counts language bytes across the user's own repositories that are not forks (the profile repo
itself is skipped). Jupyter Notebook and HTML are excluded so notebook output does not swamp the card.

Which repositories are visible depends on the token. The workflow's GITHUB_TOKEN only sees public
repositories (and this one), so private repos are not counted. To count private ones too, store a
fine-grained personal access token (read-only "Metadata" on all repositories) as the secret
LANGS_TOKEN and set INCLUDE_PRIVATE=1; the card caption then says "repositories" instead of
"public repositories".
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgtext  # noqa: E402

API = "https://api.github.com"
EXCLUDE = {"Jupyter Notebook", "HTML"}
MAX_ROWS = 8            # legend rows: top 7 + "Other", or top 8 if that is all there is
ROOT = Path(__file__).resolve().parent.parent

import theme  # noqa: E402
from pixelkit import esc, frame, notch  # noqa: E402

MIN_SHARE = 1.0         # languages under 1% are combined into "Other"

# Each language keeps its own colour, fixed by name (not by rank). Based on the Okabe-Ito colour-blind-safe
# set, tuned so the hues also differ in lightness (the big four alternate light/dark/light/dark in both
# modes) and the legend prints every percentage next to its name.
# One tone per theme mode so each swatch keeps at least 3:1 against its card.
LANG_COLORS = {
    #              dark card   light card
    "Python":     ("#9AD4F5", "#0A4F86"),   # sky / deep blue
    "TypeScript": ("#F2B630", "#7A4E00"),   # amber / brown
    "Kotlin":     ("#C0649C", "#C0629A"),   # reddish purple
    "Go":         ("#1E9E78", "#2E9466"),   # bluish green
    "CSS":        ("#F07C3E", "#C24E12"),   # vermillion
    "JavaScript": ("#F0E442", "#857600"),   # yellow
    "C++":        ("#B7B4F0", "#5B55B5"),   # lavender / indigo
    "Java":       ("#D9A066", "#8A5A26"),   # tan
    "Shell":      ("#9AD17A", "#4D7A2E"),   # leaf
}
# Spare colours for languages not listed above. Within one card each spare is used at most once.
SPARE = [("#E8B4C8", "#9C3D66"), ("#8FD0C8", "#2B7369"), ("#D4C27A", "#6F6224"), ("#E87070", "#B02E2E"),
         ("#8FA6F0", "#2F4FB0"), ("#B79AF0", "#5E3AA0"), ("#B4C46A", "#56661C"), ("#C9A07E", "#6E4528")]
OTHER = ("#8C8F86", "#77756C")


def lang_color(lang: str, mode: str) -> str:
    """Colour of a listed language (or Other). Unlisted languages get theirs from colour_map()."""
    i = 0 if mode == "dark" else 1
    return OTHER[i] if lang == "Other" else LANG_COLORS[lang][i]


def colour_map(rows: list[tuple[str, float]]) -> tuple[list[tuple[str, float]], dict[str, int]]:
    """Give every unlisted language its own spare colour (index into SPARE), never reusing one in a card.
    Each starts from a slot fixed by its name and takes the next free one, assigned in name order, so the
    result does not depend on rank. If the spares run out, the remaining unlisted languages join Other."""
    spare: dict[str, int] = {}
    used: set[int] = set()
    extra = 0.0
    for lang, p in sorted((r for r in rows if r[0] not in LANG_COLORS and r[0] != "Other"), key=lambda r: r[0]):
        if len(used) == len(SPARE):
            extra += p
            continue
        k = sum(map(ord, lang)) % len(SPARE)
        while k in used:
            k = (k + 1) % len(SPARE)
        used.add(k)
        spare[lang] = k
    if extra:
        rows = [r for r in rows if r[0] in LANG_COLORS or r[0] in spare or r[0] == "Other"]
        other = sum(p for l, p in rows if l == "Other") + extra
        rows = [r for r in rows if r[0] != "Other"] + [("Other", other)]
    return rows, spare


def bar_widths(shares: list[float], usable: float, minimum: float = 4.0) -> list[float]:
    """Segment widths proportional to the shares, with a visible minimum, summing exactly to `usable`."""
    fixed: set[int] = set()
    while True:
        free = usable - minimum * len(fixed)
        total = sum(p for i, p in enumerate(shares) if i not in fixed)
        ws = [minimum if i in fixed else (free * p / total if total else free / (len(shares) - len(fixed)))
              for i, p in enumerate(shares)]
        small = {i for i, wd in enumerate(ws) if i not in fixed and wd < minimum}
        if not small:
            return ws
        fixed |= small


# ---------------------------------------------------------------- fetching

def _get(url: str, token: str | None) -> tuple[object, dict]:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "profile-languages-card"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last: Exception | None = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 500, 502, 503, 504) and attempt < 3:
                last = e
                time.sleep(2 ** attempt * 3)
                continue
            raise
        except urllib.error.URLError as e:
            last = e
            time.sleep(2 ** attempt * 3)
    raise RuntimeError(f"GET {url} failed: {last}")


def _paged(url: str, token: str | None) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        sep = "&" if "?" in url else "?"
        data, _ = _get(f"{url}{sep}per_page=100&page={page}", token)
        assert isinstance(data, list)
        out.extend(data)
        if len(data) < 100:
            return out
        page += 1


def fetch(user: str, token: str | None, include_private: bool) -> tuple[dict[str, dict[str, int]], bool]:
    """Return ({repo: {language: bytes}}, counted_private)."""
    if include_private:
        repos = _paged(f"{API}/user/repos?affiliation=owner&visibility=all", token)
    else:
        repos = _paged(f"{API}/users/{user}/repos?type=owner", token)
    counted_private = False
    result: dict[str, dict[str, int]] = {}
    for repo in repos:
        if repo.get("fork") or repo["owner"]["login"].lower() != user.lower():
            continue
        if repo["name"].lower() == user.lower():      # the profile repo itself
            continue
        langs, _ = _get(f"{API}/repos/{repo['full_name']}/languages", token)
        assert isinstance(langs, dict)
        result[repo["name"]] = langs
        counted_private |= bool(repo.get("private"))
    return result, counted_private


# ---------------------------------------------------------------- rendering

def summarise(per_repo: dict[str, dict[str, int]]) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for langs in per_repo.values():
        for lang, n in langs.items():
            if lang not in EXCLUDE:
                totals[lang] = totals.get(lang, 0) + int(n)
    grand = sum(totals.values())
    if grand == 0:
        return []
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    keep = [(l, n) for l, n in ranked if n / grand * 100 >= MIN_SHARE]
    rest = sum(n for l, n in ranked if n / grand * 100 < MIN_SHARE)
    if len(keep) > MAX_ROWS - (1 if rest else 0):
        cut = MAX_ROWS - 1
        rest += sum(n for _, n in keep[cut:])
        keep = keep[:cut]
    rows = [(lang, n / grand * 100) for lang, n in keep]
    if rest:
        rows.append(("Other", rest / grand * 100))
    return rows


def _pct(p: float) -> str:
    return "<0.1%" if p < 0.1 else f"{p:.1f}%"


def render(rows: list[tuple[str, float]], theme_mode: str, repo_count: int,
           counted_private: bool, small_screen: bool) -> str:
    """Card in the profile style: stepped double frame, a caption, a bar of solid segments with gaps, and a
    legend with the percentage beside every name. The README puts a "Languages" heading above it.
    Two versions, and the README shows one of them:
      wide:   845 px, 17 px text like the rest of the page, three legend columns (windows from 1012 px)
      small:  800 units with 29-unit text, so it is still 11.2 px in a 308 px phone column"""
    c = theme.PALETTE[theme_mode]
    W, PAD, TXT, COLS = (800, 44, 29, 2) if small_screen else (845, 32, 17, 3)
    rows, spare = colour_map(rows)

    def colour(lang: str) -> str:
        return SPARE[spare[lang]][0 if theme_mode == "dark" else 1] if lang in spare else lang_color(lang, theme_mode)

    kind = "repositories" if counted_private else "public repositories"
    cap_lines = [f"{repo_count} {kind}, by bytes of code.", "Notebooks and HTML are excluded."]
    n_rows = -(-len(rows) // COLS) or 1
    if small_screen:
        cap_base, bar_h, row_h, sw = 66, 30, 50, 22
        bar_y = cap_base + 38 * (len(cap_lines) - 1) + 30
        legend_top = bar_y + bar_h + 58
        H = legend_top + n_rows * row_h + 16
    else:
        cap_lines = [" ".join(cap_lines)]
        cap_base, bar_h, row_h, sw = 46, 20, 30, 14
        bar_y = cap_base + 18
        legend_top = bar_y + bar_h + 36
        H = legend_top + (n_rows - 1) * row_h + 30
    gap = 5

    parts = [f'<path d="{notch(0, 0, W, H, 8)}" fill="{c["panel"]}"/>']
    border = frame(0, 0, W, H, 8, 3, c["outer"]) + frame(6, 6, W - 12, H - 12, 6, 3, c["a1"])
    for i, ln in enumerate(cap_lines):
        parts.append(f'<path d="{svgtext.path(ln, "medium", TXT, PAD, cap_base + i * 38)}" fill="{c["body"]}"/>')

    # bar: one solid segment per language with a visible gap; the total fits the padding exactly
    inner = W - 2 * PAD
    if not rows:
        parts.append(f'<rect x="{PAD}" y="{bar_y}" width="{inner}" height="{bar_h}" fill="{c["dim"]}"/>')
    widths = bar_widths([p for _, p in rows], inner - gap * max(len(rows) - 1, 0))
    x = float(PAD)
    for (lang, _), seg in zip(rows, widths):
        parts.append(f'<rect x="{x:.2f}" y="{bar_y}" width="{seg:.2f}" height="{bar_h}" fill="{colour(lang)}"/>')
        x += seg + gap

    # legend: column-major, "Name  12.3%"
    col_w = inner // COLS
    for i, (lang, p) in enumerate(rows):
        col, r = divmod(i, n_rows)
        cx = PAD + col * col_w
        base = legend_top + r * row_h
        parts.append(f'<rect x="{cx}" y="{base - sw + (0 if small_screen else 1)}" width="{sw}" height="{sw}" fill="{colour(lang)}"/>')
        parts.append(f'<path d="{svgtext.path(lang, "bold", TXT, cx + sw + (14 if small_screen else 10), base)}" fill="{c["ink"]}"/>')
        nx = cx + sw + (14 if small_screen else 10) + svgtext.measure(lang, "bold", TXT) + (12 if small_screen else 8)
        parts.append(f'<path d="{svgtext.path(_pct(p), "medium", TXT, nx, base)}" fill="{c["body"]}"/>')
    if not rows:
        parts.append(f'<path d="{svgtext.path("No language data yet", "medium", TXT, PAD, legend_top)}" fill="{c["body"]}"/>')
    parts.append(border)

    desc = ", ".join(f"{lang} {_pct(p)}" for lang, p in rows) or "no data"
    title = esc(f"Languages across {repo_count} {kind}, by bytes, notebooks and HTML excluded: {desc}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-labelledby="t"><title id="t">{title}</title>'
            + "".join(parts) + "</svg>\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "Amrhany06"))
    ap.add_argument("--out-dir", default=str(ROOT / "assets"))
    ap.add_argument("--from-json", help="offline input: {repo: {language: bytes}}; skips the API")
    args = ap.parse_args()

    if args.from_json:
        per_repo = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
        counted_private = False
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print("GITHUB_TOKEN is not set", file=sys.stderr)
            return 1
        include_private = os.environ.get("INCLUDE_PRIVATE") == "1"
        per_repo, counted_private = fetch(args.user, token, include_private)

    rows = summarise(per_repo)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for mode in theme.PALETTE:
        for name, small_screen in (("languages", False), ("languages-small", True)):
            svg = render(rows, mode, len(per_repo), counted_private, small_screen)
            (out / f"{name}-{mode}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(per_repo)} repos: " + ", ".join(f"{lang} {p:.1f}%" for lang, p in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
