"""Prancha A3 e DXF da drenagem pluvial da gleba. Uso: python prancha_drenagem.py _parc.pkl _dren.pkl _mc.pkl DXF_BASE SAIDA_SEM_EXTENSAO"""
import sys, pickle, math, textwrap, shutil
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, ezdxf
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
P = pickle.load(open(sys.argv[1], "rb")); D = pickle.load(open(sys.argv[2], "rb")); M = pickle.load(open(sys.argv[3], "rb")); OUT = sys.argv[5]
G, APP, ruas, lotes, verde, res = (P[k] for k in ("G", "APP", "ruas", "lotes", "verde", "res")); O = D["out"]; T = D["trechos"]
AZ, TEAL, ROSA, AMBAR, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#ff9f0a", "#c9d1da", "#33424f"
COR = {400: "#0a84ff", 500: "#0f9a6b", 600: "#af52de"}
fmt = lambda v, d=0: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
rios = M["rios"]
def poly(ax, g, **kw):
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type != "Polygon": continue
        rings = [p.exterior] + list(p.interiors)
        ax.add_patch(PathPatch(Path(np.concatenate([np.array(r.coords) for r in rings]), np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(r.coords) - 2) + [Path.CLOSEPOLY] for r in rings])), **kw))
# ---- DXF: base do parcelamento + camadas de drenagem ----
shutil.copy(sys.argv[4], OUT + ".dxf"); doc = ezdxf.readfile(OUT + ".dxf"); msp = doc.modelspace()
for nome, cor in (("DREN-GALERIA-DN400", 5), ("DREN-GALERIA-DN500", 3), ("DREN-GALERIA-DN600", 1), ("DREN-PV", 7), ("DREN-EXUTORIO", 6), ("DREN-TEXTO", 7)): doc.layers.add(nome, color=cor)
nos = {}
for t in T:
    msp.add_lwpolyline([t["a_xy"], t["b_xy"]], dxfattribs={"layer": f"DREN-GALERIA-DN{t['DN_mm']}", "const_width": 0.6})
    mx, my = (t["a_xy"][0] + t["b_xy"][0]) / 2, (t["a_xy"][1] + t["b_xy"][1]) / 2
    ang = math.degrees(math.atan2(t["b_xy"][1] - t["a_xy"][1], t["b_xy"][0] - t["a_xy"][0]))
    msp.add_text(f"{t['id']} DN{t['DN_mm']} {fmt(t['L'],1)} m i={fmt(t['s_pct'],1)}% Q={fmt(t['Q_Ls'])} L/s", height=2.2, rotation=ang, dxfattribs={"layer": "DREN-TEXTO", "insert": (mx, my + 2)})
    for k in ("a_xy", "b_xy"): nos[t[k]] = nos.get(t[k], 0) + 1
for (x, y) in nos: msp.add_circle((x, y), 2.0, dxfattribs={"layer": "DREN-PV"})
for g in O["galerias"]: msp.add_circle(tuple(g["exutorio_xy"]), 4.0, dxfattribs={"layer": "DREN-EXUTORIO"}); msp.add_text(f"Exutorio {g['id']}", height=3, dxfattribs={"layer": "DREN-EXUTORIO", "insert": (g["exutorio_xy"][0] + 5, g["exutorio_xy"][1] + 3)})
doc.saveas(OUT + ".dxf")
# ---- prancha ----
fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
fig.add_artist(Rectangle((0.008, 0.01), 0.984, 0.98, fill=False, ec=INK, lw=1.3, transform=fig.transFigure))
fig.text(0.02, 0.962, "PRÉ-DIMENSIONAMENTO DA DRENAGEM PLUVIAL · GLEBA HIPOTÉTICA EM NITERÓI", fontsize=16, weight="bold", color="#14202b")
fig.text(0.02, 0.937, "Método racional (TR = 10 anos, IDF oficial), galerias nas ruas longitudinais, Manning · nível de triagem, sem topografia de campo, sem responsabilidade técnica", fontsize=10.5, color=INK)
fig.text(0.98, 0.962, "SIRGAS 2000 / UTM 23S (EPSG:31983)", fontsize=9.5, ha="right", color=INK); fig.text(0.98, 0.939, "Prancha 02/02 · A3 paisagem", fontsize=9.5, ha="right", color=INK)
tx = 0.645
ax = fig.add_axes([0.02, 0.06, 0.60, 0.86]); ax.set_aspect("equal"); ax.set_facecolor("#f4f7fa")
bx0, by0, bx1, by1 = G.buffer(55).bounds; ax.set_xlim(bx0, bx1); ax.set_ylim(by0, by1); ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_color(INK); s.set_linewidth(1)
poly(ax, ruas, fc="#e3e9ef", ec="none", zorder=3); poly(ax, verde, fc="#c8ead9", ec="none", zorder=3)
for l in lotes: poly(ax, l, fc="white", ec="#c9d1da", lw=.4, zorder=4)
poly(ax, APP, fc=AMBAR, alpha=.35, ec="none", zorder=5)
for r in rios:
    if r.distance(G) < 300: ax.plot(*r.xy, color=AZ, lw=1.4, alpha=.8, zorder=6)
