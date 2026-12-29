"""Generate the profile README's SVG assets (light and dark).

    python scripts/build_profile.py            # needs GITHUB_TOKEN for activity data
    python scripts/build_profile.py --sample   # offline preview with made-up activity

Static pieces (header, project cards, toolbox, footer) are deterministic, so
re-running only changes files when the content or the activity data changes.
Requires: fonttools, brotli.
"""
import base64
import datetime as dt
import json
import os
import random
import sys
import textwrap
import urllib.request
from functools import lru_cache
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
USER = os.environ.get("PROFILE_USER", "lk64665")
LEETCODE_USER = os.environ.get("LEETCODE_USER", "Lakshay_bansal087")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# ---------------------------------------------------------------- content

TICKER = [
    "exploring browser experiences and device sync",
    "strengthening C++ and data structures",
    "shipping small, useful tools",
]

PROJECTS = [
    ("elsewhere", "Elsewhere", "Windows · Android",
     "Experimental local-first browser workspace for Windows, with an Android companion app."),
    ("cloud-printing", "Cloud Printing", "Web · Windows",
     "Pair your phone by QR, send a PDF or image, preview it, then download or print via an optional Windows receiver."),
    ("aura-releases", "AURA Wallpapers", "Windows",
     "Music visualizer for the desktop with synchronized lyrics when available. Installers and updates ship here."),
    ("ziptap", "ZipTap", "React Native · Expo",
     "Scan-and-pay shopping prototype (VeloCart branding). Payments and sign-in are prototype flows only."),
    ("shorts-studio", "Shorts Studio", "Automation",
     "Experimental short-form video pipeline: private queue, duplicate detection and scheduled YouTube jobs."),
    ("aura", "Aura Platform", "Backend",
     "Experimental services for AI assistance, credit scoring and GST reconciliation. Separate from AURA Wallpapers."),
]

TOOLBOX = [
    ("Languages", ["C++", "Python", "TypeScript", "JavaScript", "C#", "HTML & CSS"]),
    ("Frameworks", ["React", "React Native", "Expo", "WPF"]),
    ("Platforms & tools", ["Firebase", "Docker", "Vercel", "Git", "Postman"]),
]

# ---------------------------------------------------------------- theme

THEMES = {
    "dark": dict(ink="#e6edf3", muted="#8b949e", faint="#30363d", panel="#161b22",
                 accent="#d9a066", empty="#21262d"),
    "light": dict(ink="#1f2328", muted="#656d76", faint="#d0d7de", panel="#f6f8fa",
                  accent="#b05f2a", empty="#ebeef1"),
}

FONT_FILES = {
    "serif": ("Instrument Serif", "normal", "serif.woff2"),
    "serif-italic": ("Instrument Serif", "italic", "serif-italic.woff2"),
    "sans": ("Inter", "normal", "sans.woff2"),
    "sans-medium": ("Inter Medium", "normal", "sans-medium.woff2"),
    "mono": ("IBM Plex Mono", "normal", "mono.woff2"),
}

W = 840  # matches GitHub's README column


@lru_cache(None)
def _font(key):
    return TTFont(FONTS / FONT_FILES[key][2])


def text_width(text, key, size):
    f = _font(key)
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    upm = f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text) * size / upm


