#!/usr/bin/env python3
"""Draw the animated images used in README.md.

    pip install fonttools
    python3 scripts/build_profile.py

Writes assets/profile/*.svg. Edit the texts and figures in CARDS below and run
it again. GitHub shows SVGs as plain images, so there is no JavaScript, and all
text is drawn as outlines so it does not depend on the reader's fonts.
Everything random is seeded: the same script always gives the same files.
"""

import math
import random
from functools import lru_cache
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "profile"
FONTS = Path(__file__).resolve().parent / "fonts"

ORANGE, BLUE = "#D4450C", "#1D5FBF"
EMPTY, PANEL = "#DDE3EA", "#F4F6F8"
INK, MUTED = "#1F2328", "#4A5563"
TILES = [ORANGE, BLUE, "#F2B84B", "#9DB4CC", "#5E9A6B"]

CARD_W, CARD_H = 409, 292
PAD = 24
PLOT_W = CARD_W - 2 * PAD
PLOT_Y = 104

# Each class is one looping movement. Without animations (reduced motion, or a
# viewer that ignores them) every element is already in its finished state.
CSS = """
.draw{stroke-dasharray:1;animation:draw 12s linear infinite both}
.ride{offset-rotate:0deg;offset-distance:100%;animation:ride 12s linear infinite both}
.roam{offset-rotate:0deg;offset-distance:62%;animation:roam 12s ease-in-out infinite both}
.grow{transform-box:fill-box;transform-origin:left;animation:grow 12s ease-out infinite both}
.show{animation:show 12s linear infinite both}
.pop{transform-box:fill-box;transform-origin:center;animation:pop 12s ease-out infinite both}
.say{animation:say 12s ease-out infinite both}
.count{animation:count 1.6s steps(14) .3s both}
@keyframes draw{0%{stroke-dashoffset:1}26%,100%{stroke-dashoffset:0}}
@keyframes ride{0%{offset-distance:0%}26%,100%{offset-distance:100%}}
@keyframes roam{0%,26%{offset-distance:5%}48%{offset-distance:88%}70%{offset-distance:35%}100%{offset-distance:62%}}
@keyframes grow{0%,22%{transform:scaleX(0)}34%,100%{transform:scaleX(1)}}
@keyframes show{0%{opacity:0}2%,100%{opacity:1}}
@keyframes pop{0%{transform:scale(0)}5%,100%{transform:scale(1)}}
@keyframes say{0%{opacity:0;transform:translateY(8px)}3%,100%{opacity:1;transform:none}}
@keyframes count{from{transform:translateY(840px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


# ---------------------------------------------------------------- text

@lru_cache
def font(name):
    f = TTFont(FONTS / f"{name}.ttf")
    return f.getGlyphSet(), f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm


def text(s, x, y, size, color, face="Archivo-Regular", spacing=0.0):
    """Return (svg path, width) for one line of text with its baseline at y."""
    glyphs, cmap, metrics, upm = font(face)
    k = size / upm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    cx = x
    for ch in s:
        name = cmap[ord(ch)]
        glyphs[name].draw(TransformPen(pen, Transform(k, 0, 0, -k, cx, y)))
        cx += metrics[name][0] * k + spacing * size
    return f'<path d="{pen.getCommands()}" fill="{color}"/>', cx - x


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


def polyline(points):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def drawn(d, color, width, seconds=0.0, extra=""):
    return (f'<path d="{d}" pathLength="1" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="round" class="draw" {delay(seconds)} {extra}/>')


def document(w, h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{label}"><title>{label}</title><style>{CSS}</style>'
            f'<rect width="{w}" height="{h}" rx="8" fill="{PANEL}"/>{body}</svg>\n')


# ---------------------------------------------------------------- plots

def paths_header(w=832, x0=300, x1=690, mid=180, amp=54, n=64, steps=70):
    """Random walks from one point, and the distribution of where they end."""
    rng = random.Random(11)
    out, lead = [], ""
    for j in range(n):
        v, pts = 0.0, [(x0, mid)]
        for i in range(1, steps + 1):
            v += rng.gauss(0, 1) / math.sqrt(steps)
            if i % 2 == 0:
                pts.append((x0 + (x1 - x0) * i / steps, mid - v * amp))
        d = polyline(pts)
        if j == 5:
            lead = drawn(d, ORANGE, 3, 0.3) + (
                f'<circle r="6" fill="{ORANGE}" class="ride" '
                f'style="animation-delay:.3s;offset-path:path(\'{d}\')"/>')
        else:
            out.append(drawn(d, "#7D92A8", 1, (j % 16) * 0.09, 'opacity=".38"'))
    bins = [0] * 13
    for _ in range(4000):
        b = int((rng.gauss(0, 1) + 3.25) / 0.5)
        if 0 <= b < 13:
            bins[b] += 1
    for i, count in enumerate(bins):
        y = mid - (-3 + i * 0.5) * amp - amp * 0.22
        out.append(f'<rect x="{x1 + 12}" y="{y:.1f}" width="{count / max(bins) * (w - x1 - 36):.1f}" '
                   f'height="{amp * 0.44:.1f}" fill="{ORANGE}" class="grow" {delay(abs(i - 6) * 0.1)}/>')
    return "".join(out) + lead


def squares(cells, color, seconds=None):
    d = "".join(f"M{x:.1f} {y:.1f}h{w:.1f}v{h:.1f}h-{w:.1f}z" for x, y, w, h in cells)
    motion = "" if seconds is None else f'class="show" {delay(seconds)}'
    return f'<path d="{d}" fill="{color}" {motion}/>'


def fill_grid(cols, total, filled, gap, chunk, seconds, h=92):
    """Cells that fill up in reading order until `filled` of `total` are on."""
    rows = math.ceil(total / cols)
    s = min((PLOT_W + gap) / cols, (h + gap) / rows)
    cells = [(i % cols * s, i // cols * s, s - gap, s - gap) for i in range(total)]
    on = [cells[i:i + chunk] for i in range(0, filled, chunk)]
    return squares(cells, EMPTY) + "".join(
        squares(c, ORANGE, seconds * i / len(on)) for i, c in enumerate(on))


def solver_grid(cols=31, total=93, gap=3, groups=16):
    """Cells that turn on in scattered groups, like a roster being solved."""
    s = (PLOT_W + gap) / cols
    cells = [(i % cols * s, 10 + i // cols * (s + 10), s - gap, s - gap + 8) for i in range(total)]
    order = list(range(total))
    random.Random(2).shuffle(order)
    return squares(cells, EMPTY) + "".join(
        squares([cells[i] for i in order[g::groups]], ORANGE if g % 3 else BLUE, g * 0.16)
        for g in range(groups))


def bubble(x, y, line, fill, color, seconds):
    path, width = text(line, x + 12, y + 21, 14, color)
    return (f'<g class="say" {delay(seconds)}><rect x="{x}" y="{y}" width="{width + 24:.0f}" '
            f'height="32" rx="10" fill="{fill}"/>{path}</g>')


def board(h=112):
    s, rng, out = h / 8.2, random.Random(4), []
    for r, n in enumerate((3, 4, 5, 4, 3)):
        for q in range(n):
            cx = 60 + (q - (n - 1) / 2) * s * math.sqrt(3)
            cy = h / 2 + (r - 2) * s * 1.5
            pts = " ".join(f"{cx + s * .92 * math.cos(math.radians(60 * a - 30)):.1f},"
                           f"{cy + s * .92 * math.sin(math.radians(60 * a - 30)):.1f}" for a in range(6))
            out.append(f'<polygon points="{pts}" fill="{rng.choice(TILES)}" class="pop" '
                       f'{delay(len(out) * 0.07)}/>')
    return ("".join(out)
            + bubble(140, 2, "Two wheat for your ore?", BLUE, "#FFFFFF", 1.5)
            + bubble(169, 40, "Three, and we have a deal", "#FFFFFF", INK, 2.9)
            + bubble(140, 78, "Done", BLUE, "#FFFFFF", 4.2))


def call_price(spot, strike=100, vol=0.3, years=1, rate=0.02):
    cdf = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    d1 = (math.log(spot / strike) + (rate + vol * vol / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    return spot * cdf(d1) - strike * math.exp(-rate * years) * cdf(d2)


def option_curve(h=100):
    """Black-Scholes call price (solid) against its payoff at expiry (dashed)."""
    at = lambda s, v: ((s - 50) / 100 * PLOT_W, h - 6 - v / 56 * (h - 12))
    payoff = polyline([at(s, max(s - 100, 0)) for s in (50, 100, 150)])
    price = polyline([at(s, call_price(s)) for s in range(50, 151, 4)])
    return (f'<path d="{payoff}" fill="none" stroke="{BLUE}" stroke-width="1.5" stroke-dasharray="4 4"/>'
            + drawn(price, ORANGE, 2.5)
            + f'<circle r="6" fill="{ORANGE}" class="roam" style="offset-path:path(\'{price}\')"/>')


def particle_filter(h=100, steps=60, particles=150):
    """A small bootstrap filter: hidden variance (blue), its estimate (orange)."""
    rng = random.Random(7)
    def move(v):
        return max(1e-4, v + 2 * (.04 - v) / 50 + .35 * math.sqrt(v / 50) * rng.gauss(0, 1))
    v, cloud, truth, guess, dots = .04, [.04] * particles, [], [], ""
    at = lambda i, v: (i / (steps - 1) * PLOT_W, h - 4 - min(v, .12) / .12 * (h - 8))
    for i in range(steps):
        v = move(v)
        ret = rng.gauss(0, math.sqrt(v / 50))
        cloud = [move(p) for p in cloud]
        weights = [math.exp(-ret * ret * 50 / 2 / p) / math.sqrt(p) for p in cloud]
        cloud = rng.choices(cloud, weights, k=particles)
        truth.append(at(i, v))
        guess.append(at(i, sum(cloud) / particles))
        if i % 2 == 0:
            dots += squares([(*at(i, p), 2, 2) for p in rng.sample(cloud, 5)], BLUE, i / steps * 3.1)
    return (f'<g opacity=".55">{dots}</g>' + drawn(polyline(truth), BLUE, 1.5)
            + drawn(polyline(guess), ORANGE, 2.5))


# ---------------------------------------------------------------- cards

# file name, big figure, what it means (two lines), repo, description, plot
CARDS = [
    ("pitwall", "53%", ["of comparisons won against 57", "real strategies, in modelled time"],
     "pitwall", "F1 pit stops as a Markov decision process",
     lambda: fill_grid(25, 100, 53, 4, 1, 2.0)),
    ("beat-the-dealer", "380/380", ["decisions match the", "exact solver"],
     "beat-the-dealer", "Blackjack strategy by Monte Carlo, in Python and C",
     lambda: fill_grid(38, 380, 380, 2.5, 5, 2.4)),
    ("medical-rosters", "93/93", ["hospital duties covered, in", "under a second"],
     "medical-roster-optimization", "Fair duty rosters with a MILP. Team of three", solver_grid),
    ("chatan", "3 bots", ["you can haggle with in plain", "language"],
     "settlers-of-chatan", "Catan in Unity, with a trained intent classifier. Team of two", board),
    ("option-pricer", "182", ["unit tests behind every price"],
     "monte-carlo-option-pricer", "European, Asian and barrier options under Heston", option_curve),
    ("heston-filter", "Hidden", ["volatility, tracked from", "prices alone"],
     "scm-heston-filter", "Bootstrap particle filter for the Heston model", particle_filter),
]


def figure(s):
    """The big number. If it starts with digits (and is a result) it counts up."""
    big = dict(size=50, color=ORANGE, face="Archivo-Bold", spacing=-0.02)
    final, width = text(s, PAD, 60, **big)
    digits = s[:len(s) - len(s.lstrip("0123456789"))]
    if not digits or " " in s:
        return final, width
    steps = 14
    column = ""
    for i in range(steps + 1):
        value = round(int(digits) * (1 - (1 - i / steps) ** 2))
        column += text(f"{value}{s[len(digits):]}", PAD, 60 + 60 * (i - steps), **big)[0]
    # The column rests on its last row; the animation starts it on the first.
    return (f'<svg x="0" y="14" width="{CARD_W}" height="56" viewBox="0 14 {CARD_W} 56">'
            f'<g class="count">{column}</g></svg>'), width


def card(big, meaning, repo, line, plot):
    number, width = figure(big)
    body = number
    for i, row in enumerate(meaning):
        body += text(row, PAD + width + 12, 41 + 19 * i, 15, MUTED)[0]
    body += f'<g transform="translate({PAD} {PLOT_Y})">{plot()}</g>'
    body += text(repo, PAD, 242, 15, INK, "IBMPlexMono-SemiBold")[0]
    body += text(line, PAD, 264, 14, MUTED)[0]
    return document(CARD_W, CARD_H, f"{repo}: {big} {' '.join(meaning)}. {line}.", body)


def header():
    body = paths_header()
    for i, row in enumerate(("Claudia", "Lopez")):
        body += text(row, 32, 79 + 56 * i, 58, INK, "Archivo-Bold", -0.02)[0]
    for i, row in enumerate(("I turn uncertainty into", "a number I can act on.")):
        body += text(row, 32, 291 + 29 * i, 22, "#333D48")[0]
    return document(832, 360, "Claudia Lopez. I turn uncertainty into a number I can act on.", body)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "header.svg").write_text(header())
    for name, *rest in CARDS:
        (OUT / f"{name}.svg").write_text(card(*rest))
    for f in sorted(OUT.glob("*.svg")):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
