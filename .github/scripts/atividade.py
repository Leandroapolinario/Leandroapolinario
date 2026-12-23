"""Gera o gráfico de atividade do perfil (dist/atividade.svg e versão para celular)."""
import html, json, os, sys, urllib.request

BG, BORDA, TEXTO, SUAVE, ROXO, ROSA = "#0B0714", "#4C1D95", "#F3E8FF", "#B9A5DB", "#C084FC", "#F472B6"
QUERY = """query($u:String!){user(login:$u){contributionsCollection{
 totalCommitContributions totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions
 contributionCalendar{totalContributions weeks{contributionDays{contributionCount weekday}}}
 commitContributionsByRepository(maxRepositories:20){repository{nameWithOwner isPrivate} contributions{totalCount}}
 pullRequestContributionsByRepository(maxRepositories:20){repository{nameWithOwner isPrivate} contributions{totalCount}}}}}"""


def buscar(usuario, token):
    corpo = json.dumps({"query": QUERY, "variables": {"u": usuario}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", corpo, {"Authorization": f"bearer {token}"})
    dados = json.load(urllib.request.urlopen(req, timeout=30))
    if dados.get("errors"):
        sys.exit(str(dados["errors"]))
    return dados["data"]["user"]["contributionsCollection"]


def t(x, y, s, z=17, f=TEXTO, w=400, a="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{z}" fill="{f}" font-weight="{w}" text-anchor="{a}">{html.escape(str(s))}</text>'


def calendario(c, x, y, largura):
    semanas = c["contributionCalendar"]["weeks"][-53:]
    passo = largura / len(semanas)
    pico = max([d["contributionCount"] for s in semanas for d in s["contributionDays"]] + [1])
    o = ""
    for i, s in enumerate(semanas):
        for d in s["contributionDays"]:
            n = d["contributionCount"]
            cor = "#1D1233" if not n else ["#6D28D9", "#9333EA", "#C084FC", "#F0ABFC"][min(3, int(4 * (n - 1) / pico))]
            o += f'<rect x="{x+i*passo:.1f}" y="{y+d["weekday"]*passo:.1f}" width="{passo*.8:.1f}" height="{passo*.8:.1f}" rx="{passo*.18:.1f}" fill="{cor}"/>'
    return o, passo * 7


def radar(c, cx, cy, r):
    v = [c["totalPullRequestReviewContributions"], c["totalIssueContributions"], c["totalPullRequestContributions"], c["totalCommitContributions"]]
    soma = sum(v) or 1
    p = [n / soma for n in v]
    maior = max(p) or 1
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    pts = [(cx + dx * r * max(.05, q / maior), cy + dy * r * max(.05, q / maior)) for (dx, dy), q in zip(dirs, p)]
    lista = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    o = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r*k:.1f}" fill="none" stroke="{BORDA}" opacity=".6"/>' for k in (.33, .66, 1))
    o += f'<path d="M{cx} {cy-r}V{cy+r}M{cx-r} {cy}H{cx+r}" stroke="#7C3AED" stroke-width="3" stroke-linecap="round"/>'
    o += f'<g class="r"><polygon points="{lista}" fill="{ROSA}" fill-opacity=".38" stroke="{ROSA}" stroke-width="3" stroke-linejoin="round"/></g>'
    o += "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6" fill="#fff" stroke="{ROSA}" stroke-width="3"/>' for a, b in pts)
    pos = [(cx, cy - r - 34, "middle"), (cx + r + 14, cy - 4, "start"), (cx, cy + r + 28, "middle"), (cx - r - 14, cy - 4, "end")]
    for (x, y, a), q, nome in zip(pos, p, ["revisões", "issues", "pull requests", "commits"]):
        o += t(x, y, f"{round(q*100)}%", 20, TEXTO, 700, a) + t(x, y + 20, nome, 16, SUAVE, 400, a)
    return o


def repositorios(c):
    soma = {}
    for chave in ("commitContributionsByRepository", "pullRequestContributionsByRepository"):
        for item in c[chave]:
            if not item["repository"]["isPrivate"]:
                nome = item["repository"]["nameWithOwner"]
                soma[nome] = soma.get(nome, 0) + item["contributions"]["totalCount"]
    return [n.split("/")[1] for n, _ in sorted(soma.items(), key=lambda k: -k[1])]


def lista(c, x, y, limite):
    nomes = repositorios(c)
    o = t(x, y, "Contribuí em", 20, TEXTO, 700)
    for i, n in enumerate(nomes[:4]):
        n = n if len(n) <= limite else n[: limite - 1] + "…"
        o += f'<circle cx="{x+5}" cy="{y+31+i*32}" r="5" fill="{ROXO}"/>' + t(x + 20, y + 37 + i * 32, n, 17, ROXO, 600)
    if len(nomes) > 4:
        resto = len(nomes) - 4
        o += t(x + 20, y + 37 + 4 * 32, f"e em mais {resto} repositório" + ("s" if resto > 1 else ""), 16, SUAVE)
    return o


def salvar(nome, w, h, corpo):
    estilo = ".r{animation:r 4s ease-in-out infinite}@keyframes r{50%{opacity:.55}}@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    with open(nome, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" font-family="\'Segoe UI\',Helvetica,Arial,sans-serif"><title>Atividade no GitHub no último ano</title><style>{estilo}</style><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="{BG}" stroke="{BORDA}" stroke-width="2"/>{corpo}</svg>\n')


def desenhar(c, pasta):
    os.makedirs(pasta, exist_ok=True)
    total = f'{c["contributionCalendar"]["totalContributions"]} contribuições no último ano'
    g, alt = calendario(c, 32, 72, 940)
    y = 72 + alt + 24
    corpo = t(32, 46, total, 22, TEXTO, 700) + g + f'<path d="M1 {y:.0f}H999" stroke="{BORDA}" stroke-width="2"/>'
    corpo += lista(c, 32, y + 54, 36) + radar(c, 720, y + 166, 96)
    salvar(f"{pasta}/atividade.svg", 1000, round(y + 334), corpo)
    g, alt = calendario({"contributionCalendar": {"weeks": c["contributionCalendar"]["weeks"][-27:]}}, 24, 92, 440)
    y = 92 + alt + 22
    corpo = t(24, 46, total, 22, TEXTO, 700) + t(24, 72, "calendário dos últimos seis meses", 16, SUAVE) + g + f'<path d="M1 {y:.0f}H479" stroke="{BORDA}" stroke-width="2"/>'
    corpo += radar(c, 240, y + 166, 92) + lista(c, 24, y + 350, 38)
    salvar(f"{pasta}/atividade-mobile.svg", 480, round(y + 540), corpo)


if __name__ == "__main__":
    desenhar(buscar(os.environ["USUARIO"], os.environ["GITHUB_TOKEN"]), "dist")
