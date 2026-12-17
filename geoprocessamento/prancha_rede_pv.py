"""Gera o DXF e a prancha A3 (PDF/PNG) da rede PV-01 a PV-05 a partir de rede_esgoto_pv.py.
Uso: python prancha_rede_pv.py PASTA_COM__rede.pkl SAIDA_SEM_EXTENSAO"""
import sys, pickle, pathlib, math, textwrap, warnings
warnings.filterwarnings("ignore")
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import ezdxf, re
_vg = lambda t: re.sub(r"(?<=\d)\.(?=\d)", ",", t)   # números com vírgula decimal (padrão do restante do portfólio)
_st = matplotlib.text.Text.set_text
matplotlib.text.Text.set_text = lambda self, t: _st(self, _vg(t) if isinstance(t, str) else t)
D = pathlib.Path(sys.argv[1]); OUT = sys.argv[2]
R = pickle.load(open(D / "_rede.pkl", "rb")); G = R["G"]
AZ, TEAL, ROSA, AMB, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#e08a00", "#c9d1da", "#33424f"
AMBAR, AGUA = "#ff9f0a", "#cfe6fb"   # mesmas cores da prancha do coletor (01/03)
pvs, est, ct, cf, H, q, tot, idec = R["pvs"], R["est"], R["ct"], R["cf"], R["H"], R["q"], R["tot"], R["idec"]
def desenha(ax, g, **kw):
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    if g.is_empty: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type == "Polygon":
            rings = [p.exterior] + list(p.interiors); verts = np.concatenate([np.array(r.coords) for r in rings])
            codes = np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(r.coords) - 2) + [Path.CLOSEPOLY] for r in rings])
            ax.add_patch(PathPatch(Path(verts, codes), fc=kw.get("color"), ec="none", alpha=kw.get("alpha", 1), zorder=kw.get("zorder", 1)))
        elif p.geom_type == "LineString": ax.plot(*p.xy, **kw)
def estaca(s): return f"{int(s // 20)}+{s % 20:05.2f}".replace(".", ",")

# ---------------- DXF (coordenadas reais, metros) ----------------
doc = ezdxf.new("R2000"); doc.units = 6; msp = doc.modelspace()
_at = msp.add_text; msp.add_text = lambda t, *a, **k: _at(_vg(t), *a, **k)
for nome, cor in (("VIAS", 8), ("VIAS-NOMES", 9), ("AGUA-LAGOA", 5), ("APP-30M", 40), ("ESG-ALT-B-CONTINUA", 3), ("HIDROGRAFIA", 5), ("ESG-REDE", 4), ("ESG-PV", 1), ("ESG-PERFIL-TERRENO", 32), ("ESG-PERFIL-REDE", 4), ("ESG-COTA", 7), ("ESG-GRADE", 253), ("ESG-TEXTO", 7), ("PRANCHA-CARIMBO", 7)):
    doc.layers.add(nome, color=cor)
def lin(g, layer):
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type == "LineString": msp.add_lwpolyline(list(p.coords), dxfattribs={"layer": layer})
from shapely.geometry import LineString as _LS
win = _LS([(p.x, p.y) for p in pvs]).buffer(130)   # só o entorno da rede: o desenho abre enquadrado no zoom extents
for v in G["vias"]:
    if v.intersects(win): lin(v.intersection(win), "VIAS")
for r in G["rios"]:
    if r.intersects(win): lin(r.intersection(win), "HIDROGRAFIA")
for l in G["lagoas"]:
    if l.exterior.intersects(win): lin(l.exterior.intersection(win), "AGUA-LAGOA")
if G["app"].intersects(win): lin(G["app"].boundary.intersection(win), "APP-30M")        # faixa de APP de 30 m (premissa do estudo)
if G["B"].intersects(win): lin(G["B"].intersection(win), "ESG-ALT-B-CONTINUA")          # continuação da Alternativa B (prancha 01/03)
for t in R["trechos"] if "trechos" in R else []: pass
import pickle as _p
for t in _p.load(open(D / "_rede.pkl", "rb"))["trechos"]: lin(t, "ESG-REDE")
for j, p in enumerate(pvs):
    msp.add_circle((p.x, p.y), 4.0, dxfattribs={"layer": "ESG-PV"}); msp.add_circle((p.x, p.y), 1.8, dxfattribs={"layer": "ESG-PV"})
    msp.add_text(f"PV-0{j+1} (CT {ct[j]:.2f} / CF {cf[j]:.2f})", height=3.5, dxfattribs={"layer": "ESG-TEXTO", "insert": (p.x + 6, p.y + 6)})
