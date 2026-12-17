"""Gera DXF (camadas) e prancha A3 do pré-projeto de parcelamento. Uso: python prancha_parcelamento.py _parc.pkl _mc.pkl SAIDA_SEM_EXTENSAO"""
import sys, pickle, math, pathlib
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, ezdxf
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.geometry import box
P = pickle.load(open(sys.argv[1], "rb")); M = pickle.load(open(sys.argv[2], "rb")); OUT = sys.argv[3]
G, APP, ruas, lotes, V, lados, res, verde, sobras = (P[k] for k in ("G", "APP", "ruas", "lotes", "V", "lados", "res", "verde", "sobras"))
AZ, TEAL, ROSA, AMBAR, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#ff9f0a", "#c9d1da", "#33424f"
vias = [v[2] if isinstance(v, tuple) else v for v in M["vias"]]; rios = M["rios"]
fmt = lambda v, d=0: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
qa = res["quadro_areas"]; gl = res["gleba"]
parts = lambda g: [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon"]
def poly(ax, g, **kw):
    for p in parts(g):
        rings = [p.exterior] + list(p.interiors)
        ax.add_patch(PathPatch(Path(np.concatenate([np.array(r.coords) for r in rings]), np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(r.coords) - 2) + [Path.CLOSEPOLY] for r in rings])), **kw))
# ---------------- DXF ----------------
doc = ezdxf.new("R2010"); doc.units = 6; msp = doc.modelspace()
for nome, cor in (("GLEBA-LIMITE", 1), ("GLEBA-VERTICES", 7), ("GLEBA-AZIMUTE-DISTANCIA", 8), ("APP-30M", 40), ("HIDROGRAFIA", 5), ("VIA-EXISTENTE", 9), ("RUAS", 8), ("LOTES", 3), ("LOTES-NUMERO", 7), ("AREA-VERDE", 94), ("TEXTO", 7), ("PRANCHA-MOLDURA", 7), ("PRANCHA-CARIMBO", 7)): doc.layers.add(nome, color=cor)
pl = lambda g, lay, close=True: msp.add_lwpolyline(list(g.coords)[:-1] if close else list(g.coords), close=close, dxfattribs={"layer": lay})
pl(G.exterior, "GLEBA-LIMITE")
for p in parts(APP): pl(p.exterior, "APP-30M")
for p in parts(ruas): pl(p.exterior, "RUAS"); [pl(i, "RUAS") for i in p.interiors]
for p in parts(verde): pl(p.exterior, "AREA-VERDE")
for n, l in enumerate(lotes, 1):
    pl(l.exterior, "LOTES"); c = l.representative_point()
    msp.add_text(str(n), height=2.2, dxfattribs={"layer": "LOTES-NUMERO", "insert": (c.x - 1.5, c.y - 1)})
_fr = G.buffer(60).envelope
for r in rios:
    c_ = r.intersection(_fr)
    for g_ in (c_.geoms if hasattr(c_, "geoms") else [c_]):
        if g_.geom_type == "LineString" and not g_.is_empty: pl(g_, "HIDROGRAFIA", close=False)
for v in vias:
    c_ = v.intersection(_fr)
    for g_ in (c_.geoms if hasattr(c_, "geoms") else [c_]):
        if g_.geom_type == "LineString" and not g_.is_empty: pl(g_, "VIA-EXISTENTE", close=False)
for i, (x, y) in enumerate(V):
    msp.add_circle((x, y), 1.2, dxfattribs={"layer": "GLEBA-VERTICES"}); msp.add_text(f"V{i+1}", height=3.5, dxfattribs={"layer": "GLEBA-VERTICES", "insert": (x + 2, y + 2)})
for l in lados:
    i = int(l["de"][1:]) - 1; (x0, y0), (x1, y1) = V[i], V[(i + 1) % len(V)]
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0)); ang = ang + 180 if ang > 90 or ang < -90 else ang
    msp.add_text(f"{l['az_dms']} · {fmt(l['L'],2)} m", height=3, rotation=ang, dxfattribs={"layer": "GLEBA-AZIMUTE-DISTANCIA", "insert": ((x0 + x1) / 2, (y0 + y1) / 2)})
