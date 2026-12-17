"""Desenha a prancha A4 (paisagem) do estudo do coletor a partir de coletor_itaipu.py.
Uso: python prancha_coletor.py PASTA_COM_geom.pkl_e_resultados.json SAIDA_SEM_EXTENSAO"""
import sys, json, pickle, pathlib
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from shapely.geometry import box
from shapely.ops import unary_union
D = pathlib.Path(sys.argv[1]); OUT = sys.argv[2]
G = pickle.load(open(D / "geom.pkl", "rb")); R = json.load(open(D / "resultados.json"))
RAIZ = pathlib.Path(__file__).resolve().parent
hid = json.load(open(RAIZ / "dados/hidrografia_niteroi_31983.geojson"))
ctx = json.load(open(RAIZ / "dados/contexto_mar_e_vizinhos.json"))
AZ, TEAL, ROSA, AMBAR, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#ff9f0a", "#c9d1da", "#33424f"

def desenha(ax, g, **kw):
    if g.is_empty: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type == "Polygon":
            from matplotlib.path import Path
            from matplotlib.patches import PathPatch
            rings = [p.exterior] + list(p.interiors)
            verts = np.concatenate([np.array(r.coords) for r in rings])
            codes = np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(r.coords) - 2) + [Path.CLOSEPOLY] for r in rings])
            ax.add_patch(PathPatch(Path(verts, codes), fc=kw.get("color"), ec="none", alpha=kw.get("alpha", 1), zorder=kw.get("zorder", 1)))
        elif p.geom_type in ("LineString", "LinearRing"):
            ax.plot(*p.xy, **kw)

fig = plt.figure(figsize=(11.69, 8.27), facecolor="white")
fig.add_artist(Rectangle((0.012, 0.015), 0.976, 0.97, fill=False, ec=INK, lw=1.2, transform=fig.transFigure))
fig.text(0.025, 0.955, "ESTUDO DE ALTERNATIVA LOCACIONAL · COLETOR-TRONCO DE ESGOTO", fontsize=12.5, weight="bold", color="#14202b")
fig.text(0.025, 0.928, "Estrada Francisco da Cruz Nunes (PV-01) → ETE Itaipu · Niterói / RJ · exercício de portfólio com demanda fictícia", fontsize=8.6, color=INK)
fig.text(0.975, 0.955, "SIRGAS 2000 / UTM 23S (EPSG:31983)", fontsize=7.8, ha="right", color=INK)
fig.text(0.975, 0.932, "Prancha 01/03 · A4 paisagem", fontsize=7.8, ha="right", color=INK)

ax = fig.add_axes([0.025, 0.07, 0.62, 0.84]); ax.set_aspect("equal")
u = unary_union([G["A"], G["B"]]); x0, y0, x1, y1 = u.buffer(450).bounds
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
ax.set_facecolor("#f4f7fa")
for a in ctx["mar"]:
    xs, ys = zip(*a); ax.fill(xs, ys, color="#cfe6fb", lw=0, zorder=1)
for l in G["lagoas"]: ax.fill(*l.exterior.xy, color="#cfe6fb", lw=0, zorder=1)
for c in G.get("canais", []): ax.plot(*c.xy, color=AZ, lw=1.6, zorder=5)
for v in G["vias"]:
    ax.plot(*v.xy, color=CINZA, lw=.5, zorder=2, solid_capstyle="round")
desenha(ax, G["app"], color=AMBAR, alpha=.22, lw=0, zorder=3)
for r in G["rios"]: ax.plot(*r.xy, color=AZ, lw=.9, zorder=4)
for l in G["lagoas"]: ax.plot(*l.exterior.xy, color=AZ, lw=1, zorder=4)
desenha(ax, G["A"], color=ROSA, lw=2.4, ls=(0, (5, 3)), zorder=6)
desenha(ax, G["B"], color=TEAL, lw=2.8, zorder=7)
for (x, y), t, dx, dy in ((G["pv"], "PV-01", -40, 60), (G["ete"], "ETE Itaipu", 60, -70)):
    pass
a0 = G["A"].geoms[0] if hasattr(G["A"], "geoms") else G["A"]
from shapely.ops import linemerge
for nome, g in (("A", G["A"]), ("B", G["B"])):
    pass
pts = {}
for nome, g in (("A", G["A"]),):
    m = linemerge(g) if hasattr(g, "geoms") else g
