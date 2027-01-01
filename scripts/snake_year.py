"""Animated black and white contribution snake for one calendar year."""
import datetime as dt
import json, os, random, urllib.request

YEAR = int(os.environ.get("YEAR", "2027"))

def fetch():
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
    contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{
    contributionDays{date contributionLevel}}}}}}"""
    body = {"query": q, "variables": {"u": os.environ["GH_USER"],
            "f": f"{YEAR}-01-01T00:00:00Z", "t": f"{YEAR}-12-31T23:59:59Z"}}
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps(body).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    data = json.load(urllib.request.urlopen(req))
    if data.get("errors"):
        raise SystemExit(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    names = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    return {d["date"]: names.index(d["contributionLevel"]) for w in weeks for d in w["contributionDays"]}

def build(levels, colors, snake):
    first = dt.date(YEAR, 1, 1)
    offset = (first.weekday() + 1) % 7  # weeks start on Sunday
    cells = {}
    for i in range((dt.date(YEAR + 1, 1, 1) - first).days):
        day = first + dt.timedelta(days=i)
        cells[divmod(i + offset, 7)] = levels.get(day.isoformat(), 0)

    # walk the snake: eat the nearest square, lightest level first
    pos, path, eaten = (0, 0), [(0, 0)], {}
    left = {c: v for c, v in cells.items() if v}
    def walk(goal):
        nonlocal pos
        while pos != goal:
            x, y = pos
            if x != goal[0]:
                x += 1 if goal[0] > x else -1
            else:
                y += 1 if goal[1] > y else -1
            pos = (x, y)
            path.append(pos)
            if left.pop(pos, None):
                eaten[pos] = len(path) - 1
       # move around first, so new squares stay visible before they are eaten
    rnd = random.Random(YEAR)
    food, left = left, {}
    while len(path) < 100:
        walk((rnd.randrange(2, 52), rnd.randrange(7)))
    left = food
    while left:
        walk(min(left, key=lambda c: (left[c], abs(c[0] - pos[0]) + abs(c[1] - pos[1]), c)))
    walk((0, 0))

    n, dur = len(path), len(path) * 0.1
    width, height = 54 * 16 + 20, 7 * 16 + 20
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">']
    for (x, y), v in sorted(cells.items()):
        anim = ""
        if (x, y) in eaten:
            t = eaten[(x, y)] / n
            anim = (f'<animate attributeName="fill" values="{colors[v]};{colors[0]}" keyTimes="0;{t:.4f}" '
                    f'calcMode="discrete" dur="{dur:.1f}s" repeatCount="indefinite"/>')
        out.append(f'<rect x="{10 + x * 16}" y="{10 + y * 16}" width="12" height="12" rx="3" fill="{colors[v]}">{anim}</rect>')
    for k, size in enumerate([15, 13, 11, 10]):
        trail = path[-k:] + path[:-k] if k else path
        pts = ";".join(f"{10 + x * 16 + (12 - size) / 2},{10 + y * 16 + (12 - size) / 2}" for x, y in trail + trail[:1])
        out.append(f'<rect width="{size}" height="{size}" rx="4" fill="{snake}">'
                   f'<animateTransform attributeName="transform" type="translate" values="{pts}" '
                   f'dur="{dur:.1f}s" repeatCount="indefinite"/></rect>')
    return "".join(out) + "</svg>"

if __name__ == "__main__":
    levels = fetch()
    os.makedirs("dist", exist_ok=True)
    themes = {
        "dist/snake-2027-dark.svg": (["#21262d", "#484f58", "#8b949e", "#c9d1d9", "#ffffff"], "#ffffff"),
        "dist/snake-2027.svg": (["#ebedf0", "#b0b0b0", "#777777", "#444444", "#000000"], "#000000"),
    }
    for name, (colors, snake) in themes.items():
        with open(name, "w") as f:
            f.write(build(levels, colors, snake))