x0, y0, x1, y1 = G.buffer(60).bounds
msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "PRANCHA-MOLDURA"})
msp.add_text("PRE-DIMENSIONAMENTO DE PARCELAMENTO (NIVEL DE TRIAGEM) - GLEBA HIPOTETICA - SEM RESPONSABILIDADE TECNICA - Amanda M. Rodrigues", height=4, dxfattribs={"layer": "PRANCHA-CARIMBO", "insert": (x0 + 5, y0 - 12)})
msp.add_text(f"Area da gleba {fmt(res['gleba']['area_m2'],2)} m2 | {res['lotes']['n']} lotes | SIRGAS 2000 / UTM 23S (EPSG:31983)", height=3.5, dxfattribs={"layer": "TEXTO", "insert": (x0 + 5, y0 - 20)})
doc.saveas(OUT + ".dxf")
# ---------------- prancha A3 ----------------
fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
fig.add_artist(Rectangle((0.008, 0.01), 0.984, 0.98, fill=False, ec=INK, lw=1.3, transform=fig.transFigure))
fig.text(0.02, 0.962, "PRÉ-DIMENSIONAMENTO DE PARCELAMENTO · GLEBA HIPOTÉTICA EM NITERÓI", fontsize=16, weight="bold", color="#14202b")
fig.text(0.02, 0.937, "Poligonal, faixa de proteção do curso d'água, arruamento e lotes · nível de triagem, localização ilustrativa, sem responsabilidade técnica", fontsize=10.5, color=INK)
fig.text(0.98, 0.962, "SIRGAS 2000 / UTM 23S (EPSG:31983)", fontsize=9.5, ha="right", color=INK); fig.text(0.98, 0.939, "Prancha 01/02 · A3 paisagem", fontsize=9.5, ha="right", color=INK)
tx = 0.645
ax = fig.add_axes([0.02, 0.06, 0.60, 0.86]); ax.set_aspect("equal"); ax.set_facecolor("#f4f7fa")
bx0, by0, bx1, by1 = G.buffer(55).bounds; ax.set_xlim(bx0, bx1); ax.set_ylim(by0, by1); ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_color(INK); s.set_linewidth(1)
for v in vias:
    if v.distance(G) < 300: ax.plot(*v.xy, color="#aab4bf", lw=1.6, zorder=2, solid_capstyle="round")
poly(ax, ruas, fc="#e3e9ef", ec="none", zorder=3)
poly(ax, verde, fc="#c8ead9", ec="#0f9a6b", lw=.8, zorder=4)
for l in lotes: poly(ax, l, fc="white", ec="#9aa7b4", lw=.45, zorder=4)
poly(ax, APP, fc=AMBAR, alpha=.38, ec="none", zorder=5)
for r in rios:
    if r.distance(G) < 300: ax.plot(*r.xy, color=AZ, lw=1.6, zorder=6)
ax.plot(*G.exterior.xy, color=ROSA, lw=2.4, zorder=7)
for i, (x, y) in enumerate(V):
    ax.plot(x, y, "o", ms=6, mfc="white", mec="#14202b", mew=1.4, zorder=9)
    cx, cy = G.centroid.coords[0]; d = math.hypot(x - cx, y - cy); ax.text(x + (x - cx) / d * 14, y + (y - cy) / d * 14, f"V{i+1}", fontsize=9, weight="bold", ha="center", va="center", zorder=10, bbox=dict(boxstyle="round,pad=.15", fc="white", ec=CINZA))
c = verde.representative_point(); ax.text(c.x, c.y, "Área verde\ne de lazer", fontsize=7.5, ha="center", va="center", color="#0b6e4d", zorder=8, weight="bold")
ax.text(bx0 + 10, by0 + 12, "Curso d'água (Mapa 6, Niterói)", fontsize=8, color=AZ, zorder=9)
sx, sy = bx0 + 25, by1 - 40
for i in range(5): ax.add_patch(Rectangle((sx + i * 20, sy), 20, 5, fc=("#14202b" if i % 2 == 0 else "white"), ec="#14202b", lw=.8, zorder=11))
ax.text(sx, sy + 9, "0", fontsize=8, zorder=11); ax.text(sx + 100, sy + 9, "100 m", fontsize=8, ha="center", zorder=11)
nx, ny = bx1 - 30, by1 - 60; ax.annotate("", (nx, ny + 28), (nx, ny - 5), arrowprops=dict(arrowstyle="-|>", color="#14202b", lw=1.5), zorder=12); ax.text(nx, ny + 36, "N", ha="center", fontsize=11, weight="bold", zorder=12)
h = [Line2D([0], [0], color=ROSA, lw=2.4), Rectangle((0, 0), 1, 1, fc="white", ec="#9aa7b4"), Rectangle((0, 0), 1, 1, fc="#e3e9ef"), Rectangle((0, 0), 1, 1, fc="#c8ead9", ec=TEAL), Rectangle((0, 0), 1, 1, fc=AMBAR, alpha=.45), Line2D([0], [0], color=AZ, lw=1.6)]
fig.legend(h, ["Limite da gleba (poligonal)", f"Lotes ({res['lotes']['n']})", "Ruas de 12 m", "Área verde e de lazer", "Faixa de 30 m do curso d'água (APP, triagem)", "Curso d'água"], loc="lower left", bbox_to_anchor=(tx - 0.005, 0.105), ncol=2, fontsize=8, framealpha=.95, edgecolor=CINZA)
fig.text(tx, 0.915, "1 · Poligonal (coordenadas dos vértices)", fontsize=11, weight="bold", color="#14202b")
t1 = fig.add_axes([tx, 0.655, 0.34, 0.25]); t1.axis("off"); t1.set_xlim(0, 1); t1.set_ylim(0, 1)
cx_ = [.01, .22, .47, .72, .99]
for k, t in enumerate(["Vértice", "E (m)", "N (m)", "Lado → azimute · distância"]):
    t1.text([.01, .36, .60, .62][k] if k < 3 else .62, .95, t, fontsize=8.5, weight="bold", va="center", ha="left" if k in (0, 3) else "right") if k != 3 else t1.text(.66, .95, t, fontsize=8.5, weight="bold", va="center")
