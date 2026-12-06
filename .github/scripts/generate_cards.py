#!/usr/bin/env python3
"""Generate the themed SVG cards used by the profile README.

Runs daily from .github/workflows/cards.yml. Standard library only.
Needs GITHUB_TOKEN (or GH_TOKEN) in the environment; only public data is used.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "andreinita21")
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"

# Featured repositories, shown as project cards: (owner, name).
FEATURED = [
    ("andreinita21", "OmarchyM4Mini"),
    ("Scientific-Communication-Session", "vortexml"),
    ("andreinita21", "omaoptions"),
    ("andreinita21", "omamonitor"),
    ("andreinita21", "sound-check"),
    ("andreinita21", "iambusy"),
]

# Palette: OLED black with a violet-to-fuchsia accent (same as my Omarchy theme).
BG = "#0a0a0f"
BORDER = "#2a1f3d"
TEXT = "#e4e4e7"
MUTED = "#a1a1aa"
V1 = "#7c3aed"
V2 = "#d946ef"
FONT = "'Segoe UI', Ubuntu, -apple-system, 'Helvetica Neue', sans-serif"


def gql(query: str, **variables) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ["GH_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]


def fmt(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def defs(w: int, h: int) -> str:
    return f"""
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{V1}"/><stop offset="1" stop-color="{V2}"/>
    </linearGradient>
    <clipPath id="c"><rect width="{w}" height="{h}" rx="12"/></clipPath>
  </defs>
  <style>
    text {{ font-family: {FONT}; }}
    .t {{ font-size: 18px; font-weight: 700; fill: url(#g); }}
    .l {{ font-size: 14px; fill: {MUTED}; }}
    .v {{ font-size: 14px; font-weight: 700; fill: {TEXT}; }}
    .d {{ font-size: 13px; fill: {MUTED}; }}
    .f {{ opacity: 0; animation: in .5s ease-out forwards; }}
    @keyframes in {{ from {{ opacity: 0; transform: translateX(-6px); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  </style>"""


def frame(w: int, h: int, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{defs(w, h)}
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>
  <rect width="{w}" height="3" fill="url(#g)" clip-path="url(#c)"/>
{body}
</svg>
"""


def stats_card(user: dict, years: list[dict]) -> str:
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    last = user["contributionsCollection"]
    total = sum(y["contributionCalendar"]["totalContributions"] for y in years)
    rows = [
        ("Contributions (all time)", fmt(total)),
        ("Contributions (last year)", fmt(last["contributionCalendar"]["totalContributions"])),
        ("Commits (last year)", fmt(last["totalCommitContributions"])),
        ("Pull requests", fmt(user["pullRequests"]["totalCount"])),
        ("Public repositories", fmt(user["repositories"]["totalCount"])),
        ("Stars earned", fmt(stars)),
    ]
    body = '  <text x="25" y="40" class="t">GitHub stats</text>\n'
    for i, (label, value) in enumerate(rows):
        y = 75 + i * 25
        body += (
            f'  <g class="f" style="animation-delay:{150 + i * 120}ms">'
            f'<circle cx="31" cy="{y - 5}" r="4" fill="url(#g)"/>'
            f'<text x="45" y="{y}" class="l">{label}</text>'
            f'<text x="390" y="{y}" class="v" text-anchor="end">{value}</text></g>\n'
        )
    since = user["createdAt"][:4]
    body += f'  <text x="390" y="40" class="d" text-anchor="end">since {since}</text>\n'
    return frame(415, 230, body)


def langs_card(user: dict) -> str:
    sizes: dict[str, list] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name, color = edge["node"]["name"], edge["node"]["color"] or MUTED
            entry = sizes.setdefault(name, [0, color])
            entry[0] += edge["size"]
    # Markup / config languages say little about what I write.
    for skip in ("HTML", "CSS", "SCSS", "Makefile", "Dockerfile", "Jupyter Notebook"):
        sizes.pop(skip, None)
    top = sorted(sizes.items(), key=lambda kv: kv[1][0], reverse=True)[:8]
    total = sum(s for _, (s, _) in top) or 1

    w = 360
    bar_w = w - 50
    body = '  <text x="25" y="40" class="t">Most used languages</text>\n'
    body += f'  <clipPath id="bar"><rect x="25" y="58" width="{bar_w}" height="10" rx="5"/></clipPath>\n'
    body += '  <g clip-path="url(#bar)" style="transform-origin:25px 0;animation:grow .9s ease-out">\n'
    x = 25.0
    for name, (size, color) in top:
        seg = bar_w * size / total
        body += f'    <rect x="{x:.2f}" y="58" width="{seg + 0.5:.2f}" height="10" fill="{color}"/>\n'
        x += seg
    body += "  </g>\n"
    for i, (name, (size, color)) in enumerate(top):
        col, row = i % 2, i // 2
        cx, cy = 25 + col * 160, 98 + row * 26
        body += (
            f'  <g class="f" style="animation-delay:{300 + i * 90}ms">'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{color}"/>'
            f'<text x="{cx + 16}" y="{cy}" class="v">{escape(name)}</text>'
            f'<text x="{cx + 145}" y="{cy}" class="d" text-anchor="end">{100 * size / total:.1f}%</text></g>\n'
        )
    return frame(w, 230, body)


def wrap(text: str, width: int, lines: int) -> list[str]:
    out, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > width:
            out.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1].rstrip(".,") + "…"
    return out


def repo_card(repo: dict) -> str:
    desc = repo["description"] or "Work in progress."
    body = (
        '  <path transform="translate(25 25)" fill="url(#g)" d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/>\n'
        f'  <text x="50" y="38" class="t" style="font-size:16px">{escape(repo["name"])}</text>\n'
    )
    for i, line in enumerate(wrap(desc, 58, 3)):
        body += f'  <text x="25" y="{68 + i * 19}" class="d">{escape(line)}</text>\n'
    lang = repo["primaryLanguage"]
    meta = ""
    if lang:
        meta += (
            f'<circle cx="31" cy="131" r="6" fill="{lang["color"] or MUTED}"/>'
            f'<text x="44" y="136" class="l">{escape(lang["name"])}</text>'
        )
    meta += f'<text x="400" y="136" class="l" text-anchor="end">★ {repo["stargazerCount"]}</text>'
    body += f"  {meta}\n"
    return frame(425, 160, body)


USER_QUERY = """
query($login: String!) {
  user(login: $login) {
    name createdAt
    pullRequests { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}"""

YEAR_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) { contributionCalendar { totalContributions } }
  }
}"""

REPO_QUERY = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    name description stargazerCount primaryLanguage { name color }
  }
}"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    user = gql(USER_QUERY, login=USER)["user"]

    years = []
    for year in range(int(user["createdAt"][:4]), dt.date.today().year + 1):
        data = gql(
            YEAR_QUERY, login=USER,
            **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"},
        )
        years.append(data["user"]["contributionsCollection"])

    (OUT / "stats.svg").write_text(stats_card(user, years))
    (OUT / "languages.svg").write_text(langs_card(user))
    for owner, name in FEATURED:
        repo = gql(REPO_QUERY, owner=owner, name=name)["repository"]
        (OUT / f"repo-{name}.svg").write_text(repo_card(repo))
    print(f"wrote cards to {OUT}")


if __name__ == "__main__":
    main()
