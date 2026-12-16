"""Writes assets/stats.<lang>.svg from the GitHub API (run daily by .github/workflows/refresh.yml)."""
import json, os, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUERY = """query($u:String!){user(login:$u){contributionsCollection{totalCommitContributions totalPullRequestContributions
contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}}}}"""
COLORS = ["#13233F", "#1F3A66", "#2F5A99", "#4A86D6", "#F0A04B"]

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
    headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"})
data = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]
calendar = data["contributionCalendar"]
weeks = [w["contributionDays"] for w in calendar["weeks"]]
values = [calendar["totalContributions"], data["totalCommitContributions"], data["totalPullRequestContributions"],
          sum(d["contributionCount"] > 0 for w in weeks for d in w)]


def level(n):
    return 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4


def cells(x0, y0, step, size, order):  # one column per week
    return "".join(
        f'<rect x="{x0 + i * step:.1f}" y="{y0 + d["weekday"] * step}" width="{size}" height="{size}" rx="3" '
        f'fill="{COLORS[level(d["contributionCount"])]}"/>' for i, w in enumerate(order) for d in w)


for lang, art in json.loads((ROOT / "scripts" / "stats-art.json").read_text()).items():
    parts = []
    for cx, value in zip(art["columns"], values):
        glyphs = [art["digits"][c] for c in str(value)]
        x = cx - sum(w for _, w in glyphs) / 2
        for paths, w in glyphs:
            parts.append(f'<g fill="#F4F7FF" transform="translate({x:.1f} 138)">{paths}</g>')
            x += w
    (ROOT / "assets" / f"stats.{lang}.svg").write_text(art["frame"].replace("%DYNAMIC%", "".join(parts)))

snake = ROOT / "assets" / "snake.svg"
if not snake.exists():  # plain calendar until the workflow draws the animated snake
    step = 880 / len(weeks)
    snake.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {7 * step:.0f}" width="880">'
                     + cells(0, 0, round(step, 2), 12, weeks) + "</svg>")