# perfil abaixo da planta: x = E do início + estaca, y = base + cota*10 (exagero vertical 10x)
x0 = pvs[0].x; ymin = min(p.y for p in pvs) - 300; zb = math.floor(min(cf) - 1)
Y = lambda z: ymin + (z - zb) * 10
from ezdxf.enums import TextEntityAlignment as _TA
for n in R["nomes"]:
    t = msp.add_text(n["nome"].upper(), height=3.2, rotation=n["ang"], dxfattribs={"layer": "VIAS-NOMES"}); t.set_placement((n["x"], n["y"]), align=_TA.MIDDLE_CENTER)
# planta: título, norte e escala gráfica de 100 m
_xa = min(p.x for p in pvs); _ya = max(p.y for p in pvs) + 60
msp.add_text("PLANTA - SIRGAS 2000 / UTM 23S (EPSG:31983)", height=5, dxfattribs={"layer": "ESG-TEXTO", "insert": (_xa, _ya)})
_nx, _ny = max(p.x for p in pvs) + 25, max(p.y for p in pvs) + 15
msp.add_line((_nx, _ny), (_nx, _ny + 30), dxfattribs={"layer": "ESG-TEXTO"}); msp.add_lwpolyline([(_nx - 5, _ny + 20), (_nx, _ny + 30), (_nx + 5, _ny + 20)], dxfattribs={"layer": "ESG-TEXTO"}); msp.add_text("N", height=5, dxfattribs={"layer": "ESG-TEXTO", "insert": (_nx - 2, _ny + 33)})
_sx, _sy = _xa, min(p.y for p in pvs) - 90
for k in range(4): msp.add_lwpolyline([(_sx + k * 25, _sy), (_sx + k * 25 + 25, _sy), (_sx + k * 25 + 25, _sy + 4), (_sx + k * 25, _sy + 4)], close=True, dxfattribs={"layer": "ESG-TEXTO"})
msp.add_text("0", height=3, dxfattribs={"layer": "ESG-TEXTO", "insert": (_sx - 1, _sy + 7)}); msp.add_text("100 m", height=3, dxfattribs={"layer": "ESG-TEXTO", "insert": (_sx + 92, _sy + 7)})
msp.add_text("PERFIL LONGITUDINAL - REDE DN 200 PVC (H 1:1, V 1:10 em metros)", height=5, dxfattribs={"layer": "ESG-TEXTO", "insert": (x0, Y(max(ct) + 3))})
# eixo de cotas: linha de referência e grade a cada 1 m
msp.add_line((x0 - 12, Y(zb)), (x0 + est[-1] + 12, Y(zb)), dxfattribs={"layer": "ESG-GRADE"})
msp.add_text(f"Plano de referência: {zb:.0f},00 m", height=3, dxfattribs={"layer": "ESG-GRADE", "insert": (x0 - 12, Y(zb) + 2)})
for z in range(int(zb) + 1, int(math.ceil(max(ct))) + 1):
    msp.add_line((x0 - 12, Y(z)), (x0 + est[-1] + 12, Y(z)), dxfattribs={"layer": "ESG-GRADE", "linetype": "CONTINUOUS", "color": 253})
    msp.add_text(f"{z:.0f},00", height=2.5, dxfattribs={"layer": "ESG-GRADE", "insert": (x0 - 24, Y(z) - 1)})
msp.add_lwpolyline([(x0 + s, Y(z)) for s, z in zip(R["S"], R["zs"])], dxfattribs={"layer": "ESG-PERFIL-TERRENO"})
msp.add_lwpolyline([(x0 + s, Y(z)) for s, z in zip(est, cf)], dxfattribs={"layer": "ESG-PERFIL-REDE"})
for j, s in enumerate(est):
    msp.add_line((x0 + s, Y(cf[j])), (x0 + s, Y(ct[j])), dxfattribs={"layer": "ESG-PV"})
    for k, tx in enumerate((f"PV-0{j+1}", f"Est {estaca(s)}", f"CT {ct[j]:.2f}", f"CF {cf[j]:.2f}", f"H {H[j]:.2f} m")):
        msp.add_text(tx, height=3, dxfattribs={"layer": "ESG-COTA", "insert": (x0 + s - 10, Y(zb) - 8 - k * 5)})
