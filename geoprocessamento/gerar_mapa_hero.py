"""Gera o desenho da hidrografia real de Niterói usado no topo do portfólio.

Lê bacias-data.js (hidrografia e contexto do Mapa 6, em UTM 23S), converte para um
quadro de 560 x 540, simplifica as linhas (Douglas-Peucker) e imprime o SVG interno
e a posição dos pontos de destaque. Uso:  python geoprocessamento/gerar_mapa_hero.py
"""
import json, math, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
txt = (RAIZ / "bacias-data.js").read_text(encoding="utf-8")
D = json.loads(txt[txt.index("=") + 1:].rstrip().rstrip(";"))

W, H = 560, 540
X0, X1, Y0, Y1 = 692400, 711900, 7458000, 7471500  # mesma extensão do mapa interativo
S = 486 / (X1 - X0)
OX = (W - (X1 - X0) * S) / 2
OY = 92

def px(e, n):
    return (OX + (e - X0) * S, OY + (Y1 - n) * S)

def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-9
    idx, dmax = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / norm
        if d > dmax:
            idx, dmax = i, d
    if dmax > eps:
        return rdp(pts[: idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]

def path(lista, eps, fechar=False):
    out = []
    for flat in lista:
        pts = [px(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
        pts = rdp(pts, eps)
        if len(pts) < 2:
            continue
        out.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + ("Z" if fechar else ""))
    return "".join(out)

mar = path(D["ctx"]["mar"], 1.3, True)
viz = path(D["ctx"]["vizinhos"], 1.3, True)
rede = path(D["lines"], 0.9)

svg = f'''<svg class="rv" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs><clipPath id="rvclip"><rect x="0" y="{OY}" width="{W}" height="{(Y1-Y0)*S:.1f}" rx="6"/></clipPath>
<filter id="rvglow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="2.4"/></filter></defs>
<g>
<path class="rv-viz" d="{viz}"/>
<path class="rv-mar" d="{mar}"/>
<path class="rv-glow" filter="url(#rvglow)" d="{rede}"/>
<path class="rv-net" pathLength="100" d="{rede}"/>
</g></svg>'''

alvos = {"Bacia do Rio Icaraí": "icarai", "Bacia do Rio Pendotiba": "pendotiba", "Bacia de Piratininga": "piratininga"}
pts = {alvos[b["nome"]]: tuple(round(v) for v in px(b["e"], b["n"])) for b in D["bacias"] if b["nome"] in alvos}
(RAIZ / "geoprocessamento" / "mapa-hero-niteroi.svg").write_text(svg.replace('class="rv"', 'xmlns="http://www.w3.org/2000/svg" class="rv"'), encoding="utf-8")
print(json.dumps({"pontos": pts, "bytes": len(svg)}))
