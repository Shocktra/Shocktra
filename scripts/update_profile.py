"""Regenerate the profile SVGs and the "Recent Projects" list in README.md."""
import json
import os
import random
import re
import textwrap
import urllib.request
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path

USER = "Shocktra"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
MAX_PROJECTS = 6
HOMEWORK = re.compile(r"_HW\d+$", re.IGNORECASE)

# Used only when the repository has no description on GitHub.
DESCRIPTIONS = {
    "valorant-sens-finder": "🎯 Browser aim trainer that finds your best Valorant sensitivity with flick and tracking tests.",
    "market-ai-dashboard": "📊 Interactive dashboard for Borsa İstanbul and global markets.",
    "spotify-clustering-analysis": "🎵 Unsupervised learning (K-Means & PCA) to cluster songs by audio features.",
    "market-predictor-time-series": "📈 Stock price prediction using historical data and linear regression.",
    "sentiment-analysis-reviews": "🎭 Movie review sentiment classifier using TF-IDF and Naive Bayes.",
    "github-habits-analyzer": "🔍 React app to analyze GitHub activity and language distribution.",
    "personal-finance-dashboard": "💰 CSV parser and dashboard for personal finance analytics.",
}

SKILLS = [
    [("Python", "#3776ab"), ("Pandas", "#e70488"), ("scikit-learn", "#f7931e"),
     ("Java", "#ed8b00"), ("PostgreSQL", "#4169e1"), ("Git", "#f05032")],
    [("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("React", "#61dafb"),
     ("Node.js", "#5fa04e"), ("HTML5", "#e34f26"), ("CSS3", "#1572b6")],
]

ABOUT = [
    ("whoami", "2nd-year Computer Engineering student at IZTECH"),
    ("cat interests.txt", "Data Science, Machine Learning, intelligent web applications"),
    ("./connect.sh", "Let's connect! Links are right below."),
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes { name url description isArchived pushedAt primaryLanguage { name color } }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday } }
      }
    }
  }
}
"""

BG, BORDER, TEXT, MUTED, ACCENT = "#0d1117", "#30363d", "#e6edf3", "#8b949e", "#10b981"
LEVELS = ["#161b22", "#064e3b", "#047857", "#10b981", "#6ee7b7"]
FONT = "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif\""
WIDTH = 850


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]


def svg(height, label, style, body, width=WIDTH):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}" {FONT}>\n'
        f"<style>{style}\n"
        "@media (prefers-reduced-motion: reduce) { * { animation: none !important } .motion { display: none } }"
        "</style>\n"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>\n'
        f"{body}\n</svg>\n"
    )


def header_svg():
    # Fixed seed so the daily run does not produce a new diff every time.
    rng = random.Random(7)
    roles = ["Data Scientist", "Computer Engineering @ IZTECH", "Full-Stack Developer", "Always Learning"]
    clusters = [(560, 80, "#10b981"), (735, 95, "#38bdf8"), (640, 190, "#a78bfa")]
    body = [
        f'<text x="40" y="92" fill="{MUTED}" font-size="18">Hi there, I\'m</text>',
        f'<text x="40" y="138" fill="{TEXT}" font-size="40" font-weight="700">Rıfat Gürer Solak</text>',
    ]
    for i, role in enumerate(roles):
        body.append(
            f'<text class="role" x="40" y="178" fill="{ACCENT}" font-size="22" font-weight="600" '
            f'style="animation-delay:{i * 3}s">{role}</text>'
        )
    for cx, cy, color in clusters:
        body.append(f'<circle class="halo" cx="{cx}" cy="{cy}" r="48" fill="{color}"/>')
        for _ in range(20):
            x, y = rng.gauss(cx, 20), rng.gauss(cy, 16)
            dx, dy = rng.uniform(480, 815) - x, rng.uniform(30, 230) - y
            body.append(
                f'<circle class="point" cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" '
                f'style="--x:{dx:.1f}px;--y:{dy:.1f}px;--c:{color}"/>'
            )
    style = """