ini = min([c for c in (G["A"].coords if G["A"].geom_type=="LineString" else [c for p in G["A"].geoms for c in p.coords])], key=lambda c: (c[0]-G["pv"][0])**2+(c[1]-G["pv"][1])**2)
fim = min([c for c in (G["A"].coords if G["A"].geom_type=="LineString" else [c for p in G["A"].geoms for c in p.coords])], key=lambda c: (c[0]-G["ete"][0])**2+(c[1]-G["ete"][1])**2)
for (x, y), t, dx, dy in ((ini, "PV-01", -30, 70), (fim, "ETE Itaipu", 50, -90)):
    ax.plot(x, y, "o", ms=8, mfc="white", mec="#14202b", mew=1.8, zorder=9)
    ax.annotate(t, (x, y), (x + dx, y + dy), fontsize=8, weight="bold", color="#14202b", zorder=10,
                bbox=dict(boxstyle="round,pad=.25", fc="white", ec="#c9d1da"), arrowprops=dict(arrowstyle="-", color="#14202b", lw=.8))
# moldura do detalhe que vira a prancha 02/03 (rede PV-01 a PV-05, primeiros 320 m da Alternativa B)
_dx0, _dy0 = ini[0] - 70, ini[1] - 80
ax.add_patch(Rectangle((_dx0, _dy0), 470, 210, fill=False, ec=ROSA, lw=1.8, zorder=8))
ax.annotate("Detalhe na prancha 02/03:\nrede PV-01 a PV-05", (_dx0 + 470, _dy0 + 105), (_dx0 + 640, _dy0 + 330), fontsize=7.4, weight="bold", color="#14202b", zorder=10,
            bbox=dict(boxstyle="round,pad=.25", fc="white", ec=ROSA), arrowprops=dict(arrowstyle="-", color=ROSA, lw=1))
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_color(INK); s.set_linewidth(1)
# escala gráfica (500 m) e norte
sx, sy = x0 + (x1 - x0) * .04, y0 + (y1 - y0) * .045
for i in range(5):
    ax.add_patch(Rectangle((sx + i * 100, sy), 100, 14, fc=("#14202b" if i % 2 == 0 else "white"), ec="#14202b", lw=.8, zorder=11))
ax.text(sx, sy + 26, "0", fontsize=7, zorder=11); ax.text(sx + 500, sy + 26, "500 m", fontsize=7, ha="center", zorder=11)
nx, ny = x1 - (x1 - x0) * .06, y1 - (y1 - y0) * .10
ax.annotate("", (nx, ny + 150), (nx, ny - 20), arrowprops=dict(arrowstyle="-|>", color="#14202b", lw=1.6), zorder=11)
ax.text(nx, ny + 185, "N", ha="center", weight="bold", fontsize=10, zorder=11)

# coluna direita
fig.text(0.665, 0.895, "Localização · Niterói", fontsize=7.8, weight="bold", color="#14202b")
ai = fig.add_axes([0.665, 0.745, 0.31, 0.145]); ai.set_aspect("equal"); ai.set_facecolor("#cfe6fb")
for f in hid["features"]:
    xs, ys = zip(*f["geometry"]["coordinates"]); ai.plot(xs, ys, color=AZ, lw=.4)
for a in ctx["vizinhos"]:
    xs, ys = zip(*a); ai.fill(xs, ys, color="#eef2f6", lw=0)
bx0, by0, bx1, by1 = x0, y0, x1, y1
ai.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec=ROSA, lw=1.4))
ai.set_xticks([]); ai.set_yticks([])
bb = unary_union([box(*f_bounds) for f_bounds in [(692000, 7457000, 712000, 7478000)]]).bounds
ai.set_xlim(bb[0], bb[2]); ai.set_ylim(bb[1], bb[3])
fig.text(0.665, 0.715, "Convenções cartográficas", fontsize=7.8, weight="bold", color="#14202b")
al = fig.add_axes([0.665, 0.585, 0.31, 0.125]); al.axis("off"); al.set_xlim(0, 1); al.set_ylim(0, 1)
itens = [(TEAL, "-", 2.8, "Alternativa B · menor caminho que evita APP"), (ROSA, "--", 2.4, "Alternativa A · menor caminho pelas ruas"),
         (AZ, "-", 1, "Curso d'água (Mapa 6, Plano Diretor 2019)"), (CINZA, "-", 1.2, "Sistema viário (Overture Maps)")]
