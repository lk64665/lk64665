"""Draw the profile README's hand-sketched SVGs (light = ballpoint, dark = chalk).

    python scripts/build_profile.py            # needs GITHUB_TOKEN for the numbers
    python scripts/build_profile.py --sample   # offline; writes numbers-*.svg to /tmp

Every line is drawn three times with slightly different wobble and the three
versions are cycled, like hand-drawn animation. Drawing is seeded, so files
only change when the content or the numbers change. Requires: fonttools, brotli.
"""
import base64
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from functools import lru_cache
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONT = ASSETS / "fonts" / "hand.woff2"
USER = os.environ.get("PROFILE_USER", "lk64665")
LEETCODE_USER = os.environ.get("LEETCODE_USER", "Lakshay_bansal087")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
W = 840

THEMES = {
    "light": dict(ink="#2340a8", soft="#5a6fbd", mark="#ffd84d", red="#d8412f",
                  tint="#e9edfb", sheet="#fdfdfa", rule="#d5dff2"),
    "dark": dict(ink="#eef0ea", soft="#a9b5ae", mark="#c79a2b", red="#f08c7d",
                 tint="#25332e", sheet="#1b2924", rule="#24362f"),
}

# ---------------------------------------------------------------- text


@lru_cache(None)
def _font():
    return TTFont(FONT)


def text_width(text, size):
    f = _font()
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    return sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text) * size / f["head"].unitsPerEm


def wrap(text, size, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def text(x, y, size, s, color, extra=""):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{color}" {extra}>{escape(s)}</text>'

# ---------------------------------------------------------------- pen


class Layer:
    """A set of strokes that move together; `move` is a CSS animation value."""

    def __init__(self, t, seed, move="", origin="", rest=""):
        self.t, self.rng, self.move, self.origin = t, random.Random(seed), move, origin
        self.rest = rest  # transform used when animation is off
        self.frames = [[], [], []]

    def _j(self, amp):
        return self.rng.uniform(-amp, amp)

    def _emit(self, make, stroke, width, fill):
        """make(jitter) -> path data; jitter(i) gives a stable + per-frame offset."""
        base = {}

        def jitter_for():
            def jit(i, amp=1.6):
                if i not in base:
                    base[i] = (self._j(amp), self._j(amp))
                k = min(.55, amp / 2)
                return base[i][0] + self._j(k), base[i][1] + self._j(k)
            return jit
        for fr in self.frames:
            d = make(jitter_for())
            if fill:  # marker fill, printed slightly off the outline
                fr.append(f'<path d="{d}" fill="{fill}" transform="translate(4 4)"/>')
            if stroke:
                fr.append(f'<path d="{d}" stroke="{stroke}" stroke-width="{width}"/>')

    def poly(self, pts, close=False, fill=None, stroke="ink", width=3.2):
        col = self.t.get(stroke, stroke) if stroke else None
        seq = pts + [pts[0]] if close else pts

        def make(jit):
            P = []
            for i, (x, y) in enumerate(seq):
                k = 0 if close and i == len(seq) - 1 else i
                dx, dy = jit(("p", k), 1.3)
                P.append((x + dx, y + dy))
            d = f"M{P[0][0]:.1f} {P[0][1]:.1f}"
            for i in range(1, len(P)):
                (x0, y0), (x1, y1) = P[i - 1], P[i]
                bow = min(3.0, math.hypot(x1 - x0, y1 - y0) / 45)
                a, b = jit(("a", i), bow), jit(("b", i), bow)
                d += (f"C{x0 + (x1 - x0) / 3 + a[0]:.1f} {y0 + (y1 - y0) / 3 + a[1]:.1f} "
                      f"{x0 + (x1 - x0) * 2 / 3 + b[0]:.1f} {y0 + (y1 - y0) * 2 / 3 + b[1]:.1f} "
                      f"{x1:.1f} {y1:.1f}")
            return d
        self._emit(make, col, width, self.t.get(fill, fill) if fill else None)
        return self

    def line(self, x0, y0, x1, y1, **k):
        return self.poly([(x0, y0), (x1, y1)], **k)

    def rect(self, x, y, w, h, **k):
        return self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, **k)

    def curve(self, pts, fill=None, stroke="ink", width=3.2, amp=1.1):
        """Smooth line through points (Catmull-Rom)."""
        col = self.t.get(stroke, stroke) if stroke else None

        def make(jit):
            P = [(x + jit(i, amp)[0], y + jit(i, amp)[1]) for i, (x, y) in enumerate(pts)]
            d = f"M{P[0][0]:.1f} {P[0][1]:.1f}"
            for i in range(len(P) - 1):
                p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
                d += (f"C{p1[0] + (p2[0] - p0[0]) / 6:.1f} {p1[1] + (p2[1] - p0[1]) / 6:.1f} "
                      f"{p2[0] - (p3[0] - p1[0]) / 6:.1f} {p2[1] - (p3[1] - p1[1]) / 6:.1f} "
                      f"{p2[0]:.1f} {p2[1]:.1f}")
            return d
        self._emit(make, col, width, self.t.get(fill, fill) if fill else None)
        return self

    def oval(self, cx, cy, rx, ry, over=.35, **k):
        """Ellipse drawn like a person does: the ends overshoot a little."""
        n = 10
        pts = [(cx + rx * (1 + .03 * i / n) * math.cos(-1.9 + i * 2 * math.pi / n),
                cy + ry * (1 + .03 * i / n) * math.sin(-1.9 + i * 2 * math.pi / n))
               for i in range(n + 1)]
        if over:
            a = -1.9 + over
            pts.append((cx + rx * 1.05 * math.cos(a), cy + ry * 1.05 * math.sin(a)))
        return self.curve(pts, amp=min(1.1, min(rx, ry) / 9), **k)

    def out(self):
        style = f"animation:{self.move};" if self.move else ""
        style += f"transform-origin:{self.origin};" if self.origin else ""
        style += f"transform:{self.rest};" if self.rest else ""
        inner = "".join(f'<g class="f f{i}">{"".join(fr)}</g>' for i, fr in enumerate(self.frames))
        return f'<g style="{style}">{inner}</g>' if style else f"<g>{inner}</g>"