for i, (vx, vy) in enumerate(V):
    yy = .85 - i * .105; l = lados[i]
    t1.add_patch(Rectangle((0, yy - .05), 1, .1, fc="#f4f7fa" if i % 2 == 0 else "white", ec="none"))
    t1.text(.01, yy, f"V{i+1}", fontsize=8.6, va="center"); t1.text(.40, yy, fmt(vx, 2), fontsize=8.6, va="center", ha="right"); t1.text(.62, yy, fmt(vy, 2), fontsize=8.6, va="center", ha="right")
    t1.text(.66, yy, f"{l['de']}→{l['ate']}  {l['az_dms']} · {fmt(l['L'],2)} m", fontsize=8.2, va="center")
fig.text(tx, 0.635, f"Área {fmt(gl['area_m2'],2)} m² ({fmt(gl['area_ha'],4)} ha) · perímetro {fmt(gl['perimetro_m'],2)} m · área conferida por Gauss e por geometria.", fontsize=8, color=INK)
fig.text(tx, 0.600, "2 · Quadro de áreas", fontsize=11, weight="bold", color="#14202b")
t2 = fig.add_axes([tx, 0.42, 0.34, 0.17]); t2.axis("off"); t2.set_xlim(0, 1); t2.set_ylim(0, 1)
rows = [("Lotes (%d, de %s a %s m²)" % (res["lotes"]["n"], fmt(res["lotes"]["area_min_m2"]), fmt(res["lotes"]["area_max_m2"])), qa["lotes_m2"], qa["lotes_pct"]), ("Ruas (12 m)", qa["vias_m2"], qa["vias_pct"]), ("Faixa de 30 m do curso d'água (APP)", qa["app_m2"], qa["app_pct"]), ("Área verde e de lazer", qa["verde_m2"], qa["verde_pct"]), ("Sobras e remanescentes", qa["remanescente_m2"], qa["remanescente_pct"]), ("Total da gleba", gl["area_m2"], 100.0)]
for k, (nm, a, pc) in enumerate(rows):
    yy = .90 - k * .165; last = k == len(rows) - 1
    t2.add_patch(Rectangle((0, yy - .08), 1, .16, fc="#e6f1ff" if last else ("#f4f7fa" if k % 2 == 0 else "white"), ec="none"))
    t2.text(.01, yy, nm, fontsize=8.8, va="center", weight="bold" if last else "normal"); t2.text(.80, yy, fmt(a) + " m²", fontsize=8.8, va="center", ha="right", weight="bold" if last else "normal"); t2.text(.98, yy, fmt(pc, 1) + "%", fontsize=8.8, va="center", ha="right")
fig.text(tx, 0.395, "3 · Notas e limites", fontsize=11, weight="bold", color="#14202b")
import textwrap
notas = ["Gleba hipotética em área livre de encosta suave: o limite é ilustrativo e não corresponde a um imóvel real. Não verifiquei zoneamento, unidade de conservação, risco de inundação nem propriedade.",
         f"Relevo pelo modelo de 30 m (declividade média de {fmt(res['topografia_triagem']['declividade_media_pct'],1)}%, cotas de {fmt(res['topografia_triagem']['cota_min_m'],1)} a {fmt(res['topografia_triagem']['cota_max_m'],1)} m). Sem levantamento não há curvas de nível nem greide; o rio fica a cerca de {fmt(res['distancia_rio_m'],0)} m, e a faixa de 30 m pega só uma ponta.",
         "Parâmetros adotados: lote de 10 × 25 m, ruas de 12 m, quadras de até 100 m. Conferir a lei de parcelamento municipal (lote mínimo, % de áreas públicas, largura de vias).",
         f"A faixa de 30 m do curso d'água é triagem (Código Florestal). Com 15 m ela cairia de {fmt(qa['app_m2'])} m² para {fmt(res['app']['faixa15_area_m2'])} m²; a definição vale só com a regra do município e do INEA.",
         "Os %d lotes e as áreas vêm do cálculo automático: servem como estudo de viabilidade, não como projeto aprovável." % res["lotes"]["n"]]
fig.text(tx, 0.382, "\n".join("\n".join(textwrap.wrap("• " + n_, 100, subsequent_indent="   ")) for n_ in notas), fontsize=7.8, va="top", color="#14202b", linespacing=1.4)
fig.text(tx, 0.055, f"Fontes: Overture Maps (vias e edificações, rel. 2026-11-18) · Prefeitura de Niterói, Mapa 6 (hidrografia, 2019).\nCálculo: Python (shapely, ezdxf). Autora: Amanda Marcelie\nEstudante de Eng. Ambiental e Sanitária e de Agrimensura · exercício de portfólio.", fontsize=7.2, color=INK, linespacing=1.4)
fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=200); print("ok")