for i, (c, ls, lw, t) in enumerate(itens):
    y = 0.9 - i * 0.17; al.plot([0, .09], [y, y], color=c, lw=lw, ls=ls); al.text(.12, y, t, va="center", fontsize=7)
al.add_patch(Rectangle((0, .17 - .06), .09, .12, fc=AMBAR, alpha=.3, ec="none")); al.text(.12, .17, "Faixa de APP de 30 m (premissa)", va="center", fontsize=7)
al.plot(.045, -.02, "o", mfc="white", mec="#14202b", ms=5, clip_on=False); al.text(.12, -.02, "PV-01 e ETE (pontos assumidos)", va="center", fontsize=7)
fig.text(0.665, 0.555, "Síntese comparativa", fontsize=7.8, weight="bold", color="#14202b")
A, B = R["A"], R["B"]
rows = [("Critério", "Alt. A", "Alt. B"), ("Extensão (m)", f'{A["L"]:,.0f}'.replace(",", "."), f'{B["L"]:,.0f}'.replace(",", ".")),
        ("Trecho em APP (m)", f'{A["Lapp"]:,.0f}'.replace(",", "."), f'{B["Lapp"]:,.0f}'.replace(",", ".")),
        ("% da extensão em APP", f'{100*A["Lapp"]/A["L"]:.0f}%', f'{100*B["Lapp"]/B["L"]:.0f}%'),
        ("Interferências em APP", str(A["n_int"]), str(B["n_int"])), ("Travessias de curso d'água", str(A["cruz"]), str(B["cruz"])),
        ("Área em APP (ha) *", f'{A["area_ha"]:.2f}'.replace(".", ","), f'{B["area_ha"]:.2f}'.replace(".", ","))]
at = fig.add_axes([0.665, 0.34, 0.31, 0.205]); at.axis("off")
tb = at.table(cellText=rows[1:], colLabels=rows[0], loc="center", cellLoc="left", colWidths=[.52, .24, .24])
tb.auto_set_font_size(False); tb.set_fontsize(7.4); tb.scale(1, 1.35)
for (r_, c_), cell in tb.get_celld().items():
    cell.set_edgecolor("#dfe5ec"); cell.set_linewidth(.6)
    if r_ == 0: cell.set_facecolor("#eef4ff"); cell.set_text_props(weight="bold", color="#14202b")
    elif c_ == 2: cell.set_facecolor("#e8f7f0")
    else: cell.set_facecolor("white")
fig.text(0.665, 0.318, "* Extensão em APP × faixa de obra de 6 m (premissa).", fontsize=6.4, color=INK)
nota = ("Leitura: a Alt. B é %.0f%% mais longa, mas reduz o trecho em APP em %.0f%% e as travessias de curso d'água de %d para %d. "
        "A recomendação, em estudo real, dependeria de topografia, cota de fundo, vazões e consulta ao órgão ambiental." %
        (100 * (B["L"] / A["L"] - 1), 100 * (1 - B["Lapp"] / A["Lapp"]), A["cruz"], B["cruz"]))
import textwrap
fig.text(0.665, 0.29, "\n".join(textwrap.wrap(nota, 62)), fontsize=7, va="top", color="#14202b")
fig.text(0.665, 0.205, "\n".join(textwrap.wrap("Limitações: a hidrografia é a de um mapa de planejamento e inclui trechos canalizados e talvegues sem água permanente, "
         "então a APP aqui é uma triagem conservadora. Sem dados de relevo. PV-01 e ETE são pontos assumidos. Sem responsabilidade técnica.", 62)), fontsize=6.6, va="top", color=INK)
fig.add_artist(Rectangle((0.665, 0.03), 0.31, 0.085, fill=False, ec=INK, lw=.9, transform=fig.transFigure))
fig.text(0.672, 0.095, "Amanda M. Rodrigues", fontsize=9, weight="bold", color="#14202b")
fig.text(0.672, 0.074, "Elaboração: Amanda · estudante de Eng. Ambiental e Sanitária", fontsize=6.8, color=INK)
fig.text(0.672, 0.056, "Fontes: Prefeitura de Niterói (Mapa 6, 2019); Overture Maps (ruas, ODbL)", fontsize=6.8, color=INK)
fig.text(0.672, 0.038, "Demanda fictícia de portfólio · dados reais", fontsize=6.8, color=INK)
fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=300)
print("ok")