ax.plot(*G.exterior.xy, color=ROSA, lw=1.8, zorder=7)
for t in T:
    ax.plot([t["a_xy"][0], t["b_xy"][0]], [t["a_xy"][1], t["b_xy"][1]], color=COR[t["DN_mm"]], lw=3.4, solid_capstyle="round", zorder=8)
    mx, my = (t["a_xy"][0] + t["b_xy"][0]) / 2, (t["a_xy"][1] + t["b_xy"][1]) / 2
    dx, dy = t["b_xy"][0] - t["a_xy"][0], t["b_xy"][1] - t["a_xy"][1]; n = math.hypot(dx, dy)
    ax.annotate("", (mx + dx / n * 6, my + dy / n * 6), (mx - dx / n * 6, my - dy / n * 6), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.2), zorder=9)
for (x, y) in {t[k] for t in T for k in ("a_xy", "b_xy")}: ax.plot(x, y, "o", ms=4.5, mfc="white", mec="#14202b", mew=1, zorder=10)
for g in O["galerias"]:
    x, y = g["exutorio_xy"]; ax.plot(x, y, "s", ms=8, mfc=ROSA, mec="white", mew=1.2, zorder=11)
    ax.text(x + 10, y + 8, f"{g['id']}", fontsize=8.5, weight="bold", zorder=12, bbox=dict(boxstyle="round,pad=.15", fc="white", ec=CINZA))
sx, sy = bx0 + 25, by1 - 40
for i in range(5): ax.add_patch(Rectangle((sx + i * 20, sy), 20, 5, fc=("#14202b" if i % 2 == 0 else "white"), ec="#14202b", lw=.8, zorder=11))
ax.text(sx, sy + 9, "0", fontsize=8, zorder=11); ax.text(sx + 100, sy + 9, "100 m", fontsize=8, ha="center", zorder=11)
nx, ny = bx1 - 30, by1 - 60; ax.annotate("", (nx, ny + 28), (nx, ny - 5), arrowprops=dict(arrowstyle="-|>", color="#14202b", lw=1.5), zorder=12); ax.text(nx, ny + 36, "N", ha="center", fontsize=11, weight="bold", zorder=12)
ax.set_title("Galerias por diâmetro; setas brancas = sentido do escoamento, quadrado vermelho = exutório", fontsize=10, loc="left", color="#14202b", weight="bold")
h = [Line2D([0], [0], color=COR[d], lw=3.4) for d in (400, 500, 600)] + [Line2D([0], [0], marker="o", color="w", mfc="white", mec="#14202b", ms=6), Line2D([0], [0], marker="s", color="w", mfc=ROSA, ms=7), Line2D([0], [0], color=AZ, lw=1.4)]
ax.legend(h, ["Galeria DN 400", "Galeria DN 500", "Galeria DN 600", "Poço de visita", "Exutório (lançamento)", "Curso d'água"], loc="lower left", ncol=2, fontsize=8, framealpha=.95, edgecolor=CINZA)
fig.text(tx, 0.915, "1 · Trechos das galerias", fontsize=11, weight="bold", color="#14202b")
t1 = fig.add_axes([tx, 0.585, 0.34, 0.32]); t1.axis("off"); t1.set_xlim(0, 1); t1.set_ylim(0, 1)
cols = [("Trecho", .01, "left"), ("L (m)", .22, "right"), ("A (ha)", .34, "right"), ("C", .43, "right"), ("Q (L/s)", .55, "right"), ("DN", .65, "right"), ("v (m/s)", .77, "right"), ("y/D", .86, "right"), ("Verif.", .98, "right")]
for nm, x, ha in cols: t1.text(x, .965, nm, fontsize=8.2, weight="bold", ha=ha, va="center")
for i, t in enumerate(T):
    y = .90 - i * .082
    t1.add_patch(Rectangle((0, y - .04), 1, .082, fc="#f4f7fa" if i % 2 == 0 else "white", ec="none"))
    vals = [t["id"], fmt(t["L"], 1), fmt(t["A_ha"], 2), fmt(t["C"], 2), fmt(t["Q_Ls"]), str(t["DN_mm"]), fmt(t["v_ms"], 2), fmt(t["yD"], 2), "atende" if t["ok"] else "NÃO"]
    for (nm, x, ha), v in zip(cols, vals): t1.text(x, y, v, fontsize=8, ha=ha, va="center", color="#14202b")