for j, t in enumerate(q):
    msp.add_text(f"DN200 L={t['L']:.2f} m i={t['i']:.4f}", height=3, dxfattribs={"layer": "ESG-COTA", "insert": (x0 + (est[j] + est[j+1]) / 2 - 22, Y(zb) - 40)})
msp.add_text("PRE-DIMENSIONAMENTO DEMONSTRATIVO DE PORTFOLIO - SEM RESPONSABILIDADE TECNICA - Amanda M. Rodrigues", height=4, dxfattribs={"layer": "PRANCHA-CARIMBO", "insert": (x0, Y(zb) - 60)})
doc.saveas(OUT + ".dxf")

# ---------------- Prancha A3 ----------------
fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
fig.add_artist(Rectangle((0.008, 0.01), 0.984, 0.98, fill=False, ec=INK, lw=1.3, transform=fig.transFigure))
fig.text(0.02, 0.962, "PRÉ-DIMENSIONAMENTO DA REDE INICIAL · PLANTA E PERFIL (PV-01 A PV-05)", fontsize=15, weight="bold", color="#14202b")
fig.text(0.02, 0.940, "Nível de triagem · trecho inicial comum às rotas B e C do coletor-tronco (Estrada Francisco da Cruz Nunes) · Niterói / RJ · exercício de portfólio com demanda fictícia", fontsize=10.5, color=INK)
fig.text(0.985, 0.962, "SIRGAS 2000 / UTM 23S (EPSG:31983)", fontsize=9.5, ha="right", color=INK)
fig.text(0.985, 0.940, "Prancha 02/03 · A3 paisagem", fontsize=9.5, ha="right", color=INK)
ax = fig.add_axes([0.05, 0.50, 0.60, 0.415]); ax.set_aspect("equal")
xs = [p.x for p in pvs]; ys = [p.y for p in pvs]
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
w = (max(xs) - min(xs)) / 2 + 45; hh = max(w / 2.1, (max(ys) - min(ys)) / 2 + 45)
ax.set_xlim(cx - w, cx + w); ax.set_ylim(cy - hh * 1.0, cy + hh * 1.0); ax.set_facecolor("#f4f7fa")
ax.ticklabel_format(useOffset=False, style="plain")
for l in G["lagoas"]: ax.fill(*l.exterior.xy, color=AGUA, lw=0, zorder=1)
for v in G["vias"]: ax.plot(*v.xy, color=CINZA, lw=.7, zorder=2)
desenha(ax, G["app"], color=AMBAR, alpha=.22, lw=0, zorder=3)
desenha(ax, G["B"], color=TEAL, lw=1.8, alpha=.45, zorder=4)   # continuação da Alternativa B além do PV-05
for r_ in G["rios"]: ax.plot(*r_.xy, color=AZ, lw=1.0, zorder=3)
for t in _p.load(open(D / "_rede.pkl", "rb"))["trechos"]:
    ax.plot(*t.xy, color=TEAL, lw=3, zorder=5)
xl, xr = ax.get_xlim(); yb, yt = ax.get_ylim()
for n in R["nomes"]:
    hl = 1.1 * len(n["nome"]); dx = hl * abs(math.cos(math.radians(n["ang"]))); dy = hl * abs(math.sin(math.radians(n["ang"])))
    if xl + dx + 6 < n["x"] < xr - dx - 6 and yb + dy + 6 < n["y"] < yt - dy - 6:
        ax.text(n["x"], n["y"], n["nome"], rotation=n["ang"], rotation_mode="anchor", ha="center", va="center", fontsize=6.6, style="italic", color="#3b4a5a", zorder=4,
                bbox=dict(boxstyle="round,pad=.12", fc="#f4f7fa", ec="none", alpha=.85))
for j, p in enumerate(pvs):
    ax.add_patch(Circle((p.x, p.y), 3.2, fc="white", ec=ROSA, lw=2, zorder=6))
    up = (j % 2 == 0)
    ax.annotate(f"PV-0{j+1}\nCT {ct[j]:.2f} / CF {cf[j]:.2f}", (p.x, p.y), (p.x - 4, p.y + (26 if up else -34)), fontsize=7.4, weight="bold", color="#14202b", zorder=8, ha="center",
                bbox=dict(boxstyle="round,pad=.2", fc="white", ec=CINZA), arrowprops=dict(arrowstyle="-", color="#14202b", lw=.7))
