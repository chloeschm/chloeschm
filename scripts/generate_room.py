"""Build the room, about and project SVGs and README.md.

    python scripts/generate_room.py
    python scripts/generate_room.py --sample

Clock and window follow America/New_York. GitHub's image proxy caches README
images, so the room can lag real time by a while.
"""
import html
import json
import os
import sys
import urllib.request
import zlib
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

USER = "chloeschm"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
README_PATH = os.path.join(ROOT, "README.md")
TZ = ZoneInfo("America/New_York")

MAX_PROJECTS = 4
COMMIT_WINDOW_DAYS = 90

BIO = [
    "building technology for social impact :) · creating projects",
    "to figure out the right path for me <3.",
]

MONO = "Courier New, Consolas, monospace"
SANS = "-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif"

BG = "#0d1117"
CARD = "#161b22"
BORDER = "#30363d"
GREEN = "#3fb950"
TEXT = "#e6edf3"
MUTED = "#8b949e"

LANG_COLORS = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
    "Dart": "#00B4AB", "C++": "#f34b7d", "C": "#8fa0b5", "Java": "#b07219",
    "HTML": "#e34c26", "CSS": "#7a5cc4", "Shell": "#89e051", "R": "#2f7bbf",
    "avatar": "#8957e5",
}

SAMPLE = {
    "repos": [
        {"name": "smokies_trail_analysis", "description": "estimates trail elevation gain per mile.",
         "language": "Python", "html_url": f"https://github.com/{USER}/smokies_trail_analysis",
         "stargazers_count": 0, "forks_count": 0},
        {"name": "text_to_sql", "description": "A project in progress.", "language": "JavaScript",
         "html_url": f"https://github.com/{USER}/text_to_sql", "stargazers_count": 0, "forks_count": 0},
        {"name": "multimedia_rogue", "description": "A project in progress.", "language": "Dart",
         "html_url": f"https://github.com/{USER}/multimedia_rogue", "stargazers_count": 0, "forks_count": 0},
        {"name": "topdown_shooter", "description": "A project in progress.", "language": "C++",
         "html_url": f"https://github.com/{USER}/topdown_shooter", "stargazers_count": 0, "forks_count": 0},
    ],
    "commits": [
        ("smokies_trail_analysis", "adds personal dem to gitignore"),
        ("text_to_sql", "adds more depth to the ui"),
        ("multimedia_rogue", "fixes sprite loop"),
    ],
}