q = O["quantitativos"]
fig.text(tx, 0.615, "2 · Quantitativos e verificação", fontsize=11, weight="bold", color="#14202b")
dn = " · ".join(f"DN {d}: {fmt(m)} m" for d, m in sorted(q["por_DN_m"].items(), key=lambda kv: int(kv[0])))
fig.text(tx, 0.598, "\n".join(textwrap.wrap(f"Extensão de galerias: {fmt(q['extensao_total_m'])} m ({dn}). Poços de visita: cerca de {q['pv_aprox']}. Bocas de lobo (1 a cada 50 m, dos dois lados): cerca de {q['bocas_de_lobo_aprox']}. Vazão máxima: {fmt(O['verificacao']['vazao_maxima_Ls'])} L/s. Os {O['verificacao']['n_trechos']} trechos atendem a velocidade entre 0,75 e 5 m/s e lâmina até 85% do diâmetro.", 92)), fontsize=8.2, va="top", color="#14202b", linespacing=1.5)
fig.text(tx, 0.525, "3 · Premissas adotadas", fontsize=11, weight="bold", color="#14202b")
pr = O["premissas"]
txt = [f"Chuva: equação IDF oficial de Niterói (SGB/CPRM, 2013, estação Horto Florestal, válida de 5 min a 1 h e TR até 100 anos): com TR de 10 anos e 10 min dá {fmt(pr['i_10min_mmh'])} mm/h.",
       "Coeficiente de escoamento: lotes 0,60 · ruas 0,90 · área verde 0,20 · faixa de proteção 0,15 · sobras 0,30. Tempo de entrada de 10 min mais o tempo de percurso na galeria.",
       "Manning com n = 0,013 (concreto), declividade de cada galeria igual à do terreno no modelo de 30 m (mínima 0,5%, máxima 4%; sem greide de projeto), diâmetros comerciais de 400 a 600 mm."]
fig.text(tx, 0.512, "\n".join("\n".join(textwrap.wrap("• " + n_, 105, subsequent_indent="   ")) for n_ in txt), fontsize=7.8, va="top", color="#14202b", linespacing=1.4)
fig.text(tx, 0.395, "4 · O que este resultado sinaliza (e não resolve)", fontsize=11, weight="bold", color=ROSA)
tp = O["terreno"]
import json as _j, pathlib as _p
EX = _j.load(open(_p.Path(__file__).resolve().parent.parent / "estudos/parcelamento-gleba/exutorio-inundacao.json"))
alertas = [f"O terreno cai para o curso d'água: o modelo de 30 m dá cotas de {fmt(tp['cota_min_m'],1)} a {fmt(tp['cota_max_m'],1)} m e declividade média de {fmt(tp['declividade_media_pct'],1)}%. Cada galeria segue a declividade do terreno entre seus extremos, e o fundo no exutório fica a cerca de {fmt(O['profundidade_exutorio_m'],1)} m de profundidade.",
           EX["leitura"],
           "Faltam levantamento de campo, greide das ruas, verificação de sarjetas e bocas de lobo, nível de cheia do rio e estudo de inundação."]
fig.text(tx, 0.382, "\n".join("\n".join(textwrap.wrap("• " + n_, 105, subsequent_indent="   ")) for n_ in alertas), fontsize=7.8, va="top", color="#14202b", linespacing=1.4)
fig.text(tx, 0.215, "5 · Limites", fontsize=11, weight="bold", color="#14202b")
lim = ["Sem curvas de nível, greide das ruas, cadastro de redes, microdrenagem das sarjetas nem verificação de remanso.",
       "A área contribuinte vem das faixas de 62 m ao redor de cada galeria; as bordas da gleba ficam parcialmente fora (cerca de 9%).",
       "Estudo de viabilidade para portfólio, não projeto: TR, coeficientes e tempo de entrada devem seguir o manual de drenagem do município."]
fig.text(tx, 0.202, "\n".join("\n".join(textwrap.wrap("• " + n_, 105, subsequent_indent="   ")) for n_ in lim), fontsize=7.8, va="top", color="#14202b", linespacing=1.4)
fig.text(tx, 0.045, "Fontes: Overture Maps · Prefeitura de Niterói, Mapa 6 (2019) · Copernicus GLO-30 ·\nSGB/CPRM, Equações IDF de Niterói (2013).\nCálculo: Python (shapely, ezdxf). Autora: Amanda Marcelie\nEstudante de Eng. Ambiental e Sanitária e de Agrimensura · exercício de portfólio.", fontsize=7.2, color=INK, linespacing=1.4)
fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=200); print("ok")