for j, t in enumerate(q):
    m = (pvs[j].x + pvs[j+1].x) / 2, (pvs[j].y + pvs[j+1].y) / 2
    ax.text(m[0], m[1] + (-12 if j % 2 == 0 else 10), f"{t['L']:.1f} m · i={t['i']*100:.2f}%", fontsize=6.8, color="#0b6e4d", ha="center", zorder=8, bbox=dict(boxstyle="round,pad=.1", fc="white", ec="none", alpha=.8))
ax.tick_params(labelsize=7); ax.grid(color="#dbe3ec", lw=.5)
for lb in ax.get_xticklabels() + ax.get_yticklabels(): lb.set_color(INK)
ax.set_xlabel("E (m) · SIRGAS 2000 / UTM 23S", fontsize=7.5); ax.set_ylabel("N (m)", fontsize=7.5)
for s in ax.spines.values(): s.set_color(INK)
x1, x2 = ax.get_xlim(); y1, y2 = ax.get_ylim()
for i in range(4): ax.add_patch(Rectangle((x1 + 12 + i * 25, y1 + 10), 25, 4, fc=("#14202b" if i % 2 == 0 else "white"), ec="#14202b", lw=.7, zorder=9))
ax.text(x1 + 12, y1 + 17, "0", fontsize=7, zorder=9); ax.text(x1 + 112, y1 + 17, "100 m", fontsize=7, ha="center", zorder=9)
ax.annotate("", (x2 - 20, y2 - 12), (x2 - 20, y2 - 40), arrowprops=dict(arrowstyle="-|>", color="#14202b", lw=1.6), zorder=9); ax.text(x2 - 20, y2 - 8, "N", ha="center", weight="bold", fontsize=10, zorder=9)
fig.text(0.02, 0.926, "1. PLANTA · escala gráfica", fontsize=9, weight="bold", color=AZ)
# perfil
ap = fig.add_axes([0.075, 0.215, 0.575, 0.235]); S = R["S"]
ap.plot(S, R["zb"], color="#c9d1da", lw=1, label="SRTM bruto"); ap.plot(S, R["zs"], color=AMB, lw=1.8, ls="--", label="Terreno (média móvel 60 m)")
ap.plot(est, cf, color=TEAL, lw=2.6, label="Geratriz inferior do tubo (CF)")
for j, s in enumerate(est): ap.plot([s, s], [cf[j], ct[j]], color=ROSA, lw=2.2); ap.text(s, ct[j] + .25, f"PV-0{j+1}", ha="center", fontsize=8, weight="bold")
ap.set_xlim(-8, est[-1] + 8); ap.set_ylim(min(cf) - 1, max(ct) + 1.2); ap.grid(color="#dbe3ec", lw=.5); ap.legend(fontsize=7.5, loc="upper right", frameon=False)
ap.set_ylabel("Cota (m)", fontsize=8); ap.tick_params(labelsize=7.5); ap.set_xticks(est); ap.set_xticklabels([estaca(s) for s in est]); ap.set_title("escala vertical exagerada · cotas do SRTM de 30 m", fontsize=7.5, color=INK, loc="right")
fig.text(0.02, 0.455, "2. PERFIL LONGITUDINAL · DN 200 mm PVC", fontsize=9, weight="bold", color=AZ)
# tabela do perfil
at = fig.add_axes([0.02, 0.012, 0.63, 0.165]); at.axis("off")
head = ["", *[f"PV-0{j+1}" for j in range(5)]]
rows = [["Estaca", *[estaca(s) for s in est]], ["Cota do terreno (m)", *[f"{c:.2f}" for c in ct]], ["Cota de fundo (m)", *[f"{c:.2f}" for c in cf]], ["Profundidade (m)", *[f"{h:.2f}" for h in H]],
        ["Trecho (extensão · i)", "", *[f"{t['L']:.2f} m · {t['i']*100:.2f}%" for t in q]],
        ["Lâmina y/D · v (m/s)", "", *[f"{t['yD']*100:.0f}% · {t['v']:.2f}" for t in q]],
        ["Tensão trativa (Pa)", "", *[f"{t['tau']:.2f}  {'OK' if t['ok'] else 'NÃO'}" for t in q]]]