def gh(path):
    headers = {"User-Agent": "room-readme", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def fetch_commits(repos):
    """Every commit by the user in the last 90 days, newest first, across all repos."""
    since = (datetime.now(timezone.utc) - timedelta(days=COMMIT_WINDOW_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = []
    for r in repos:
        try:
            items = gh(f"/repos/{USER}/{r['name']}/commits?author={USER}&since={since}&per_page=100")
        except Exception:
            continue
        for c in items:
            msg = c["commit"]["message"].splitlines()[0]
            found.append((c["commit"]["author"]["date"], r["name"], msg))
    found.sort(reverse=True)
    return [(repo, msg) for _, repo, msg in found]


def fetch_live():
    repos = [r for r in gh(f"/users/{USER}/repos?sort=pushed&per_page=100")
             if not r["fork"] and r["name"] != USER]
    return {"repos": repos, "commits": fetch_commits(repos)}


def pick_projects(repos):
    """The MAX_PROJECTS most recently created repos, newest first."""
    newest = sorted(repos, key=lambda r: r.get("created_at", ""), reverse=True)
    return newest[:MAX_PROJECTS]


def esc(s):
    return html.escape(str(s), quote=True)


def lang_color(lang):
    return LANG_COLORS.get(lang) or f"#{zlib.crc32((lang or 'none').encode()) & 0xFFFFFF:06x}"


class Grid:
    """Collects SVG pixel blocks. Coordinates are room units (4 px each)."""

    def __init__(self):
        self.parts = []

    def r(self, x, y, w, h, fill, cls=None, style=None, extra=""):
        attrs = f' class="{cls}"' if cls else ""
        attrs += f' style="{style}"' if style else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{attrs}{extra}/>')

    def raw(self, s):
        self.parts.append(s)

    def svg(self):
        return "\n".join(self.parts)


def symmetric_tile_cells(name, language):
    """8x8 mirrored pixel tile, colored by language (same idea as the GitSkins tiles)."""
    seed = zlib.crc32(name.encode())
    color = lang_color(language)
    cells = []
    for row in range(8):
        half = [(seed >> ((row * 4 + col) % 32)) & 1 for col in range(4)]
        for col in range(8):
            if half[col] if col < 4 else half[7 - col]:
                cells.append(f'<rect x="{col}" y="{row}" width="1" height="1" fill="{color}"/>')
    return "".join(cells)


def tile_svg(name, language, x, y, size):
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 8 8" '
            f'shape-rendering="crispEdges"><rect width="8" height="8" rx="0.6" fill="#0d1117"/>'
            f'{symmetric_tile_cells(name, language)}</svg>')


def wrap(text, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        lines.append(line)
    return lines


def sky_mode(hour):
    if 5 <= hour < 8:
        return "dawn"
    if 8 <= hour < 17:
        return "day"
    if 17 <= hour < 20:
        return "dusk"
    return "night"


def window(g, mode):
    frame = "#11151d"
    g.r(8, 12, 52, 42, frame)
    g.raw('<g clip-path="url(#pane)">')
    if mode == "day":
        g.r(10, 14, 48, 38, "#7cc4ff")
        g.r(44, 19, 8, 8, "#ffd84d")
        g.raw('<g class="cloud">')
        g.r(12, 22, 12, 3, "#ffffff")
        g.r(14, 20, 7, 2, "#ffffff")
        g.raw("</g>")
    elif mode == "night":
        g.r(10, 14, 48, 38, "#0d1233")
        for i, (x, y) in enumerate([(14, 18), (22, 26), (30, 17), (17, 40), (37, 40), (28, 46)]):
            g.r(x, y, 1, 1, "#ffffff", cls="tw", style=f"animation-delay:{i * 0.4:.1f}s")
        g.r(40, 18, 8, 8, "#f4e9d4")
        g.r(42, 16, 7, 7, "#0d1233")
    elif mode == "dawn":
        g.r(10, 14, 48, 13, "#3b2f6b")
        g.r(10, 27, 48, 13, "#f08a5d")
        g.r(10, 40, 48, 12, "#ffd58a")
        g.r(20, 36, 8, 8, "#fff1b8")
    else:
        g.r(10, 14, 48, 13, "#2c2a5e")
        g.r(10, 27, 48, 13, "#e4572e")
        g.r(10, 40, 48, 12, "#ffb347")
        g.r(38, 36, 8, 8, "#ff7a3d")
    g.raw("</g>")
    g.r(33, 14, 2, 38, frame)
    g.r(10, 32, 48, 2, frame)
    g.r(6, 54, 56, 3, "#6b4a32")


def hand(g, cx, cy, deg, length, width, color):
    g.raw(f'<rect x="{cx - width / 2:.2f}" y="{cy - length:.2f}" width="{width}" height="{length + 0.5:.2f}" '
          f'fill="{color}" transform="rotate({deg:.1f} {cx} {cy})"/>')


def clock(g, now):
    cx, cy = 192, 16
    g.raw(f'<circle cx="{cx}" cy="{cy}" r="7.4" fill="#11151d"/>')
    g.raw(f'<circle cx="{cx}" cy="{cy}" r="6.6" fill="#f4e9d4"/>')
    for i in range(12):
        length = 1.0 if i % 3 == 0 else 0.5
        g.raw(f'<rect x="{cx - 0.3}" y="{cy - 6.1}" width="0.6" height="{length}" fill="#2b2118" '
              f'transform="rotate({i * 30} {cx} {cy})"/>')
    hour_deg = ((now.hour % 12) + now.minute / 60) * 30
    min_deg = (now.minute + now.second / 60) * 6
    sec_deg = now.second * 6
    hand(g, cx, cy, hour_deg, 3.2, 1.0, "#2b2118")
    hand(g, cx, cy, min_deg, 5.0, 0.7, "#2b2118")
    hand(g, cx, cy, sec_deg, 5.6, 0.35, "#d9534f")
    g.r(cx - 0.5, cy - 0.5, 1, 1, "#2b2118")


def monitor(g, commits):
    g.r(82, 28, 60, 36, "#3b4252")
    g.r(84, 30, 56, 32, "#0b1220")
    g.r(109, 64, 6, 2, "#3b4252")
    g.r(102, 65, 20, 1, "#3b4252")
    lines = [f"{repo[:14]}: {msg}"[:36] for repo, msg in commits] or ["no recent commits"]
    step = 3.4
    text = []
    doubled = lines * 2
    for i, t in enumerate(doubled):
        text.append(f'<text x="86" y="{35 + i * step:.1f}" font-family="{MONO}" font-size="2.6" '
                    f'fill="#7ee787">{esc(t)}</text>')
    height = len(lines) * step
    duration = max(20, len(lines) * 1.2)
    g.raw('<g clip-path="url(#screen)">')
    g.raw(f'<g class="scroll" style="--h:-{height:.1f}px;animation-duration:{duration:.1f}s">{"".join(text)}</g>')
    g.raw("</g>")
    g.r(84, 30, 56, 32, "#1f6feb", extra=' opacity=".06"')


def lamp(g):
    g.r(74, 38, 2, 28, "#3b4252")
    g.r(70, 34, 12, 5, "#f2cc60")
    g.raw('<polygon points="70,39 82,39 92,66 62,66" fill="#f2cc60" opacity=".08" class="flicker"/>')


RUG_X, RUG_Y, RUG_W = 55, 92, 110


def rug(g):
    x, y, w = RUG_X, RUG_Y, RUG_W
    g.r(x, y, w, 14, "#5b2e3c", extra=' rx="1"')
    g.r(x + 2, y + 2, w - 4, 10, "#7a3f51", extra=' rx="1"')
    g.r(x + 6, y + 4, w - 12, 6, "#5b2e3c")
    for dx in range(10, w - 10, 8):
        g.r(x + dx, y + 5, 2, 2, "#7a3f51")


def gaming_chair(g):
    dark, accent = "#262a36", "#d9534f"
    g.r(118, 58, 7, 24, dark)
    g.r(118, 58, 7, 3, accent)
    g.r(112, 72, 4, 2, dark)
    g.r(116, 80, 18, 5, dark)
    g.r(116, 80, 18, 1, accent)
    g.r(124, 85, 2, 4, "#3b4252")
    g.r(118, 89, 14, 1, "#3b4252")


def shelves(g, langs):
    planks = [44, 62]
    for py in planks:
        g.r(168, py, 46, 2, "#6b4a32")
        g.r(168, py + 2, 46, 1, "#563a27")
    books = [lang for lang, _ in langs]
    idx = 0
    for py in planks:
        x = 171
        while idx < len(books) and x < 211:
            lang = books[idx]
            w = 3 + (idx % 2)
            h = 7 + (idx % 3)
            g.r(x, py - h, w, h, lang_color(lang))
            g.r(x, py - h, w, 1, "#00000044")
            x += w + 1
            idx += 1


def desk(g):
    g.r(66, 66, 92, 4, "#6b4a32")
    g.r(66, 70, 92, 2, "#563a27")
    g.r(70, 72, 3, 18, "#563a27")
    g.r(151, 72, 3, 18, "#563a27")


def mug(g):
    g.r(138, 58, 6, 8, "#d9d2c3")
    g.r(144, 60, 2, 3, "#d9d2c3")
    for i, x in enumerate([139, 141, 143]):
        g.r(x, 53, 1, 3, "#c9d1d9", cls="steam", style=f"animation-delay:{i * 0.5:.1f}s", extra=' opacity=".6"')


JADE_LEAVES = [(33, 56), (37, 52), (41, 49), (45, 53), (49, 57), (41, 60), (34, 64), (44, 63), (38, 67)]


def jade(g):
    g.r(35, 78, 14, 2, "#7b492e")
    g.r(36, 80, 12, 10, "#9a5b3a")
    g.r(41, 58, 2, 20, "#6b4a32")
    for x, y in JADE_LEAVES:
        g.r(x, y, 4, 4, "#2ea043", extra=' rx="1"')
        g.r(x, y, 2, 1, "#56d364")


ZZZ_GLYPH = ["111", "001", "010", "100", "111"]


def cat(g):
    gray, shade, dark = "#8a8d98", "#6e717c", "#5d616c"
    g.raw('<g class="breathe" style="transform-origin:180px 90px">')
    g.r(162, 84, 2, 3, gray)
    g.r(164, 86, 6, 2, gray)
    g.r(165, 80, 4, 10, gray)
    g.r(167, 78, 18, 12, gray)
    g.r(170, 87, 14, 1, shade)
    g.r(184, 78, 10, 12, gray)
    g.r(184, 74, 3, 4, gray)
    g.r(191, 74, 3, 4, gray)
    g.r(185, 75, 1, 2, shade)
    g.r(192, 75, 1, 2, shade)
    g.r(186, 84, 6, 1, shade)
    g.r(184, 87, 6, 2, dark)
    g.raw("</g>")
    g.raw('<g class="zzz">')
    for i, (x, y) in enumerate([(196, 70), (201, 63), (206, 56)]):
        for ry, row in enumerate(ZZZ_GLYPH):
            for rx, ch in enumerate(row):
                if ch == "1":
                    g.r(x + rx, y + ry, 1, 1, "#9198a1")
    g.raw("</g>")


def room_svg(data, now):
    commits = data["commits"]
    langs = Counter(r["language"] for r in data["repos"] if r.get("language")).most_common()
    mode = sky_mode(now.hour)
    g = Grid()
    g.r(0, 0, 220, 90, "#1c2130")
    for x in range(0, 220, 16):
        g.r(x, 0, 8, 90, "#232a3b", extra=' opacity=".35"')
    g.r(0, 88, 220, 2, "#563a27")
    g.r(0, 90, 220, 22, "#3a2c24")
    for y, offset in [(95, 0), (101, 22), (107, 0)]:
        for x in range(-10 + offset, 230, 44):
            g.r(x, y, 44, 1, "#33261f")
    rug(g)
    g.r(65, 10, 85, 13, "#11151d")
    g.r(66, 11, 83, 11, "#f4e9d4")
    g.raw(f'<text x="107.5" y="19" text-anchor="middle" font-family="{MONO}" font-size="7" '
          f'font-weight="bold" fill="#2b2118" textLength="72" lengthAdjust="spacing">CHLOE SCHMITT</text>')
    clock(g, now)
    window(g, mode)
    shelves(g, langs)
    desk(g)
    lamp(g)
    monitor(g, commits)
    mug(g)
    gaming_chair(g)
    jade(g)
    cat(g)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" role="img" aria-label="my room">
<style>{STYLE}</style>
<defs>
<clipPath id="room"><rect width="880" height="448" rx="12"/></clipPath>
<clipPath id="pane"><rect x="10" y="14" width="48" height="38"/></clipPath>
<clipPath id="screen"><rect x="84" y="30" width="56" height="32"/></clipPath>
</defs>
<g clip-path="url(#room)"><g transform="scale(4)" shape-rendering="crispEdges">
{g.svg()}
</g></g>
</svg>
'''


STYLE = """
.cloud{animation:drift 22s linear infinite}
@keyframes drift{from{transform:translateX(-6px)}to{transform:translateX(28px)}}
.tw{animation:tw 2.4s ease-in-out infinite}
@keyframes tw{50%{opacity:.2}}
.scroll{animation:scroll 14s linear infinite}
@keyframes scroll{to{transform:translateY(var(--h))}}
.steam{animation:steam 2.4s ease-out infinite}
@keyframes steam{from{transform:translateY(0);opacity:.6}to{transform:translateY(-4px);opacity:0}}
.breathe{transform-box:fill-box;transform-origin:50% 100%;animation:br 4.5s ease-in-out infinite}
@keyframes br{50%{transform:scaleY(1.015)}}
.zzz{animation:zzz 4s ease-out infinite}
@keyframes zzz{from{transform:translate(0,0);opacity:0}30%{opacity:.9}to{transform:translate(1px,-3px);opacity:0}}
.flicker{animation:fl 3.2s ease-in-out infinite}
@keyframes fl{50%{opacity:.03}}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}
"""


def section_heading(x, y, label, width):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="22" font-weight="bold" fill="{GREEN}">'
            f'&gt; {label}</text>'
            f'<line x1="{x + 150}" y1="{y - 7}" x2="{width - 32}" y2="{y - 7}" stroke="{BORDER}" '
            f'stroke-width="1" stroke-dasharray="4 4"/>')


def about_svg():
    width, height = 880, 230
    avatar_x, avatar_y, avatar_size = width - 170, 56, 120
    tile = tile_svg("chloeschm", "avatar", avatar_x + 10, avatar_y + 10, avatar_size - 20).replace(
        '<rect width="8" height="8" rx="0.6" fill="#0d1117"/>', '')
    bio = "".join(
        f'<text x="32" y="{130 + i * 26}" font-family="{SANS}" font-size="17" fill="{MUTED}">{esc(line)}</text>'
        for i, line in enumerate(BIO))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>
{section_heading(32, 44, "ABOUT", width)}
<text x="32" y="100" font-family="{SANS}" font-size="32" font-weight="bold" fill="{TEXT}">Chloe Schmitt</text>
{bio}
<rect x="{avatar_x}" y="{avatar_y}" width="{avatar_size}" height="{avatar_size}" rx="4" fill="#ffffff" stroke="#11151d" stroke-width="3"/>
<rect x="{avatar_x + 10}" y="{avatar_y + 10}" width="{avatar_size - 20}" height="{avatar_size - 20}" fill="#ffffff"/>
{tile}
</svg>
'''


PROJECT_CARD_W = (880 - 32 * 2 - 20) // 2
PROJECT_CARD_H = 132


def card_svg(r):
    """One project card as its own image, so it can be wrapped in a link."""
    w, h = PROJECT_CARD_W, PROJECT_CARD_H
    name = r["name"]
    desc = r.get("description") or "A project in progress."
    lines = wrap(desc, 38)[:2]
    desc_svg = "".join(
        f'<text x="128" y="{62 + j * 20}" font-family="{SANS}" font-size="15" fill="{MUTED}">{esc(line)}</text>'
        for j, line in enumerate(lines))
    lang = r.get("language") or ""
    stats = (f'<text x="128" y="{h - 18}" font-family="{SANS}" font-size="14" fill="{MUTED}">'
             f'★ {r.get("stargazers_count", 0)}    ⑂ {r.get("forks_count", 0)}</text>')
    lang_svg = ""
    if lang:
        lang_svg = (f'<circle cx="{w - 96}" cy="{h - 22}" r="5" fill="{lang_color(lang)}"/>'
                    f'<text x="{w - 86}" y="{h - 18}" font-family="{SANS}" font-size="14" '
                    f'fill="{MUTED}">{esc(lang)}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{CARD}" stroke="{BORDER}"/>'
            f'{tile_svg(name, lang, 18, 18, 96)}'
            f'<text x="128" y="38" font-family="{MONO}" font-size="18" font-weight="bold" fill="{TEXT}">{esc(name)}</text>'
            f'{desc_svg}{stats}{lang_svg}</svg>')


def heading_svg(label):
    width, height = 880, 60
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{section_heading(32, 44, label, width)}</svg>')


def projects_table(repos):
    """Two cards per row. Each card is a link to its repo."""
    rows = []
    for i in range(0, len(repos), 2):
        cells = []
        for r in repos[i:i + 2]:
            cells.append(
                f'<td width="50%" valign="top"><a href="{esc(r["html_url"])}">'
                f'<img src="assets/projects/{esc(r["name"])}.svg" width="100%" alt="{esc(r["name"])}"></a></td>')
        if len(cells) == 1:
            cells.append('<td></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def readme_text(projects):
    return f'''<img src="assets/room.svg" alt="my room: an analog clock, a jade plant, a gray cat asleep, and a monitor scrolling my latest commits" width="100%">

<img src="assets/about.svg" alt="about me" width="100%">

<img src="assets/projects-heading.svg" alt="projects" width="100%">

{projects_table(projects)}
'''


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    sample = "--sample" in sys.argv
    if sample:
        data = SAMPLE
    else:
        try:
            data = fetch_live()
        except Exception as exc:
            sys.exit(f"GitHub fetch failed, nothing changed: {exc}")

    now = datetime.now(TZ)
    projects = pick_projects(data["repos"])
    os.makedirs(ASSETS, exist_ok=True)
    write(os.path.join(ASSETS, "room.svg"), room_svg(data, now))
    write(os.path.join(ASSETS, "about.svg"), about_svg())
    write(os.path.join(ASSETS, "projects-heading.svg"), heading_svg("PROJECTS"))
    projects_dir = os.path.join(ASSETS, "projects")
    os.makedirs(projects_dir, exist_ok=True)
    for r in projects:
        write(os.path.join(projects_dir, f"{r['name']}.svg"), card_svg(r))
    print(f"wrote room, about, heading and {len(projects)} project cards for {now:%Y-%m-%d %H:%M %Z}")

    if sample:
        print("sample mode: README left alone")
        return
    write(README_PATH, readme_text(projects))
    print("rebuilt README.md")


if __name__ == "__main__":
    main()
