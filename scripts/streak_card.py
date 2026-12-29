"""Build assets/streak.svg from GitHub's contribution data.

Run in GitHub Actions with GITHUB_TOKEN set. Uses only the standard library.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

API = "https://api.github.com/graphql"
USER = os.environ.get("PROFILE_USER", "lk64665")


def graphql(query, variables, token):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "streak-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_days(token, today):
    created = graphql(
        "query($u:String!){user(login:$u){createdAt}}", {"u": USER}, token
    )["user"]["createdAt"]
    year = int(created[:4])
    days = {}
    query = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    while year <= today.year:
        data = graphql(
            query,
            {"u": USER, "f": f"{year}-01-01T00:00:00Z", "t": f"{year}-12-31T23:59:59Z"},
            token,
        )
        cal = data["user"]["contributionsCollection"]["contributionCalendar"]
        for week in cal["weeks"]:
            for d in week["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
        year += 1
    return {d: c for d, c in days.items() if d <= today}


def compute(days, today):
    """Return total, current streak and longest streak with their date ranges."""
    total = sum(days.values())
    longest = (0, None, None)
    run, start = 0, None
    for d in sorted(days):
        if days[d] > 0:
            if run == 0:
                start = d
            run += 1
            if run > longest[0]:
                longest = (run, start, d)
        else:
            run = 0
    # Current streak: a zero today doesn't break it yet.
    d = today if days.get(today, 0) > 0 else today - dt.timedelta(days=1)
    cur_end, cur = d, 0
    while days.get(d, 0) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    current = (cur, d + dt.timedelta(days=1) if cur else None, cur_end if cur else None)
    active = [d for d, c in days.items() if c > 0]
    first = min(active) if active else None
    return {"total": total, "first": first, "current": current, "longest": longest}


def fmt(d):
    return d.strftime("%b %-d, %Y") if d else ""


def span(s):
    n, a, b = s
    return f"{fmt(a)} - {fmt(b)}" if n else "No current streak"


def render(stats, today):
    cols = [
        (f"{stats['total']:,}", "Total Contributions", f"{fmt(stats['first'])} - Present"),
        (str(stats["current"][0]), "Current Streak", span(stats["current"])),
        (str(stats["longest"][0]), "Longest Streak", span(stats["longest"])),
    ]
    parts = []
    for i, (num, label, sub) in enumerate(cols):
        x = 82.5 + i * 165
        accent = "#58a6ff" if i == 1 else "#c9d1d9"
        parts.append(
            f'<text x="{x}" y="72" class="num" fill="{accent}">{num}</text>'
            f'<text x="{x}" y="104" class="lbl">{label}</text>'
            f'<text x="{x}" y="128" class="sub">{sub}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="165" viewBox="0 0 495 165" role="img" aria-label="GitHub contribution streak">
<style>
text{{font-family:-apple-system,'Segoe UI',Ubuntu,sans-serif;text-anchor:middle}}
.num{{font-size:28px;font-weight:700}}
.lbl{{font-size:14px;fill:#c9d1d9}}
.sub{{font-size:11px;fill:#8b949e}}
</style>
<rect width="495" height="165" rx="6" fill="#0d1117"/>
<line x1="165" y1="30" x2="165" y2="135" stroke="#30363d"/>
<line x1="330" y1="30" x2="330" y2="135" stroke="#30363d"/>
{''.join(parts)}
<text x="487" y="158" style="font-size:9px;fill:#484f58;text-anchor:end">Updated {fmt(today)}</text>
</svg>
"""


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    today = dt.datetime.now(ist).date()
    stats = compute(fetch_days(token, today), today)
    out = Path(__file__).resolve().parents[1] / "assets" / "streak.svg"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(stats, today), encoding="utf-8")
    print(f"total={stats['total']} current={stats['current'][0]} longest={stats['longest'][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