def wrap(text, key, size, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, key, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def font_css(keys):
    out = []
    for k in keys:
        family, style, file = FONT_FILES[k]
        data = base64.b64encode((FONTS / file).read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{family}';font-style:{style};"
                   f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(out)


BASE_CSS = """
text{font-kerning:normal}
.serif{font-family:'Instrument Serif',Georgia,serif}
.italic{font-family:'Instrument Serif',Georgia,serif;font-style:italic}
.sans{font-family:Inter,-apple-system,'Segoe UI',sans-serif}
.med{font-family:'Inter Medium',Inter,-apple-system,'Segoe UI',sans-serif}
.mono{font-family:'IBM Plex Mono',ui-monospace,monospace;letter-spacing:.06em}
.a{transform-box:fill-box;animation-fill-mode:both;animation-timing-function:cubic-bezier(.2,.7,.2,1)}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
@keyframes fade{from{opacity:0}}
@keyframes draw{from{transform:scaleX(0)}}
@keyframes pop{from{opacity:0;transform:scale(.4)}}
@media (prefers-reduced-motion:reduce){.a,.a *{animation:none!important}.rm-hide{opacity:0}}
"""


def svg(width, height, label, fonts, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
            f"<title>{escape(label)}</title>"
            f"<style>{font_css(fonts)}{BASE_CSS}{css}</style>{body}</svg>\n")


def anim(name, dur, delay=0.0):
    return f'style="animation:{name} {dur}s {delay:.2f}s both cubic-bezier(.2,.7,.2,1)"'

# ---------------------------------------------------------------- pieces


def header(t):
    first, last = "Lakshay", "Bansal"
    size = 84
    gap = text_width(" ", "serif", size)
    x2 = 0 + text_width(first, "serif", size) + gap
    ticker = []
    for i, phrase in enumerate(TICKER):
        cls = "a" if i == 0 else "a rm-hide"
        ticker.append(
            f'<text class="{cls} mono tk" x="22" y="244" font-size="13" fill="{t["muted"]}" '
            f'style="animation:cycle 12s {1.8 + 4 * i:.1f}s infinite both">{escape(phrase)}</text>')
    css = """
@keyframes cycle{0%{opacity:0;transform:translateY(6px)}5%,28%{opacity:1;transform:none}
33%,100%{opacity:0;transform:translateY(-6px)}}
@keyframes pulse{50%{opacity:.25}}
"""
    body = f"""
<text class="a mono" x="0" y="34" font-size="12" fill="{t['muted']}" {anim('fade', .8)}>B.TECH COMPUTER SCIENCE · INDIA · CLASS OF 2028</text>
<text class="a serif" x="-3" y="132" font-size="{size}" fill="{t['ink']}" {anim('rise', 1.0, .15)}>{first}</text>
<text class="a italic" x="{x2 - 3:.1f}" y="132" font-size="{size}" fill="{t['accent']}" {anim('rise', 1.0, .35)}>{last}</text>
<rect class="a" x="0" y="162" width="{W}" height="1" fill="{t['faint']}" style="transform-origin:left;animation:draw 1.4s .6s both cubic-bezier(.6,0,.2,1)"/>
<text class="a sans" x="0" y="204" font-size="21" fill="{t['ink']}" {anim('rise', .9, 1.0)}>I build practical software across desktop, mobile and the web.</text>
<circle class="a" cx="5" cy="239.5" r="3.5" fill="{t['accent']}" style="animation:fade .6s 1.5s both, pulse 2.4s 2.1s infinite ease-in-out"/>
{''.join(ticker)}"""
    return svg(W, 262, "Lakshay Bansal — B.Tech Computer Science, India, class of 2028. "
               "I build practical software across desktop, mobile and the web.",
               ["serif", "serif-italic", "sans", "mono"], css, body)


def card(t, index, name, tag, desc):
    cw, ch = 410, 200
    lines = wrap(desc, "sans", 15, cw - 56)[:3]
    desc_svg = "".join(
        f'<text class="sans" x="28" y="{112 + i * 22}" font-size="15" fill="{t["muted"]}">{escape(l)}</text>'
        for i, l in enumerate(lines))
    tag_w = text_width(tag.upper(), "mono", 11) + 11 * 0.06 * len(tag)
    body = f"""
<g class="a" {anim('rise', .8, .1)}>
<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="10" fill="{t['panel']}" stroke="{t['faint']}"/>
<text class="mono" x="28" y="40" font-size="11" fill="{t['accent']}">{index:02d}</text>
<text class="mono" x="{cw - 28 - tag_w:.1f}" y="40" font-size="11" fill="{t['muted']}">{escape(tag.upper())}</text>
<text class="serif" x="27" y="82" font-size="34" fill="{t['ink']}">{escape(name)}</text>
{desc_svg}
<text class="mono" x="{cw - 28}" y="{ch - 24}" font-size="13" fill="{t['muted']}" text-anchor="end">↗</text>
</g>"""
    return svg(cw, ch, f"{name} ({tag}): {desc}", ["serif", "sans", "mono"], "", body)


def toolbox(t):
    colw = W / len(TOOLBOX)
    parts = []
    for c, (label, items) in enumerate(TOOLBOX):
        x = c * colw
        parts.append(f'<text class="a mono" x="{x}" y="16" font-size="11" fill="{t["accent"]}" '
                     f'{anim("fade", .6, c * .12)}>{escape(label.upper())}</text>')
        for i, item in enumerate(items):
            parts.append(f'<text class="a sans" x="{x}" y="{52 + i * 27}" font-size="17" fill="{t["ink"]}" '
                         f'{anim("rise", .7, .2 + c * .12 + i * .05)}>{escape(item)}</text>')
    rows = max(len(i) for _, i in TOOLBOX)
    h = 52 + (rows - 1) * 27 + 14
    label = "; ".join(f"{l}: {', '.join(i)}" for l, i in TOOLBOX)
    return svg(W, h, label, ["sans", "mono"], "", "".join(parts))


def footer(t):
    body = f"""
<rect class="a" x="0" y="44" width="300" height="1" fill="{t['faint']}" style="transform-origin:right;animation:draw 1.4s .2s both cubic-bezier(.6,0,.2,1)"/>
<rect class="a" x="{W - 300}" y="44" width="300" height="1" fill="{t['faint']}" style="transform-origin:left;animation:draw 1.4s .2s both cubic-bezier(.6,0,.2,1)"/>
<text class="a italic" x="{W / 2}" y="54" font-size="30" fill="{t['ink']}" text-anchor="middle" {anim('fade', 1.2, .5)}>Dum spiro, spero.</text>
<text class="a mono" x="{W / 2}" y="86" font-size="11" fill="{t['muted']}" text-anchor="middle" {anim('fade', 1.2, .9)}>WHILE I BREATHE, I HOPE</text>"""
    return svg(W, 100, "Dum spiro, spero. While I breathe, I hope.", ["serif-italic", "mono"], "", body)

# ---------------------------------------------------------------- activity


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


def levels(counts):
    """Map counts to 0-4 like GitHub's calendar (quartiles of non-zero days)."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return [0] * len(counts)
    q = [nz[int(len(nz) * f) - 1 if int(len(nz) * f) else 0] for f in (.25, .5, .75)]
    return [0 if c == 0 else 1 + sum(c > x for x in q) for c in counts]


def activity(t, days, today, leetcode):
    stats = compute(days, today)
    week_start = today - dt.timedelta(days=(today.weekday() + 1) % 7)  # Sunday
    start = week_start - dt.timedelta(weeks=52)
    cells = [(start + dt.timedelta(days=i)) for i in range((today - start).days + 1)]
    lv = levels([days.get(d, 0) for d in cells])
    pitch, size, top = W / 53, 12, 46
    opac = {1: .3, 2: .5, 3: .75, 4: 1}
    rects, months = [], []
    last_month = None
    for i, d in enumerate(cells):
        col, row = divmod(i, 7)
        x, y = col * pitch, top + row * pitch
        fill = t["empty"] if lv[i] == 0 else t["accent"]
        op = "" if lv[i] == 0 else f' fill-opacity="{opac[lv[i]]}"'
        delay = .25 + (col + row) * .018
        rects.append(f'<rect class="a" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2.5" '
                     f'fill="{fill}"{op} style="animation:pop .5s {delay:.2f}s both cubic-bezier(.2,.7,.2,1)"/>')
        if row == 0 and d.month != last_month and col < 51:
            last_month = d.month
            if col == 0 and (d + dt.timedelta(days=21)).month != d.month:
                continue  # partial first month: label would collide with the next
            months.append(f'<text class="mono" x="{x:.1f}" y="{top - 10}" font-size="10" '
                          f'fill="{t["muted"]}">{d.strftime("%b").upper()}</text>')
    grid_bottom = top + 7 * pitch
    since = stats["first"].year if stats["first"] else today.year
    cols = [
        (f"{stats['total']:,}", f"CONTRIBUTIONS SINCE {since}"),
        (str(stats["current"]), "DAY CURRENT STREAK"),
        (str(stats["longest"]), "DAY LONGEST STREAK"),
    ]
    if leetcode is not None:
        cols.append((f"{leetcode:,}", "LEETCODE PROBLEMS SOLVED"))
    colw = W / len(cols)
    sy = grid_bottom + 66
    nums = []
    for i, (n, label) in enumerate(cols):
        x = i * colw
        delay = 1.4 + i * .12
        nums.append(f'<text class="a serif" x="{x}" y="{sy}" font-size="46" fill="{t["ink"]}" '
                    f'{anim("rise", .9, delay)}>{n}</text>'
                    f'<text class="a mono" x="{x + 1}" y="{sy + 26}" font-size="10.5" fill="{t["muted"]}" '
                    f'{anim("fade", .9, delay + .15)}>{label}</text>')
    head = (f'<text class="mono" x="0" y="14" font-size="11" fill="{t["accent"]}">LAST 12 MONTHS</text>'
            f'<text class="mono" x="{W}" y="14" font-size="11" fill="{t["muted"]}" text-anchor="end">'
            f'UPDATED {today.strftime("%-d %b %Y").upper()}</text>')
    h = sy + 40
    label = (f"{stats['total']:,} contributions since {since}; current streak {stats['current']} days; "
             f"longest streak {stats['longest']} days"
             + (f"; {leetcode:,} LeetCode problems solved" if leetcode is not None else ""))
    return svg(W, int(h), label, ["serif", "mono"], "", head + "".join(months) + "".join(rects) + "".join(nums))


def sample_days(today):
    rng = random.Random(7)
    return {today - dt.timedelta(days=i): (0 if rng.random() < .45 else rng.randint(1, 14))
            for i in range(800)}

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
        days, leetcode = sample_days(today), 214
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print("GITHUB_TOKEN is not set (use --sample for an offline preview)", file=sys.stderr)
            return 1
        days, leetcode = fetch_days(token, today), fetch_leetcode()
    for mode, t in THEMES.items():
        write(ASSETS / f"header-{mode}.svg", header(t))
        write(ASSETS / f"toolbox-{mode}.svg", toolbox(t))
        write(ASSETS / f"footer-{mode}.svg", footer(t))
        for i, (slug, name, tag, desc) in enumerate(PROJECTS, 1):
            write(ASSETS / "cards" / f"{slug}-{mode}.svg", card(t, i, name, tag, desc))
        if not sample:
            write(ASSETS / f"activity-{mode}.svg", activity(t, days, today, leetcode))
        else:
            write(Path("/tmp") / f"activity-{mode}.svg", activity(t, days, today, leetcode))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
