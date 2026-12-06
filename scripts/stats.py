"""Gera stats.svg: estatísticas do GitHub no estilo terminal (neofetch).

Roda no GitHub Actions uma vez por dia. Usa só a biblioteca padrão do Python.
Variáveis de ambiente: GITHUB_TOKEN (obrigatória), GH_USER (opcional).
"""
import json
import os
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = os.environ.get("GH_USER", "GabrielaSilvaz")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("STATS_OUT", "stats.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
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
}
"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"Erro da API do GitHub: {data['errors']}")
    u = data["data"]["user"]
    cc = u["contributionsCollection"]
    langs = {}
    stars = 0
    for repo in u["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            langs.setdefault(name, [0, e["node"]["color"] or "#8b949e"])
            langs[name][0] += e["size"]
    return {
        "repos": u["repositories"]["totalCount"],
        "stars": stars,
        "followers": u["followers"]["totalCount"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "contribs": cc["contributionCalendar"]["totalContributions"],
        "since": u["createdAt"][:4],
        "langs": sorted(((n, s, c) for n, (s, c) in langs.items()), key=lambda x: -x[1]),
    }


ART = [
    "   ▄▄▄▄▄▄▄▄▄   ",
    "  █ ▄▄▄▄▄▄▄ █  ",
    "  █ █ &gt;_  █ █  ",
    "  █ █     █ █  ",
    "  █ ▀▀▀▀▀▀▀ █  ",
    "   ▀▀▀▀█▀▀▀▀   ",
    "    ▄▄▄█▄▄▄    ",
]


def render(s):
    W = 900
    green = "#00ff41"
    rows = [
        ("os", "GitHub"),
        ("desde", s["since"]),
        ("repos", str(s["repos"])),
        ("estrelas", str(s["stars"])),
        ("seguidores", str(s["followers"])),
        ("commits", f"{s['commits']} (último ano)"),
        ("pull requests", str(s["prs"])),
        ("issues", str(s["issues"])),
        ("contribuições", f"{s['contribs']} (último ano)"),
    ]
    top = s["langs"][:6]
    total = sum(x[1] for x in top) or 1

    LH = 26
    y0 = 82
    info_x = 300
    H = y0 + LH * (len(rows) + 2) + 40 + (LH * ((len(top) + 1) // 2) if top else 0) + 10

    out = []
    # prompt line
    cmd = "neofetch"
    pct = len(cmd) / (len("gabi@matrix:~$ ") + len(cmd)) * 100
    out.append(
        f'<text x="32" y="{y0 - 8}" class="a" style="animation:show .01s .3s both, typ .5s steps({len(cmd)}) .6s both">'
        f'<tspan class="u">gabi@matrix</tspan><tspan class="p">:~$ </tspan><tspan class="c">{cmd}</tspan></text>'
    )
    d = 1.3
    # ascii art
    for i, line in enumerate(ART):
        out.append(f'<text x="40" y="{y0 + 34 + i * 22}" class="art a" style="animation-delay:{d:.2f}s">{line}</text>')
    # header
    hy = y0 + 22
    out.append(f'<text x="{info_x}" y="{hy}" class="a" style="animation-delay:{d:.2f}s"><tspan class="u">gabi</tspan><tspan class="p">@</tspan><tspan class="u">matrix</tspan></text>')
    out.append(f'<text x="{info_x}" y="{hy + LH - 6}" class="p a" style="animation-delay:{d:.2f}s">{"─" * 26}</text>')
    for i, (k, v) in enumerate(rows):
        d += 0.12
        y = hy + LH * (i + 1) + 14
        out.append(
            f'<text x="{info_x}" y="{y}" class="a" style="animation-delay:{d:.2f}s">'
            f'<tspan class="k">{escape(k)}</tspan><tspan class="p">: </tspan><tspan class="o">{escape(v)}</tspan></text>'
        )
    # languages bar
    by = hy + LH * (len(rows) + 1) + 26
    d += 0.2
    if top:
        bx, bw = 32, W - 64
        out.append(f'<g class="a" style="animation-delay:{d:.2f}s"><clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">')
        x = bx
        for name, size, color in top:
            w = bw * size / total
            out.append(f'<rect x="{x:.1f}" y="{by}" width="{w + 0.5:.1f}" height="10" fill="{color}"/>')
            x += w
        out.append("</g></g>")
        for i, (name, size, color) in enumerate(top):
            col, row = i % 2, i // 2
            lx = 40 + col * 420
            ly = by + 36 + row * LH
            out.append(
                f'<g class="a" style="animation-delay:{d + 0.1 * (i + 1):.2f}s"><circle cx="{lx}" cy="{ly - 5}" r="5" fill="{color}"/>'
                f'<text x="{lx + 14}" y="{ly}"><tspan class="o">{escape(name)}</tspan><tspan class="p"> {size / total * 100:.1f}%</tspan></text></g>'
            )

    stamp = datetime.now(timezone.utc).strftime("%d/%m/%Y")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Estatísticas do GitHub de {USER}">
<defs><clipPath id="clip"><rect width="{W}" height="{H}" rx="6"/></clipPath></defs>
<style>
  text {{ font-family: 'Share Tech Mono','JetBrains Mono','Fira Code',Consolas,'Courier New',monospace; font-size:17px; white-space:pre; }}
  .u {{ fill:{green}; font-weight:700; }}
  .k {{ fill:{green}; font-weight:700; }}
  .p {{ fill:#9198a1; }}
  .c {{ fill:#f0f6fc; }}
  .o {{ fill:#d1d7e0; }}
  .art {{ fill:{green}; font-size:18px; }}
  .a {{ animation: show .01s linear both; }}
  @keyframes show {{ from {{ opacity:0 }} to {{ opacity:1 }} }}
  @keyframes typ {{ 0% {{ clip-path: inset(0 {pct:.2f}% 0 0) }} 100% {{ clip-path: inset(0 0 0 0) }} }}
</style>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="#151b23"/>
  <rect width="{W}" height="36" fill="#0d1117"/>
  <line x1="0" y1="36" x2="{W}" y2="36" stroke="#3d444d"/>
  <circle cx="22" cy="18" r="6" fill="#ff5f57"/>
  <circle cx="42" cy="18" r="6" fill="#febc2e"/>
  <circle cx="62" cy="18" r="6" fill="#28c840"/>
  <text x="{W / 2}" y="23" text-anchor="middle" style="font-size:13px" fill="#9198a1">gabi@matrix: ~ — neofetch</text>
  <text x="{W - 16}" y="23" text-anchor="end" style="font-size:12px" fill="#656c76">atualizado {stamp}</text>
  {"".join(out)}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="#3d444d"/>
</svg>
'''
    return svg


if __name__ == "__main__":
    if os.environ.get("STATS_DEMO"):
        stats = {"repos": 12, "stars": 3, "followers": 6, "commits": 98, "prs": 4, "issues": 2,
                 "contribs": 127, "since": "2024",
                 "langs": [("HTML", 52000, "#e34c26"), ("Python", 41000, "#3572A5"), ("CSS", 18000, "#663399"),
                           ("JavaScript", 9000, "#f1e05a"), ("C++", 4000, "#f34b7d")]}
    else:
        stats = fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(stats))
    print(f"{OUT} gerado")