tb = at.table(cellText=rows, colLabels=head, loc="center", cellLoc="center", colWidths=[.2] + [.16] * 5); tb.auto_set_font_size(False); tb.set_fontsize(8.2); tb.scale(1, 1.3)
for (r_, c_), cell in tb.get_celld().items():
    cell.set_edgecolor("#dfe5ec")
    if r_ == 0: cell.set_facecolor("#eef4ff"); cell.set_text_props(weight="bold")
    elif c_ == 0: cell.set_facecolor("#f6f9fc"); cell.set_text_props(weight="bold", ha="left")
    else: cell.set_facecolor("white")
# coluna direita
# localização: a rota inteira do estudo, com o detalhe desta prancha em destaque
fig.text(0.68, 0.925, "Localização · rota do coletor-tronco", fontsize=9, weight="bold", color="#14202b")
ai = fig.add_axes([0.68, 0.768, 0.30, 0.148]); ai.set_aspect("equal"); ai.set_facecolor("#f4f7fa")
for l in G["lagoas"]: ai.fill(*l.exterior.xy, color=AGUA, lw=0, zorder=1)
for v in G["vias"]: ai.plot(*v.xy, color=CINZA, lw=.35, zorder=2)
desenha(ai, G["A"], color=ROSA, lw=1.4, ls=(0, (4, 2)), zorder=6); desenha(ai, G["B"], color=TEAL, lw=1.6, zorder=7)
_bb = G["A"].union(G["B"]).bounds; ai.set_xlim(_bb[0] - 250, _bb[2] + 250); ai.set_ylim(_bb[1] - 150, _bb[3] + 150)
_bx0, _by0, _bx1, _by1 = min(xs) - 70, min(ys) - 70, max(xs) + 70, max(ys) + 70
ai.add_patch(Rectangle((_bx0, _by0), _bx1 - _bx0, _by1 - _by0, fill=False, ec=ROSA, lw=1.6, zorder=9))
ai.annotate("detalhe desta prancha", (_bx1, _by0), (_bx1 + 650, _by0 - 520), fontsize=6.4, weight="bold", color="#14202b", zorder=10, arrowprops=dict(arrowstyle="-", color="#14202b", lw=.6), bbox=dict(boxstyle="round,pad=.15", fc="white", ec=CINZA))
for (px, py), t, dx, dy in ((G["pv"], "PV-01", -380, -250), (G["ete"], "ETE Itaipu", 80, 120)):
    ai.plot(px, py, "o", ms=4, mfc="white", mec="#14202b", mew=1.2, zorder=9)
ai.text(G["ete"][0] + 90, G["ete"][1] + 30, "ETE Itaipu", fontsize=6.2, weight="bold", zorder=10)
ai.set_xticks([]); ai.set_yticks([])
for _s in ai.spines.values(): _s.set_color(INK); _s.set_linewidth(.9)
fig.text(0.68, 0.752, "TABELA DE QUANTITATIVOS (DN 200)", fontsize=9, weight="bold", color=AZ)
aq = fig.add_axes([0.68, 0.605, 0.30, 0.14]); aq.axis("off")
qr = [[f"{t['de']} → {t['ate']}", f"{t['L']:.2f}", f"{t['i']:.4f}", f"{t['esc']:.2f}", f"{t['las']:.2f}"] for t in q] + [["TOTAL", f"{tot['L']:.2f}", "—", f"{tot['esc']:.2f}", f"{tot['las']:.2f}"]]
tq = aq.table(cellText=qr, colLabels=["Trecho", "Ext. (m)", "i (m/m)", "Esc. (m³)", "Las. (m³)"], loc="center", cellLoc="center"); tq.auto_set_font_size(False); tq.set_fontsize(8.2); tq.scale(1, 1.5)
for (r_, c_), cell in tq.get_celld().items():
    cell.set_edgecolor("#dfe5ec")
    if r_ == 0: cell.set_facecolor("#eef4ff"); cell.set_text_props(weight="bold")
    elif r_ == len(qr): cell.set_facecolor("#e8f7f0"); cell.set_text_props(weight="bold")
    else: cell.set_facecolor("white")
