"""Generates assets/github-stats.svg and assets/top-langs.svg from the GitHub API.
No third-party servers: runs inside GitHub Actions with the built-in GITHUB_TOKEN."""
import json, os, sys, urllib.request, urllib.parse
from html import escape

USER = os.environ.get("GH_USER", "Yuvraj-Bhailot")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MOCK = "--mock" in sys.argv
OUT = os.environ.get("OUT_DIR", "assets")

def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "stats-gen",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect():
    if MOCK:
        return dict(repos=5, stars=7, followers=12, commits=140, prs=9, issues=3,
                    langs={"Java": 52000, "JavaScript": 18000, "HTML": 12000, "CSS": 9000, "Python": 4000})
    u = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100: break
        page += 1
    repos = [r for r in repos if not r["fork"]]
    langs = {}
    for r in repos:
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            pass
    def count(q):
        try: return api("/search/issues?q=" + urllib.parse.quote(q))["total_count"]
        except Exception: return 0
    try: commits = api(f"/search/commits?q=author:{USER}")["total_count"]
    except Exception: commits = 0
    return dict(repos=u["public_repos"], stars=sum(r["stargazers_count"] for r in repos),
                followers=u["followers"], commits=commits,
                prs=count(f"author:{USER} type:pr"), issues=count(f"author:{USER} type:issue"), langs=langs)

BG, BORDER, TITLE, TEXT, ACC = "#0d1b2a", "#1b4fff", "#38bdf8", "#e0f2fe", "#00c6ff"
FONT = "font-family:'Segoe UI',Ubuntu,Arial,sans-serif"
COLORS = {"Java":"#ED8B00","JavaScript":"#F7DF1E","Python":"#3776AB","HTML":"#E34F26","CSS":"#1572B6",
          "C++":"#00599C","TypeScript":"#3178C6","Shell":"#89E051","PLpgSQL":"#336791","SCSS":"#C6538C"}
FALL = ["#38bdf8","#1b4fff","#00c6ff","#7dd3fc","#60a5fa","#3b82f6","#0ea5e9","#93c5fd"]

def stats_svg(d):
    rows = [("Total Stars", d["stars"]), ("Total Commits", d["commits"]),
            ("Pull Requests", d["prs"]), ("Issues", d["issues"]),
            ("Public Repos", d["repos"]), ("Followers", d["followers"])]
    body = "".join(f'<text x="30" y="{70+i*28}" fill="{TEXT}" style="{FONT};font-size:14px">{escape(l)}</text>'
                   f'<text x="300" y="{70+i*28}" fill="{ACC}" text-anchor="end" style="{FONT};font-size:14px;font-weight:700">{v}</text>'
                   for i, (l, v) in enumerate(rows))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="330" height="250" viewBox="0 0 330 250">
<rect x="0.5" y="0.5" width="329" height="249" rx="10" fill="{BG}" stroke="{BORDER}"/>
<text x="30" y="38" fill="{TITLE}" style="{FONT};font-size:18px;font-weight:700">{escape(USER)}'s GitHub Stats</text>
{body}</svg>'''

def langs_svg(d):
    items = sorted(d["langs"].items(), key=lambda x: -x[1])[:8]
    total = sum(v for _, v in items) or 1
    bar, x, legend = "", 30.0, ""
    for i, (k, v) in enumerate(items):
        w = 270 * v / total
        c = COLORS.get(k, FALL[i % len(FALL)])
        bar += f'<rect x="{x:.1f}" y="55" width="{max(w,1):.1f}" height="10" fill="{c}"/>'
        x += w
        col, row = i % 2, i // 2
        lx, ly = 30 + col * 140, 95 + row * 26
        legend += (f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{c}"/>'
                   f'<text x="{lx+16}" y="{ly}" fill="{TEXT}" style="{FONT};font-size:12px">{escape(k)} {100*v/total:.1f}%</text>')
    if not items:
        legend = f'<text x="30" y="95" fill="{TEXT}" style="{FONT};font-size:12px">No language data yet</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="330" height="250" viewBox="0 0 330 250">
<rect x="0.5" y="0.5" width="329" height="249" rx="10" fill="{BG}" stroke="{BORDER}"/>
<text x="30" y="38" fill="{TITLE}" style="{FONT};font-size:18px;font-weight:700">Most Used Languages</text>
<clipPath id="c"><rect x="30" y="55" width="270" height="10" rx="5"/></clipPath>
<g clip-path="url(#c)">{bar}</g>{legend}</svg>'''

if __name__ == "__main__":
    data = collect()
    os.makedirs(OUT, exist_ok=True)
    open(f"{OUT}/github-stats.svg", "w", encoding="utf-8").write(stats_svg(data))
    open(f"{OUT}/top-langs.svg", "w", encoding="utf-8").write(langs_svg(data))
    print("Generated", data)
