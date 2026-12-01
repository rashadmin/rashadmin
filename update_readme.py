#!/usr/bin/env python3
"""Generates the profile SVG assets and refreshes the repo list from the GitHub API."""
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

USER = "rashadmin"
NAME = "Ameen Abdulrasheed"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS = Path("assets")
README = Path("README.md")
FEATURED = ["medic_ai_agent", "medai", "map_app", "Regression-Implementation"]
MAX_REPOS = 6

FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES = {
    "dark": dict(bg="#0d1117", card="#161b22", border="#30363d", text="#e6edf3",
                 muted="#8b949e", accent="#2dd4bf", alert="#f43f5e",
                 heat=["#161b22", "#134e4a", "#0f766e", "#14b8a6", "#5eead4"]),
    "light": dict(bg="#ffffff", card="#f6f8fa", border="#d0d7de", text="#1f2328",
                  muted="#59636e", accent="#0d9488", alert="#e11d48",
                  heat=["#ebedf0", "#99f6e4", "#2dd4bf", "#0d9488", "#115e59"]),
}
LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
    "Jupyter Notebook": "#DA5B0B", "HTML": "#e34c26", "CSS": "#563d7c",
    "Shell": "#89e051", "Dockerfile": "#384d54", "SQL": "#e38c00",
}
FALLBACK = ["#2dd4bf", "#f43f5e", "#a78bfa", "#fbbf24", "#60a5fa", "#94a3b8"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""

BANNER = Template("""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="280" viewBox="0 0 1000 280" role="img" aria-label="$name, agentic AI and data engineering">
<style>
.name{font:700 48px $font;fill:$text}
.role{font:500 20px $font;fill:$muted}
.tag{font:500 15px $mono;fill:$accent}
.fade{opacity:0;animation:in .9s ease-out forwards}
.d1{animation-delay:.2s}.d2{animation-delay:.5s}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.pulse{stroke-dasharray:140 860;animation:run 4s linear infinite}
@keyframes run{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.fade{animation:none;opacity:1}.pulse{animation:none}}
</style>
<defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="$accent" stop-opacity="0"/><stop offset=".6" stop-color="$accent"/><stop offset="1" stop-color="$alert"/></linearGradient></defs>
<rect width="1000" height="280" rx="16" fill="$bg"/>
<rect x=".5" y=".5" width="999" height="279" rx="15.5" fill="none" stroke="$border"/>
<path d="$ecg" pathLength="1000" fill="none" stroke="$border" stroke-width="2" stroke-linejoin="round"/>
<path class="pulse" d="$ecg" pathLength="1000" fill="none" stroke="url(#g)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
<text class="tag fade" x="56" y="84">PY · agentic AI · data engineering · backend</text>
<text class="name fade d1" x="56" y="144">$name</text>
<text class="role fade d2" x="56" y="180">Co-founder, Opifer  ·  Lead developer, MedicAI</text>
</svg>
""")

ECG = ("M0,238 H300 L318,238 L332,214 L346,258 L364,198 L384,268 L400,238 "
       "H600 L614,238 L626,222 L638,254 L654,206 L670,260 L682,238 H1000")


def request(url, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{USER}-readme-updater"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30) as r:
        return json.load(r)


def rest(path):
    return request(f"https://api.github.com{path}")


def graphql(variables):
    return request("https://api.github.com/graphql", {"query": QUERY, "variables": variables})["data"]


def banner_svg(t):
    return BANNER.substitute(name=NAME, font=FONT, mono=MONO, ecg=ECG, **{k: t[k] for k in ("bg", "border", "text", "muted", "accent", "alert")})


def stats_svg(t, nums, langs):
    cols = ""
    for i, (value, label) in enumerate(nums):
        x = 56 + i * 240
        cols += (f'<text x="{x}" y="78" font-size="38" font-weight="700" fill="{t["text"]}">{escape(str(value))}</text>'
                 f'<text x="{x}" y="104" font-size="14" fill="{t["muted"]}">{escape(label)}</text>')
    total = sum(s for _, s in langs) or 1
    bar, legend, x = "", "", 56.0
    for i, (name, size) in enumerate(langs):
        w = 888 * size / total
        color = LANG_COLORS.get(name, FALLBACK[i % len(FALLBACK)])
        bar += f'<rect x="{x:.1f}" y="140" width="{w:.1f}" height="10" fill="{color}"/>'
        x += w
        lx = 56 + i * 178
        legend += (f'<circle cx="{lx + 5}" cy="182" r="5" fill="{color}"/>'
                   f'<text x="{lx + 16}" y="187" font-size="13" fill="{t["muted"]}">{escape(name)} {size / total * 100:.0f}%</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="220" viewBox="0 0 1000 220" '
            f'font-family="{FONT}" role="img" aria-label="GitHub stats and languages">'
            f'<rect width="1000" height="220" rx="16" fill="{t["card"]}"/>'
            f'<rect x=".5" y=".5" width="999" height="219" rx="15.5" fill="none" stroke="{t["border"]}"/>'
            f'<clipPath id="c"><rect x="56" y="140" width="888" height="10" rx="5"/></clipPath>'
            f'{cols}<g clip-path="url(#c)">{bar}</g>{legend}</svg>')


def heatmap_svg(t, weeks, total):
    left, top, step, size = 56, 76, 15, 12
    peak = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0)
    cells, months, last_x = "", "", None
    for wi, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        first = datetime.strptime(days[0]["date"], "%Y-%m-%d")
        x = left + wi * step
        if last_x is None or (first.day <= 7 and x - last_x >= 45):
            months += f'<text x="{x}" y="62" font-size="11" fill="{t["muted"]}">{first.strftime("%b")}</text>'
            last_x = x
        for d in days:
            c = d["contributionCount"]
            lvl = 0 if c == 0 else 1 + min(3, int(3 * (c - 1) / max(peak - 1, 1)))
            cells += (f'<rect x="{x}" y="{top + d["weekday"] * step}" width="{size}" height="{size}" '
                      f'rx="3" fill="{t["heat"][lvl]}"/>')
    ly = top + 7 * step + 18
    lx = 1000 - 56 - 5 * step - 74
    legend = f'<text x="{lx}" y="{ly + 10}" font-size="11" fill="{t["muted"]}">Less</text>'
    for i in range(5):
        legend += f'<rect x="{lx + 34 + i * step}" y="{ly}" width="{size}" height="{size}" rx="3" fill="{t["heat"][i]}"/>'
    legend += f'<text x="{lx + 34 + 5 * step + 4}" y="{ly + 10}" font-size="11" fill="{t["muted"]}">More</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="236" viewBox="0 0 1000 236" '
            f'font-family="{FONT}" role="img" aria-label="Contribution heatmap">'
            f'<rect width="1000" height="236" rx="16" fill="{t["card"]}"/>'
            f'<rect x=".5" y=".5" width="999" height="235" rx="15.5" fill="none" stroke="{t["border"]}"/>'
            f'<text x="56" y="38" font-size="16" font-weight="600" fill="{t["text"]}">{total:,} contributions in the last year</text>'
            f'{months}{cells}{legend}</svg>')