CSS = """
text{font-family:Mansalva,'Segoe Print','Bradley Hand',cursive}
path{fill:none;stroke-linecap:round;stroke-linejoin:round}
.f1,.f2{opacity:0}
.f{animation:boil .84s step-end infinite}.f1{animation-delay:-.56s}.f2{animation-delay:-.28s}
@keyframes boil{0%{opacity:1}33.33%{opacity:0}100%{opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg(w, h, label, body, css=""):
    data = base64.b64encode(FONT.read_bytes()).decode()
    face = f"@font-face{{font-family:Mansalva;src:url(data:font/woff2;base64,{data}) format('woff2')}}"
    # fills are set as attributes, so the default must not override them
    rules = (CSS + css).replace("path{fill:none;", "path:not([fill]){fill:none}path{")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
            f"<style>{face}{rules}</style>{body}</svg>\n")

# ---------------------------------------------------------------- shared props


def phone(L, x, y, w=58, h=104, fill="tint"):
    L.rect(x, y, w, h, fill=fill).line(x + w * .38, y + 9, x + w * .62, y + 9, width=2.4)


def paper_plane(L, x, y):
    L.poly([(x, y), (x + 50, y - 20), (x + 24, y + 18)], close=True, fill="mark")
    L.line(x + 50, y - 20, x + 15, y + 6, width=2.4)


def printer(L, x, y):
    L.rect(x, y, 150, 62, fill="tint")
    L.poly([(x + 28, y), (x + 34, y - 34), (x + 116, y - 34), (x + 122, y)])
    L.line(x + 24, y + 40, x + 126, y + 40)
    L.oval(x + 132, y + 16, 4, 4, over=0, stroke="red")


def bars(t, seed, x, base, n, pitch, heights, colors=("ink",)):
    out = []
    for i in range(n):
        h = heights[i % len(heights)]
        L = Layer(t, seed + i, f"bar{i % 4} {1.1 + (i % 3) * .25:.2f}s ease-in-out infinite alternate",
                  f"{x + i * pitch}px {base}px")
        L.line(x + i * pitch, base, x + i * pitch, base - h, stroke=colors[i % len(colors)], width=7)
        out.append(L.out())
    return "".join(out)


BARS_CSS = "".join(f"@keyframes bar{i}{{from{{transform:scaleY({a})}}to{{transform:scaleY({b})}}}}"
                   for i, (a, b) in enumerate([(.35, 1), (1, .45), (.55, 1.1), (.9, .3)]))

# ---------------------------------------------------------------- opening scene


def hero(t):
    H = 640
    rules = "".join(f'<line x1="0" x2="{W}" y1="{y}" y2="{y}" stroke="{t["rule"]}" stroke-width="1.5"/>'
                    for y in range(60, H, 44))
    sheet = (f'<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath><g clip-path="url(#c)">'
             f'<rect width="{W}" height="{H}" fill="{t["sheet"]}"/>{rules}'
             f'<line x1="58" x2="58" y1="0" y2="{H}" stroke="{t["red"]}" stroke-opacity=".45" stroke-width="2"/>')
    hi = "hi, I’m "
    x0, size = 88, 88
    nx = x0 + text_width(hi, size)
    nw = text_width("Lakshay", size)
    swipe = (f'<path d="M{nx - 6:.0f} 116C{nx + nw * .3:.0f} 108 {nx + nw * .7:.0f} 122 {nx + nw + 10:.0f} 112" '
             f'stroke="{t["mark"]}" stroke-width="30" stroke-dasharray="700" '
             f'style="animation:swipe 1s .5s both ease-out"/>')
    words = (text(x0, 128, size, hi + "Lakshay", t["ink"])
             + text(x0, 186, 33, "CSE student in India, graduating in 2028.", t["ink"])
             + text(x0, 230, 33, "I like making devices talk to each other.", t["ink"]))
    S = Layer(t, 11)
    S.curve([(30, 566), (220, 562), (430, 568), (620, 563), (812, 566)])            # desk
    S.rect(330, 336, 236, 158, fill="tint")                                         # monitor
    S.poly([(425, 494), (418, 560)]).poly([(471, 494), (478, 560)]).line(392, 562, 506, 562)
    phone(S, 128, 454)
    for i, (a, b) in enumerate([(142, 478), (162, 478), (142, 500)]):               # QR corners
        S.rect(a, b, 12, 12, width=2.6)
    S.line(164, 502, 172, 510, width=2.6).line(142, 530, 172, 530, width=2.6)
    printer(S, 640, 500)
    S.poly([(236, 520), (240, 562), (282, 562), (286, 520)], close=True, fill="mark")  # mug
    S.curve([(286, 528), (304, 530), (302, 550), (284, 552)])
    steam = Layer(t, 12, "steam 3.2s ease-in-out infinite")
    steam.curve([(252, 506), (246, 494), (256, 484), (250, 470)], stroke="soft", width=2.6)
    steam.curve([(270, 506), (276, 494), (266, 482), (272, 468)], stroke="soft", width=2.6)
    sheet_out = Layer(t, 13, "feed 7s ease-in-out infinite")
    sheet_out.rect(678, 540, 74, 44, fill="sheet", width=2.8)
    sheet_out.line(690, 556, 738, 556, width=2.2).line(690, 568, 724, 568, width=2.2)
    plane = Layer(t, 14, "fly 7s linear infinite", "0 0", "translate(330px,296px)")
    paper_plane(plane, 0, 0)
    notes = Layer(t, 15)
    notes.curve([(604, 330), (590, 322), (578, 336), (572, 350)], stroke="red", width=2.6)
    notes.poly([(583, 344), (571, 352), (570, 338)], stroke="red", width=2.6)
    body = (sheet + swipe + words + S.out() + steam.out()
            + bars(t, 40, 358, 474, 10, 20, [62, 96, 74, 112, 58, 88], ("ink", "ink", "red"))
            + sheet_out.out() + plane.out() + notes.out()
            + text(610, 326, 27, "I built this", t["red"])
            + text(610, 356, 27, "and I work on that", t["red"])
            + text(610, 386, 27, "printer app too", t["red"]) + "</g>")
    css = BARS_CSS + """
