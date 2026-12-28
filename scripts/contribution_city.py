"""Draw the last year of GitHub contributions as a city beside Turtle Tower.

Usage: GITHUB_TOKEN=... python scripts/contribution_city.py USER OUTPUT_DIR
Writes contribution-city.svg (animated) and contribution-city-still.svg.
Standard library only. Lettering is stored as outlines (Be Vietnam Pro, OFL).
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import urllib.request

HERE = pathlib.Path(__file__).parent
ART = json.loads((HERE / "contribution_city_art.json").read_text(encoding="utf-8"))
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
# left wall, right wall, roof
RED = ("#ef6240", "#9a3426", "#ff9068")
COLORS = [
    ("#2b8276", "#14524f", "#63bda9"),
    ("#e58a3c", "#9c4d28", "#ffc06a"),
    ("#f4e2b4", "#b79a6b", "#fff7df"),
    ("#3a98a0", "#1b5863", "#86d0cc"),
]
BUSY_DAY, TOWER_DAY = 10, 20
MAX_HEIGHT = 135


def fetch(login):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", body,
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": login},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        raise SystemExit(f"GitHub API error: {reply['errors']}")
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in calendar["weeks"] for d in w["contributionDays"]]
    return calendar["totalContributions"], sorted(days)


def num(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def poly(points, color):
    return f'<path fill="{color}" d="M' + "L".join(f"{num(x)} {num(y)}" for x, y in points) + 'Z"/>'


def lift(point, z):
    return point[0], point[1] - z


def headline(text, x, y):
    out = []
    for char in text:
        outline, advance = ART["gl"][char]
        if outline:
            out.append(f'<path transform="translate({num(x)} {y})" d="{outline}"/>')
        x += advance
    return '<g fill="#fff4ce">' + "".join(out) + "</g>"


def building(corners, height, colors, rng):
    """Return the walls, roof and windows of one day."""
    north, east, south, west = corners
    left, right, roof = colors
    top = [lift(p, height) for p in corners]
    out = poly([west, south, top[2], top[3]], left) + poly([south, east, top[1], top[2]], right) + poly(top, roof)
    blinking = ""
    for row in range(int((height - 5) // 9)):
        for (a, b), color in (((west, south), "#ffe9a8"), ((south, east), "#ffd071")):
            for along in (0.2, 0.6):
                if rng.random() < 0.3:
                    continue
                z = 6 + row * 9

                def at(t, up):
                    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - up

                pane = poly([at(along, z), at(along + 0.22, z), at(along + 0.22, z + 4.5), at(along, z + 4.5)], color)
                if rng.random() < 0.16:
                    blinking += pane
                else:
                    out += pane
    if blinking:
        out += f'<g class="t" style="animation-delay:-{num(rng.uniform(0, 6))}s">{blinking}</g>'
    return out


def draw(total, days):
    first = dt.date.fromisoformat(days[0][0])
    sunday = first - dt.timedelta((first.weekday() + 1) % 7)
    cells = []
    for date, count in days:
        offset = (dt.date.fromisoformat(date) - sunday).days
        cells.append((offset // 7, offset % 7, count, date))
    cells.sort(key=lambda c: (c[0] + c[1], c[0]))  # back to front
    last = max(c[0] for c in cells)
    step = 18.6 * min(1, 52 / max(last, 1))

    def place(week, day):
        return 150 + (week - day) * step, 176 + (week + day) * 5.4

    edge = 0.62
    ground = [place(-edge, -edge), place(last + edge, -edge), place(last + edge, 6 + edge), place(-edge, 6 + edge)]
    city = [
        poly([ground[3], ground[2], lift(ground[2], -14), lift(ground[3], -14)], "#0d2c36"),
        poly([ground[2], ground[1], lift(ground[1], -14), lift(ground[2], -14)], "#0a2129"),
        poly(ground, "#1c5257"),
    ]
    for week, day, count, date in cells:
        rng = random.Random(date)  # a day keeps its look as the year moves on
        k = 0.4
        corners = [place(week - k, day - k), place(week + k, day - k), place(week + k, day + k), place(week - k, day + k)]
        x, y = place(week, day)
        if not count:
            city.append(poly(corners, "#23625f" if (week + day) % 2 else "#205b5a"))
            if rng.random() < 0.2:
                leaf = rng.choice(["#3f9a7f", "#2f8573", "#5bb08d"])
                city.append(
                    f'<path stroke="#0f3a3e" stroke-width="2" d="M{num(x)} {num(y)}v-6"/>'
                    f'<circle cx="{num(x)}" cy="{num(y - 8)}" r="{num(rng.uniform(4, 6.5))}" fill="{leaf}"/>'
                )
            continue
        height = min(MAX_HEIGHT, 9 + 23 * math.sqrt(count))
        body = building(corners, height, RED if count >= BUSY_DAY else rng.choice(COLORS), rng)
        if count >= TOWER_DAY:
            body += (
                f'<path stroke="#fff4ce" stroke-width="2" d="M{num(x)} {num(y - height)}v-24"/>'
                f'<circle class="b" cx="{num(x)}" cy="{num(y - height - 26)}" r="3.4" fill="#ff4b2e"/>'
            )
        city.append(
            f'<g class="u" style="transform-origin:0 {num(corners[2][1])}px;animation-delay:{num(week * 0.035)}s">{body}</g>'
        )

    rng = random.Random(29)
    stars = ""
    for i in range(46):
        x, y = (rng.randint(660, 1190), rng.randint(8, 128)) if i % 4 else (rng.randint(20, 640), rng.randint(8, 150))
        stars += (
            f'<circle class="t" style="animation-delay:-{num(rng.uniform(0, 6))}s" cx="{x}" cy="{y}" '
            f'r="{rng.choice([1, 1.3, 1.8])}" fill="#fff4ce"/>'
        )
    start, end = place(-0.6, 6.52), place(last + 0.6, 6.52)
    cars = "".join(
        f'<circle class="c" style="animation-duration:{length}s;animation-delay:-{delay}s" r="2.6" fill="{color}"/>'
        for length, delay, color in [
            (16, 0, "#fff4ce"), (16, 5, "#fff4ce"), (21, 9, "#ff7a4d"), (16, 11, "#fff4ce"), (21, 2, "#ff7a4d"),
        ]
    )
    motion = (
        ".u{animation:u .9s cubic-bezier(.2,.9,.3,1.15) backwards}@keyframes u{from{transform:scaleY(0)}}"
        ".t{animation:t 6s ease-in-out infinite}@keyframes t{0%,55%,100%{opacity:1}72%{opacity:.12}}"
        ".b{animation:t 1.8s linear infinite}"
        ".g{animation:g 4s ease-in-out infinite}@keyframes g{50%{transform:translateX(9px)}}"
        ".c{animation:c linear infinite}@keyframes c{"
        f"from{{transform:translate({num(start[0])}px,{num(start[1])}px)}}"
        f"to{{transform:translate({num(end[0])}px,{num(end[1])}px)}}}}"
    )
    label = f"{total:,} contribution" + ("" if total == 1 else "s")

    def page(css, extra):
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="1200" height="540" viewBox="0 0 1200 540"><title>{label} in the last year, drawn as a city</title>'
            f"<style>{css}</style><defs>"
            '<linearGradient id="s" x2="0" y2="1"><stop stop-color="#0c2833"/><stop offset=".33" stop-color="#2a5963"/>'
            '<stop offset=".62" stop-color="#ff9a5c"/></linearGradient>'
            '<linearGradient id="m" x2="0" y2="1"><stop stop-color="#ffd58a"/><stop offset="1" stop-color="#ff633c"/></linearGradient>'
            f'<clipPath id="k"><rect width="1200" height="540" rx="18"/></clipPath>{ART["defs"]}</defs><g clip-path="url(#k)">'
            '<rect width="1200" height="540" fill="url(#s)"/><circle cx="1010" cy="250" r="118" fill="url(#m)"/>'
            f'{stars}{ART["clouds"]}{ART["hills"]}{ART["lake"]}{ART["tower"]}{"".join(city)}{extra}'
            f'{headline(label, 270, 476)}<path fill="#ffd9a0" d="{ART["sub"]}"/></g></svg>\n'
        )

    return page(motion, cars), page("", "")


def main():
    login, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    total, days = fetch(login)
    moving, still = draw(total, days)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "contribution-city.svg").write_text(moving, encoding="utf-8")
    (folder / "contribution-city-still.svg").write_text(still, encoding="utf-8")
    print(f"{total} contributions, {sum(1 for _, c in days if c)} active days")


if __name__ == "__main__":
    main()