.role { opacity: 0; animation: role 12s infinite }
.role:nth-of-type(3) { opacity: 1 }
@keyframes role {
  0% { opacity: 0; transform: translateY(12px) } 4%, 21% { opacity: 1; transform: none }
  25%, 100% { opacity: 0; transform: translateY(-12px) }
}
.point { animation: cluster 12s ease-in-out infinite }
@keyframes cluster {
  0%, 10%, 100% { transform: translate(var(--x), var(--y)); fill: #6e7681 }
  40%, 85% { transform: none; fill: var(--c) }
}
.halo { opacity: .12; animation: halo 12s ease-in-out infinite }
@keyframes halo { 0%, 30%, 92%, 100% { opacity: 0 } 45%, 82% { opacity: .12 } 63% { opacity: .22 } }"""
    return svg(260, "Rıfat Gürer Solak: " + ", ".join(roles), style, "\n".join(body))


def longest_streak(counts):
    best = current = 0
    for count in counts:
        current = current + 1 if count else 0
        best = max(best, current)
    return best


def stats_svg(repos, calendar):
    counts = [d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]]
    tiles = [
        (calendar["totalContributions"], "contributions (1 year)"),
        (sum(1 for c in counts if c), "active days"),
        (longest_streak(counts), "longest streak (days)"),
        (len(repos), "public projects"),
    ]
    body = []
    for i, (value, label) in enumerate(tiles):
        x = 40 + i * 200
        body.append(
            f'<g class="rise" style="animation-delay:{i * 0.15:.2f}s">'
            f'<text x="{x}" y="66" fill="{ACCENT}" font-size="36" font-weight="700">{value}</text>'
            f'<text x="{x}" y="90" fill="{MUTED}" font-size="14">{label}</text></g>'
        )

    # Counted per repo: byte counts would be dominated by notebook outputs.
    languages = Counter()
    colors = {}
    for repo in repos:
        if repo["primaryLanguage"]:
            name = repo["primaryLanguage"]["name"]
            languages[name] += 1
            colors[name] = repo["primaryLanguage"]["color"] or MUTED
    top = languages.most_common(5)
    total = sum(count for _, count in top) or 1
    body.append(f'<text x="40" y="132" fill="{TEXT}" font-size="14" font-weight="600">Main language by project</text>')
    body.append('<clipPath id="bar"><rect x="40" y="144" width="770" height="12" rx="6"/></clipPath>')
    body.append('<g clip-path="url(#bar)"><g class="grow">')
    x = 40.0
    for name, count in top:
        width = 770 * count / total
        body.append(f'<rect x="{x:.1f}" y="144" width="{width:.1f}" height="12" fill="{colors[name]}"/>')
        x += width
    body.append("</g></g>")
    for i, (name, count) in enumerate(top):
        x = 46 + i * 160
        body.append(
            f'<circle cx="{x}" cy="180" r="5" fill="{colors[name]}"/>'
            f'<text x="{x + 12}" y="185" fill="{MUTED}" font-size="13">{escape(name)} · {count}</text>'
        )
    style = """
.rise { animation: rise .8s ease-out backwards }
@keyframes rise { from { opacity: 0; transform: translateY(16px) } }
.grow { transform-origin: 40px 0; animation: grow 1.6s .5s ease-out backwards }
@keyframes grow { from { transform: scaleX(0) } }"""
    label = ", ".join(f"{value} {name}" for value, name in tiles)
    return svg(210, label, style, "\n".join(body))


def level(count, peak):
    return 0 if count == 0 else min(4, 1 + (count * 4 - 1) // peak)


def snake_svg(calendar):
    step, size, duration = 15, 11, 28
    left, top = 30, 50
    weeks = calendar["weeks"]
    peak = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0) or 1

    cells = []
    for column, week in enumerate(weeks):
        days = week["contributionDays"]
        for day in days if column % 2 == 0 else reversed(days):
            cells.append((left + column * step, top + day["weekday"] * step, day["contributionCount"]))

    center = size / 2
    points = [(left - 100, cells[0][1])] + [(x, y) for x, y, _ in cells] + [(WIDTH + 100, cells[-1][1])]
    distances = [0.0]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        distances.append(distances[-1] + abs(x2 - x1) + abs(y2 - y1))
    seconds_per_px = duration / distances[-1]

    body = [
        f'<text x="{left}" y="32" fill="{TEXT}" font-size="14" font-weight="600">'
        f'{calendar["totalContributions"]} contributions in the last year</text>'
    ]
    for (x, y, count), distance in zip(cells, distances[1:]):
        body.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{LEVELS[0]}"/>')
        if count:
            body.append(
                f'<rect class="food" x="{x}" y="{y}" width="{size}" height="{size}" rx="2" '
                f'fill="{LEVELS[level(count, peak)]}" style="animation-delay:{distance * seconds_per_px:.2f}s"/>'
            )
    path = "M" + " L".join(f"{x + center:g} {y + center:g}" for x, y in points)
    body.append(f'<path id="route" d="{path}" fill="none"/>')
    for i in reversed(range(6)):
        lag = i * 11 * seconds_per_px
        radius = 6.5 - i * 0.6
        body.append(
            f'<circle class="motion" r="{radius:.1f}" fill="{"#fbbf24" if i == 0 else "#f59e0b"}">'
            f'<animateMotion dur="{duration}s" begin="{-(duration - lag) if i else 0:.3f}s" '
            f'repeatCount="indefinite"><mpath href="#route"/></animateMotion></circle>'
        )
    style = f"""
.food {{ animation: eat {duration}s linear infinite }}
@keyframes eat {{ 0%, 45% {{ opacity: 0 }} 50%, 100% {{ opacity: 1 }} }}"""
    label = f'{calendar["totalContributions"]} contributions in the last year'
    return svg(top + 7 * step + 20, label, style, "\n".join(body))


def about_svg():
    char, left, height = 9, 30, 250
    body = [
        f'<clipPath id="frame"><rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="11"/></clipPath>',
        f'<g clip-path="url(#frame)"><rect width="{WIDTH}" height="36" fill="#161b22"/>',
        *(f'<circle cx="{24 + i * 20}" cy="18" r="6" fill="{c}"/>' for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"])),
        f'<text x="{WIDTH / 2}" y="23" fill="{MUTED}" font-size="13" text-anchor="middle">rifat@iztech: ~</text>',
    ]
    lines = [line for command, output in ABOUT for line in ((f"$ {command}", ACCENT), (output, TEXT))]
    start = 0.5
    for i, (text, color) in enumerate(lines):
        y, width, seconds = 66 + i * 28, len(text) * char, len(text) * 0.035
        timing = f"{seconds:.2f}s steps({len(text)}) {start:.2f}s"
        # textLength pins the glyph width so the cover lines up with any fallback font.
        body.append(
            f'<text class="mono" x="{left}" y="{y}" fill="{color}" font-size="16" textLength="{width}">{escape(text)}</text>'
            f'<g style="--w:{width}px;transform:translateX({width}px);animation:type {timing} backwards">'
            f'<rect x="{left}" y="{y - 18}" width="{WIDTH}" height="26" fill="{BG}"/>'
            f'<rect x="{left + 1}" y="{y - 14}" width="8" height="18" fill="{ACCENT}" opacity="0" '
            f'style="animation:typing {seconds:.2f}s {start:.2f}s"/></g>'
        )
        start += seconds + 0.35
    y = 66 + len(lines) * 28
    body.append(
        f'<g style="animation:appear .01s {start:.2f}s backwards">'
        f'<text class="mono" x="{left}" y="{y}" fill="{ACCENT}" font-size="16">$</text>'
        f'<rect class="cursor" x="{left + 2 * char}" y="{y - 14}" width="8" height="18" fill="{ACCENT}"/></g></g>'
    )
    style = """
.mono { font-family: Consolas, Menlo, 'DejaVu Sans Mono', monospace }
@keyframes type { from { transform: translateX(0) } to { transform: translateX(var(--w)) } }
@keyframes typing { from, to { opacity: 1 } }
@keyframes appear { from { opacity: 0 } }
.cursor { animation: blink 1.1s steps(1) infinite }
@keyframes blink { 50% { opacity: 0 } }"""
    return svg(height, " ".join(output for _, output in ABOUT), style, "\n".join(body))


def link_svg(title, detail, color, index):
    width, height = 415, 72
    body = [
        f'<rect class="glow" x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="11" fill="none" '
        f'stroke="{color}" stroke-width="2" pathLength="100" style="animation-delay:-{index * 3}s"/>',
        f'<text x="24" y="32" fill="{TEXT}" font-size="17" font-weight="700">{title}</text>',
        f'<text x="24" y="53" fill="{MUTED}" font-size="13">{detail}</text>',
        f'<path class="arrow" d="M370 36h18m-7-7l7 7l-7 7" fill="none" stroke="{color}" stroke-width="2.5" '
        'stroke-linecap="round" stroke-linejoin="round"/>',
    ]
    style = """
.glow { stroke-dasharray: 14 86; animation: glow 6s linear infinite }
@keyframes glow { to { stroke-dashoffset: -100 } }
.arrow { animation: nudge .9s ease-in-out infinite alternate }
@keyframes nudge { to { transform: translateX(8px) } }"""
    return svg(height, f"{title}: {detail}", style, "\n".join(body), width)


def skills_svg():
    body = [
        f'<linearGradient id="fade"><stop offset="0" stop-color="{BG}"/>'
        f'<stop offset=".08" stop-color="{BG}" stop-opacity="0"/>'
        f'<stop offset=".92" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>',
        f'<clipPath id="frame"><rect x="1" y="1" width="{WIDTH - 2}" height="138" rx="11"/></clipPath>',
        '<g clip-path="url(#frame)">',
    ]
    for row, skills in enumerate(SKILLS):
        y = 22 + row * 52
        pills, x = [], 0
        for name, color in skills:
            width = len(name) * 9 + 52
            pills.append(
                f'<rect x="{x}" y="{y}" width="{width}" height="40" rx="20" fill="#161b22" stroke="{color}"/>'
                f'<circle cx="{x + 20}" cy="{y + 20}" r="5" fill="{color}"/>'
                f'<text x="{x + 34}" y="{y + 26}" fill="{TEXT}" font-size="16" font-weight="600">{name}</text>'
            )
            x += width + 14
        copies = "".join(f'<g transform="translate({i * x + 20})">{"".join(pills)}</g>' for i in range(3))
        direction = "" if row == 0 else ";animation-direction:reverse"
        body.append(f'<g class="row" style="--w:-{x}px{direction}">{copies}</g>')
    body.append(f'</g><rect x="1" y="1" width="{WIDTH - 2}" height="138" rx="11" fill="url(#fade)"/>')
    style = """
.row { animation: scroll 24s linear infinite }
@keyframes scroll { to { transform: translateX(var(--w)) } }"""
    return svg(140, ", ".join(name for row in SKILLS for name, _ in row), style, "\n".join(body))


def footer_svg():
    body = [f'<clipPath id="frame"><rect x="1" y="1" width="{WIDTH - 2}" height="98" rx="11"/></clipPath>',
            '<g clip-path="url(#frame)">']
    for y, seconds, opacity in [(48, 14, 0.25), (58, 10, 0.4), (68, 7, 0.7)]:
        # One extra 850px period on the right keeps the loop seamless.
        wave = f"M0 {y} q212.5 -36 425 0 t425 0 t425 0 t425 0 V100 H0 Z"
        body.append(f'<path class="wave" d="{wave}" fill="{ACCENT}" opacity="{opacity}" '
                    f'style="animation-duration:{seconds}s"/>')
    body.append("</g>")
    style = f"""
.wave {{ animation: wave linear infinite }}
@keyframes wave {{ to {{ transform: translateX(-{WIDTH}px) }} }}"""
    return svg(100, "Wave", style, "\n".join(body))


def project_description(repo):
    return repo["description"] or DESCRIPTIONS.get(repo["name"], "")


def project_svg(repo, index):
    width, height = 415, 150
    language = repo["primaryLanguage"] or {"name": "Other", "color": None}
    color = language["color"] or MUTED
    updated = datetime.fromisoformat(repo["pushedAt"]).strftime("%b %Y")
    body = [
        f'<rect class="glow" x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="11" '
        f'fill="none" stroke="{ACCENT}" stroke-width="2" pathLength="100" '
        f'style="animation-delay:-{index * 1.3:.1f}s"/>',
        f'<text x="22" y="36" fill="{ACCENT}" font-size="18" font-weight="700">{escape(repo["name"])}</text>',
    ]
    lines = textwrap.wrap(project_description(repo), 50, max_lines=3, placeholder="…")
    for i, line in enumerate(lines):
        body.append(f'<text x="22" y="{62 + i * 20}" fill="{TEXT}" font-size="14">{escape(line)}</text>')
    body.append(
        f'<circle class="pulse" cx="27" cy="128" r="5" fill="{color}"/>'
        f'<text x="40" y="133" fill="{MUTED}" font-size="13">{escape(language["name"])}</text>'
        f'<text x="{width - 22}" y="133" fill="{MUTED}" font-size="13" text-anchor="end">Updated {updated}</text>'
    )
    style = """
.glow { stroke-dasharray: 14 86; animation: glow 8s linear infinite }
@keyframes glow { to { stroke-dashoffset: -100 } }
.pulse { animation: pulse 2s ease-in-out infinite alternate }
@keyframes pulse { to { opacity: .4 } }"""
    return svg(height, repo["name"], style, "\n".join(body), width)


def projects_markdown(repos):
    cards = [
        f'  <a href="{repo["url"]}"><img src="assets/project-{repo["name"]}.svg" width="49%" '
        f'alt="{escape(repo["name"] + ": " + project_description(repo))}" /></a>'
        for repo in repos
    ]
    return "\n".join(['<div align="center">', *cards, "</div>"])


def main():
    user = fetch()
    calendar = user["contributionsCollection"]["contributionCalendar"]
    repos = [
        r for r in user["repositories"]["nodes"]
        if not r["isArchived"] and r["name"] != USER and not HOMEWORK.search(r["name"])
    ]

    recent = repos[:MAX_PROJECTS]

    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("project-*.svg"):
        old.unlink()
    for name, content in {
        "header.svg": header_svg(),
        "stats.svg": stats_svg(repos, calendar),
        "snake.svg": snake_svg(calendar),
        "about.svg": about_svg(),
        "linkedin.svg": link_svg("LinkedIn", "Rıfat Gürer Solak", "#38bdf8", 0),
        "email.svg": link_svg("Email", "rifatsolak@std.iyte.edu.tr", ACCENT, 1),
        "skills.svg": skills_svg(),
        "footer.svg": footer_svg(),
        **{f"project-{repo['name']}.svg": project_svg(repo, i) for i, repo in enumerate(recent)},
    }.items():
        (ASSETS / name).write_text(content, encoding="utf-8", newline="\n")

    readme = ROOT / "README.md"
    text, replaced = re.subn(
        r"(<!-- PROJECTS:START -->\n).*?(<!-- PROJECTS:END -->)",
        lambda m: f"{m[1]}{projects_markdown(recent)}\n{m[2]}",
        readme.read_text(encoding="utf-8"),
        flags=re.DOTALL,
    )
    if replaced != 1:
        raise SystemExit("PROJECTS markers not found in README.md")
    readme.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