@keyframes swipe{from{stroke-dashoffset:700}to{stroke-dashoffset:0}}
@keyframes steam{0%{transform:translateY(8px);opacity:0}40%{opacity:1}100%{transform:translateY(-14px);opacity:0}}
@keyframes fly{0%{transform:translate(150px,446px) scale(.3);opacity:0}6%{opacity:1}
18%{transform:translate(200px,372px) rotate(-14deg)}34%{transform:translate(330px,296px) rotate(-4deg)}
50%{transform:translate(480px,290px) rotate(14deg)}64%{transform:translate(600px,398px) rotate(34deg)}
72%{transform:translate(690px,470px) rotate(48deg) scale(.4);opacity:1}75%,100%{transform:translate(700px,476px) scale(.2);opacity:0}}
@keyframes feed{0%,74%{transform:translateY(-34px);opacity:0}76%{opacity:1}92%{transform:none;opacity:1}100%{transform:none;opacity:0}}
"""
    return svg(W, H, "Hi, I’m Lakshay. CSE student in India, graduating in 2028. I like making devices talk "
               "to each other. A sketch of a desk: a phone sends a paper plane over a music visualizer to a printer.",
               body, css)

# ---------------------------------------------------------------- project doodles (300 x 210 box)


def d_elsewhere(t):
    S = Layer(t, 101)
    S.rect(12, 34, 172, 116, fill="tint").line(12, 58, 184, 58)
    for x in (24, 36, 48):
        S.oval(x, 46, 3, 3, over=0, width=2.4)
    S.poly([(2, 166), (12, 150), (184, 150), (196, 166)], close=True)
    S.line(30, 80, 100, 80, width=2.6).line(30, 98, 120, 98, width=2.6)
    phone(S, 226, 62, 60, 106)
    tab = Layer(t, 102, "hop 5s ease-in-out infinite", rest="translate(126px,106px)")
    tab.rect(0, 0, 38, 28, fill="mark").line(8, 11, 28, 11, width=2.4)
    return S.out() + tab.out(), """@keyframes hop{0%,16%{transform:translate(126px,106px)}
32%{transform:translate(182px,16px) rotate(8deg)}48%,66%{transform:translate(237px,100px)}
82%{transform:translate(182px,16px) rotate(-8deg)}98%,100%{transform:translate(126px,106px)}}"""


def d_cloud_printing(t):
    S = Layer(t, 111)
    phone(S, 8, 74, 60, 106)
    for a, b in ((22, 98), (42, 98), (22, 118)):
        S.rect(a, b, 12, 12, width=2.6)
    S.line(43, 120, 52, 128, width=2.6)
    printer(S, 138, 104)
    p = Layer(t, 112, "send 4.5s linear infinite", rest="translate(92px,34px)")
    paper_plane(p, 0, 0)
    o = Layer(t, 113, "feed 4.5s ease-in-out infinite")
    o.rect(176, 146, 74, 48, fill="tint", width=2.8)
    o.line(188, 162, 236, 162, width=2.2).line(188, 176, 222, 176, width=2.2)
    return S.out() + o.out() + p.out(), """@keyframes send{0%{transform:translate(40px,80px) scale(.3);opacity:0}
8%{opacity:1}30%{transform:translate(92px,34px) rotate(-6deg)}52%{transform:translate(162px,36px) rotate(22deg)}
64%{transform:translate(206px,68px) rotate(50deg) scale(.4);opacity:1}68%,100%{transform:translate(208px,72px) scale(.2);opacity:0}}
@keyframes feed{0%,66%{transform:translateY(-34px);opacity:0}70%{opacity:1}90%{transform:none;opacity:1}100%{opacity:0}}"""


def d_aura_releases(t):
    S = Layer(t, 121)
    S.rect(20, 26, 240, 138, fill="tint")
    S.line(120, 164, 114, 190).line(160, 164, 166, 190).line(88, 192, 192, 192)
    n = Layer(t, 122, "note 3.4s ease-in-out infinite")
    n.oval(262, 40, 8, 6, over=0, fill="red", stroke="red").line(270, 39, 270, 8, stroke="red")
    n.curve([(270, 8), (280, 14), (286, 24)], stroke="red")
    return (S.out() + bars(t, 130, 44, 148, 10, 21, [50, 84, 62, 98, 44, 76], ("ink", "red", "ink")) + n.out(),
            BARS_CSS + "@keyframes note{0%{transform:translate(-6px,12px) rotate(-8deg);opacity:0}"
            "35%{opacity:1}100%{transform:translate(6px,-6px) rotate(10deg);opacity:0}}")


def d_ziptap(t):
    S = Layer(t, 131)
    S.poly([(20, 74), (260, 74), (232, 186), (48, 186)], close=True, fill="tint")
    S.curve([(76, 74), (88, 26), (140, 12), (192, 26), (204, 74)])
    S.rect(82, 98, 116, 62, fill="mark", stroke=None)
    for x, w in ((92, 6), (103, 3), (112, 8), (125, 3), (134, 5), (146, 3), (154, 8), (168, 4), (178, 6), (188, 3)):
        S.line(x, 104, x, 154, width=w)
    b = Layer(t, 132, "scan 2.6s ease-in-out infinite alternate")
    b.line(72, 102, 208, 102, stroke="red", width=4)
    return S.out() + b.out(), "@keyframes scan{from{transform:none}to{transform:translateY(54px)}}"


def d_shorts_studio(t):
    out = []
    for i in range(4):
        L = Layer(t, 141 + i, f"queue 8s {-2 * i}s linear infinite", rest=f"translateX({i * 52}px)")
        L.rect(4, 40, 52, 124, fill=("mark", "tint", "tint", "mark")[i])
        L.poly([(20, 88), (20, 116), (42, 102)], close=True, fill="red" if i in (0, 3) else None,
               stroke="red" if i in (0, 3) else "ink")
        L.line(14, 148, 44, 148, width=2.4)
        out.append(L.out())
    S = Layer(t, 149)
    S.line(4, 184, 284, 184).line(284, 184, 270, 175).line(284, 184, 270, 193)
    return "".join(out) + S.out(), """@keyframes queue{0%{transform:translateX(-10px);opacity:0}
14%{opacity:1}82%{opacity:1}100%{transform:translateX(236px);opacity:0}}"""


def d_aura(t):
    S = Layer(t, 151)
    S.rect(100, 14, 84, 58, fill="mark").rect(6, 126, 84, 58, fill="tint").rect(196, 126, 84, 58, fill="tint")
    S.line(116, 74, 62, 122).line(170, 74, 224, 122).line(92, 156, 192, 156)
    S.oval(128, 40, 4, 5, over=0).oval(156, 40, 4, 5, over=0).curve([(128, 54), (142, 60), (156, 54)])
    S.poly([(20, 170), (38, 156), (52, 162), (76, 140)], stroke="red")
    for y in (142, 154, 166):
        S.line(212, y, 246, y, width=2.4)
    S.poly([(252, 156), (258, 164), (270, 146)], stroke="red")
    p = Layer(t, 152, "packet 5s ease-in-out infinite", rest="translate(62px,122px)")
    p.oval(0, 0, 7, 7, over=0, fill="red", stroke="red")
    return S.out() + p.out(), """@keyframes packet{0%,5%{transform:translate(116px,76px)}
30%,36%{transform:translate(62px,122px)}37%{transform:translate(94px,156px)}62%,66%{transform:translate(192px,156px)}
67%{transform:translate(224px,122px)}95%,100%{transform:translate(170px,76px)}}"""


PROJECTS = [
    ("elsewhere", "Elsewhere", d_elsewhere,
     "A browser workspace for Windows with an Android companion. Still experimental."),
    ("cloud-printing", "Cloud Printing", d_cloud_printing,
     "Send a PDF or photo from your phone to a PC and print it. Based on Bernhard Mayr’s printer.party."),
    ("aura-releases", "AURA Wallpapers", d_aura_releases,
     "A Windows visualizer that moves with your music. Synced lyrics when they’re available."),
    ("ziptap", "ZipTap", d_ziptap,
     "Scan-and-pay shopping, as a prototype. No real payments go through it."),
    ("shorts-studio", "Shorts Studio", d_shorts_studio,
     "Queues short videos, catches duplicates, schedules YouTube jobs. Experimental."),
    ("aura", "Aura Platform", d_aura,
     "Backend experiments: an AI assistant, credit scoring and GST reconciliation."),
]


def project(t, i, name, draw, desc):
    H = 236
    art, css = draw(t)
    flip = i % 2 == 1
    ax, tx = (536, 14) if flip else (14, 356)
    lines = wrap(desc, 29, 462)
    tw = text_width(name, 54)
    u = Layer(t, 200 + i)
    u.curve([(tx + 2, 84), (tx + tw * .35, 80), (tx + tw * .7, 86), (tx + tw + 6, 80)], stroke="mark", width=6)
    body = (f'<g transform="translate({ax} 12)">{art}</g>' + u.out() + text(tx, 70, 54, name, t["ink"])
            + "".join(text(tx, 128 + k * 38, 29, l, t["soft"]) for k, l in enumerate(lines)))
    return svg(W, H, f"{name}: {desc}", body, css)

# ---------------------------------------------------------------- contact buttons (each 270 wide)


def i_linkedin(t):
    S = Layer(t, 501)  # two people, connected
    S.oval(18, 22, 9, 9, fill="mark").curve([(2, 56), (6, 38), (18, 34), (30, 38), (34, 56)])
    S.oval(62, 22, 9, 9, fill="mark").curve([(46, 56), (50, 38), (62, 34), (74, 38), (78, 56)])
    d = Layer(t, 502, "chat 1.8s ease-in-out infinite alternate")
    d.oval(32, 22, 2.5, 2.5, over=0, stroke="red")
    return S.out() + d.out(), "@keyframes chat{to{transform:translateX(16px)}}"


def i_email(t):
    S = Layer(t, 511, "nudge 2.4s ease-in-out infinite", "40px 34px")
    S.rect(4, 10, 72, 48, fill="mark").poly([(4, 10), (40, 38), (76, 10)])
    return S.out(), ("@keyframes nudge{0%,60%,100%{transform:none}70%{transform:rotate(-6deg)}"
                     "80%{transform:rotate(5deg)}90%{transform:rotate(-3deg)}}")


def i_leetcode(t):
    S = Layer(t, 521)  # code brackets around a tick
    S.poly([(20, 14), (3, 34), (20, 54)]).poly([(60, 14), (77, 34), (60, 54)])
    k = Layer(t, 522, "tick 2.6s ease-in-out infinite", "40px 36px")
    k.poly([(28, 36), (37, 46), (54, 22)], stroke="red", width=4.5)
    return S.out() + k.out(), "@keyframes tick{0%,100%{transform:scale(.8)}40%{transform:scale(1.12)}}"


CONTACTS = [("linkedin", "LinkedIn", i_linkedin), ("email", "Email me", i_email),
            ("leetcode", "LeetCode", i_leetcode)]


def contact(t, i, name, draw):
    icon, css = draw(t)
    box = Layer(t, 530 + i)
    box.rect(8, 8, 252, 88, fill="tint")
    return svg(270, 108, name, box.out() + f'<g transform="translate(26 18)">{icon}</g>'
               + text(117, 62, 30, name, t["ink"]), css)

# ---------------------------------------------------------------- numbers


def graphql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-builder"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_days(token, today):
    created = graphql("query($u:String!){user(login:$u){createdAt}}", {"u": USER}, token)
    year = int(created["user"]["createdAt"][:4])
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    days = {}
    for y in range(year, today.year + 1):
        data = graphql(q, {"u": USER, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"}, token)
        for week in data["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
    return {d: c for d, c in days.items() if d <= today}


def fetch_leetcode():
    """Solved-problem count, or None if LeetCode can't be reached."""
    try:
        req = urllib.request.Request(
            "https://leetcode.com/graphql",
            data=json.dumps({
                "query": "query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}}",
                "variables": {"u": LEETCODE_USER}}).encode(),
            headers={"Content-Type": "application/json", "Referer": "https://leetcode.com",
                     "User-Agent": "Mozilla/5.0 profile-builder"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            nums = json.load(resp)["data"]["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]
        return next(n["count"] for n in nums if n["difficulty"] == "All")
    except Exception as exc:  # noqa: BLE001 - optional stat
        print(f"LeetCode skipped: {exc}", file=sys.stderr)
        return None


def compute(days, today):
    total = sum(days.values())
    longest, run = 0, 0
    for d in sorted(days):
        run = run + 1 if days[d] > 0 else 0
        longest = max(longest, run)
    d = today if days.get(today, 0) > 0 else today - dt.timedelta(days=1)
    current = 0
    while days.get(d, 0) > 0:
        current += 1
        d -= dt.timedelta(days=1)
    active = [d for d, c in days.items() if c > 0]
    return {"total": total, "current": current, "longest": longest,
            "first": min(active) if active else None}


def numbers(t, stats, leetcode):
    since = stats["first"].year if stats["first"] else dt.date.today().year
    items = [(f"{stats['total']:,}", "contributions", f"since {since}"),
             (str(stats["current"]), "day streak", f"(best: {stats['longest']})")]
    if leetcode is not None:
        items.append((f"{leetcode:,}", "LeetCode", "problems solved"))
    col, body = W / len(items), ""
    for i, (n, a, b) in enumerate(items):
        cx = col * (i + .5)
        w = text_width(n, 76)
        ring = Layer(t, 300 + i)
        ring.oval(cx, 66, w / 2 + 34, 50, stroke="red", width=3.4)
        mid = 'text-anchor="middle"'
        body += (ring.out() + text(cx, 92, 76, n, t["ink"], mid)
                 + text(cx, 158, 30, a, t["ink"], mid) + text(cx, 192, 26, b, t["soft"], mid))
    label = "; ".join(" ".join(i) for i in items)
    return svg(W, 210, label, body)


def footer(t):
    s = "Dum spiro, spero."
    w = text_width(s, 48)
    u = Layer(t, 400)
    x = (W - w) / 2
    u.curve([(x, 74), (x + w * .5, 68), (x + w, 73), (x + w * .6, 80), (x + w * .2, 82), (x + w * .75, 88)],
            stroke="mark", width=4)
    mid = 'text-anchor="middle"'
    return svg(W, 140, "Dum spiro, spero. While I breathe, I hope.",
               u.out() + text(W / 2, 58, 48, s, t["ink"], mid)
               + text(W / 2, 124, 27, "while I breathe, I hope", t["soft"], mid))

# ---------------------------------------------------------------- main


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")
        print(f"wrote {path}")


def main(argv):
    today = dt.datetime.now(IST).date()
    sample = "--sample" in argv
    if sample:
        stats, leetcode = {"total": 1234, "current": 5, "longest": 9, "first": dt.date(2022, 5, 2)}, 100
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print("GITHUB_TOKEN is not set (use --sample for an offline preview)", file=sys.stderr)
            return 1
        stats, leetcode = compute(fetch_days(token, today), today), fetch_leetcode()
    for mode, t in THEMES.items():
        write(ASSETS / f"hero-{mode}.svg", hero(t))
        write(ASSETS / f"footer-{mode}.svg", footer(t))
        for i, (slug, name, draw) in enumerate(CONTACTS):
            write(ASSETS / "contact" / f"{slug}-{mode}.svg", contact(t, i, name, draw))
        for i, (slug, name, draw, desc) in enumerate(PROJECTS):
            write(ASSETS / "projects" / f"{slug}-{mode}.svg", project(t, i, name, draw, desc))
        write((Path("/tmp") if sample else ASSETS) / f"numbers-{mode}.svg", numbers(t, stats, leetcode))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