fig.text(0.68, 0.598, f"Vala: largura {0.80:.2f} m · lastro de brita {0.15:.2f} m · profundidade de escavação = profundidade\nda geratriz inferior + lastro. Reaterro compactado: {tot['rea']:.2f} m³ (escavação − lastro − tubo).", fontsize=7.8, color=INK, va="top")
fig.text(0.68, 0.552, "Convenções cartográficas", fontsize=9, weight="bold", color=AZ)
al = fig.add_axes([0.68, 0.428, 0.30, 0.118]); al.axis("off"); al.set_xlim(0, 1); al.set_ylim(0, 1)
_it = [(TEAL, "-", 3, 1, "Rede coletora DN 200 (eixo da rua)"), (TEAL, "-", 1.8, .45, "Continuação das rotas B e C (pranchas 01/03 e 03/03)"), (ROSA, "-", 2.2, 1, "Poço de visita e profundidade no perfil"),
       (AMB, "--", 1.8, 1, "Terreno (SRTM suavizado)"), (AZ, "-", 1, 1, "Curso d'água (Mapa 6, Plano Diretor 2019)"), (CINZA, "-", 1.2, 1, "Sistema viário e nomes das ruas (Overture Maps, endereços)")]
for i, (c, ls, lw, al_, t) in enumerate(_it):
    y = .93 - i * .145; al.plot([0, .08], [y, y], color=c, lw=lw, ls=ls, alpha=al_); al.text(.11, y, t, va="center", fontsize=7.4)
al.add_patch(Rectangle((0, .93 - 6 * .145 - .05), .08, .1, fc=AMBAR, alpha=.3, ec="none")); al.text(.11, .93 - 6 * .145, "Faixa de APP de 30 m (premissa)", va="center", fontsize=7.4)
fig.text(0.68, 0.414, "Notas", fontsize=9, weight="bold", color=AZ)
notas = ["Pré-dimensionamento demonstrativo (nível de triagem), sem responsabilidade técnica. Não é projeto executivo.",
         "PV-01 e a rota vêm do estudo de alternativa locacional (prancha 01/03; trecho comum às rotas B e C, prancha 03/03). PVs espaçados em 80 m.",
         "Cotas do SRTM de 30 m (erro de alguns metros). Em projeto real, usar levantamento topográfico.",
         f"Declividade: a do terreno, entre 0,5% e 5%, cobertura mínima de 1,20 m. Entre PV-04 e PV-05 o terreno sobe: a rede segue com 0,5% e chega a {H[-1]:.2f} m de profundidade.",
         "Verificação hidráulica demonstrativa (Manning, n = 0,013; população fictícia de 2.500 hab; vazão de fim de plano 6,3 L/s). Critérios: lâmina ≤ 75%, tensão trativa ≥ 1 Pa, v ≤ 5 m/s. O trecho PV-04 → PV-05 passa com folga mínima. Conferir a NBR 9649 vigente.",
         "Desenho editável: rede-esgoto-pv01-pv05.dxf."]
y = .404
for n in notas:
    t = textwrap.fill("• " + n, 74); fig.text(0.68, y, t, fontsize=7.3, va="top", color="#14202b"); y -= 0.0155 * (t.count("\n") + 1) + 0.006
fig.add_artist(Rectangle((0.68, 0.03), 0.30, 0.125, fill=False, ec=INK, lw=.9, transform=fig.transFigure))
fig.text(0.688, 0.135, "Amanda M. Rodrigues", fontsize=11, weight="bold", color="#14202b")
for i, (a, b) in enumerate([("Documento", "Pré-dimensionamento · rede inicial PV-01 a PV-05 (nível de triagem)"), ("Elaboração", "Amanda · estudante de Eng. Ambiental e Sanitária"), ("Local", "Niterói / RJ"), ("Revisão", "R01 · Dez/2026 · prancha 02/03 · demanda fictícia de portfólio"), ("Fontes", "Overture Maps (ruas); Prefeitura de Niterói (hidrografia); SRTM (relevo)")]):
    fig.text(0.688, 0.115 - i * .0185, f"{a}: ", fontsize=7.4, weight="bold", color=INK); fig.text(0.735, 0.115 - i * .0185, b, fontsize=7.4, color=INK)
fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=300)
print("ok")