def replace_section(text, name, body):
    pattern = re.compile(rf"(<!--START_SECTION:{name}-->)(.*?)(<!--END_SECTION:{name}-->)", re.DOTALL)
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def clean(s):
    return (s or "").replace("\n", " ").strip()


def main():
    try:
        profile = rest(f"/users/{USER}")
        repos = rest(f"/users/{USER}/repos?per_page=100&sort=pushed")
    except Exception as exc:
        print(f"GitHub API unavailable, leaving everything unchanged: {exc}")
        return 0

    own = [r for r in repos if not r["fork"] and not r["archived"] and r["name"].lower() != USER.lower()]
    own.sort(key=lambda r: r["pushed_at"], reverse=True)

    by_name = {r["name"].lower(): r for r in own}
    picked = [by_name[n.lower()] for n in FEATURED if n.lower() in by_name]
    picked += [r for r in own if r not in picked]
    picked = picked[:MAX_REPOS]

    totals = Counter()
    for r in own[:30]:
        try:
            totals.update(rest(f"/repos/{USER}/{r['name']}/languages"))
        except Exception:
            continue
    langs = totals.most_common(5)

    weeks, contributions = [], None
    try:
        cal = graphql({"login": USER})["user"]["contributionsCollection"]["contributionCalendar"]
        weeks, contributions = cal["weeks"], cal["totalContributions"]
    except Exception as exc:
        print(f"Contribution calendar unavailable: {exc}")

    stars = sum(r["stargazers_count"] for r in own)
    nums = [
        (profile["public_repos"], "public repositories"),
        (stars, "stars earned"),
        (profile["followers"], "followers"),
        (f"{contributions:,}" if contributions is not None else "-", "contributions, last year"),
    ]

    ASSETS.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        (ASSETS / f"banner-{mode}.svg").write_text(banner_svg(t), encoding="utf-8")
        if langs:
            (ASSETS / f"stats-{mode}.svg").write_text(stats_svg(t, nums, langs), encoding="utf-8")
        if weeks:
            (ASSETS / f"heatmap-{mode}.svg").write_text(heatmap_svg(t, weeks, contributions), encoding="utf-8")

    lines = []
    for r in picked:
        desc = clean(r["description"])
        line = f"- **[{r['name']}]({r['html_url']})**" + (f" — {desc}" if desc else "")
        if r["language"]:
            line += f"<br>`{r['language']}`"
        lines.append(line)
    text = README.read_text(encoding="utf-8")
    README.write_text(replace_section(text, "repos", "\n".join(lines)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
