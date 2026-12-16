"""Prancha 03/03 (A3 paisagem): análise multicritério da alternativa locacional.
Uso: python prancha_multicriterio.py multicriterio.json _mc.pkl SAIDA_SEM_EXTENSAO"""
import sys, json, pickle
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from shapely.ops import unary_union
J = json.load(open(sys.argv[1])); M = pickle.load(open(sys.argv[2], "rb")); OUT = sys.argv[3]
AZ, TEAL, ROSA, AMBAR, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#ff9f0a", "#c9d1da", "#33424f"
D, N, CRIT = M["D"], M["N"], M["CRIT"]; PAD = J["padronizacao"]; W = J["ahp"]["pesos"]
NOM = {"ext": "Extensão (m)", "app": "Trecho em APP de 30 m (m)", "trav": "Travessias de curso d'água", "traf": "Impacto no tráfego (m pond.)",
       "sub": "Subida contra o fluxo (m)", "baixa": "Trecho em cota ≤ 5 m (m)", "edif": "Edificações a ≤ 12 m do eixo"}
R = {r["nome"][0]: r for r in J["rotas"]}
fmt = lambda v: f"{v:,.0f}".replace(",", ".")
def poly(ax, g, **kw):
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        rings = [p.exterior] + list(p.interiors)
        ax.add_patch(PathPatch(Path(np.concatenate([np.array(r.coords) for r in rings]),
            np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(r.coords) - 2) + [Path.CLOSEPOLY] for r in rings])), ec="none", **kw))
def linhas(ax, g, **kw):
    for p in (g.geoms if hasattr(g, "geoms") else [g]): ax.plot(*p.xy, **kw)
def base(ax, bb, vias_lw=.45):
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_aspect("equal"); ax.set_facecolor("#f4f7fa")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color(INK); s.set_linewidth(.8)
    for a in M["mar"]: ax.fill(*a.exterior.xy, color="#cfe6fb", lw=0, zorder=1)
    for l in M["lagoas"]: ax.fill(*l.exterior.xy, color="#cfe6fb", lw=0, zorder=1)

fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")
fig.add_artist(Rectangle((0.008, 0.01), 0.984, 0.98, fill=False, ec=INK, lw=1.3, transform=fig.transFigure))
fig.text(0.02, 0.962, "ANÁLISE MULTICRITÉRIO · ALTERNATIVAS LOCACIONAIS DO COLETOR-TRONCO (PV-01 → ETE ITAIPU)", fontsize=16, weight="bold", color="#14202b")
fig.text(0.02, 0.937, "A rota equilibrada (C) é escolhida em %s %% de 1.000 sorteios de pesos · 7 critérios, 1 restrição, AHP com CR = %s · triagem preliminar, demanda fictícia" % (str(J["monte_carlo"]["freq_rota_C_pct"]).replace(".", ","), str(J["ahp"]["CR"]).replace(".", ",")), fontsize=10.5, color=INK)
fig.text(0.98, 0.962, "SIRGAS 2000 / UTM 23S (EPSG:31983)", fontsize=9.5, ha="right", color=INK)
fig.text(0.98, 0.939, "Prancha 03/03 · A3 paisagem", fontsize=9.5, ha="right", color=INK)

u = unary_union([M["A"], M["B"], M["C"]]); bb = u.buffer(350).bounds
# ---------- mapa principal ----------
ax = fig.add_axes([0.02, 0.30, 0.55, 0.615]); base(ax, bb)
poly(ax, M["app"], fc=AMBAR, alpha=.20, zorder=2)
seen = set()
for u_, v_, d in D.edges(data=True): ax.plot(*d["geom"].xy, color="#d5dce3", lw=.45, zorder=2)
cm = plt.get_cmap("Blues")
for (a, b), n in sorted(M["uso"].items(), key=lambda kv: kv[1]):
    if n < 3: continue
    f = n / N; g = D[a][b]["geom"]
    ax.plot(*g.xy, color=cm(.25 + .6 * f), lw=1.2 + 6 * f, alpha=.55, zorder=3, solid_capstyle="round")
for r in M["rios"]: ax.plot(*r.xy, color=AZ, lw=.8, zorder=4)
for l in M["lagoas"]: ax.plot(*l.exterior.xy, color=AZ, lw=1, zorder=4)
linhas(ax, M["A"], color=ROSA, lw=2.2, ls=(0, (5, 3)), zorder=6)
linhas(ax, M["B"], color=TEAL, lw=2.4, zorder=7)
linhas(ax, M["C"], color=AZ, lw=3.0, zorder=8)
for (x, y), t, dx, dy in ((M["pv"], "PV-01", -150, 120), (M["ete"], "ETE Itaipu", 160, -40)):
    ax.plot(x, y, "o", ms=9, mfc="white", mec="#14202b", mew=1.8, zorder=10)
    ax.annotate(t, (x, y), (x + dx, y + dy), fontsize=9.5, weight="bold", color="#14202b", zorder=11,
                bbox=dict(boxstyle="round,pad=.25", fc="white", ec=CINZA), arrowprops=dict(arrowstyle="-", color="#14202b", lw=.8))
ax.text(bb[0] + 80, bb[3] - 90, "Lagoa de Itaipu", fontsize=8, color="#4a86b8", style="italic", zorder=5)
x0, y0, x1, y1 = bb; sx, sy = x0 + (x1 - x0) * .03, y0 + (y1 - y0) * .04
for i in range(5): ax.add_patch(Rectangle((sx + i * 200, sy), 200, 22, fc=("#14202b" if i % 2 == 0 else "white"), ec="#14202b", lw=.8, zorder=12))
ax.text(sx, sy + 40, "0", fontsize=8, zorder=12); ax.text(sx + 1000, sy + 40, "1 km", fontsize=8, ha="center", zorder=12)
nx, ny = x1 - (x1 - x0) * .05, y1 - (y1 - y0) * .12
ax.annotate("", (nx, ny + 150), (nx, ny - 20), arrowprops=dict(arrowstyle="-|>", color="#14202b", lw=1.5), zorder=12); ax.text(nx, ny + 190, "N", ha="center", fontsize=11, weight="bold", zorder=12)
ax.set_title("Robustez da escolha: espessura da faixa azul = % dos 1.000 sorteios de pesos que usam o trecho", fontsize=10.5, loc="left", color="#14202b", weight="bold")
h = [Line2D([0], [0], color=ROSA, lw=2.2, ls=(0, (5, 3))), Line2D([0], [0], color=TEAL, lw=2.4), Line2D([0], [0], color=AZ, lw=3),
     Line2D([0], [0], color=cm(.7), lw=6, alpha=.55), Rectangle((0, 0), 1, 1, fc=AMBAR, alpha=.3), Line2D([0], [0], color=AZ, lw=.8)]
ax.legend(h, ["A · menor caminho (%s m)" % fmt(R["A"]["ext"]), "B · evita APP (%s m)" % fmt(R["B"]["ext"]), "C · multicritério/AHP (%s m)" % fmt(R["C"]["ext"]),
            "Trechos escolhidos nos sorteios de pesos", "Faixa de 30 m (APP, triagem)", "Cursos d'água e lagoa"], loc="center left", fontsize=8, framealpha=.95, edgecolor=CINZA)

# ---------- multiplos pequenos: criterios por trecho (quebras fixas) ----------
fig.text(0.02, 0.283, "Critérios por trecho de via (mesma extensão, quebras fixas)", fontsize=10.5, weight="bold", color="#14202b")
pan = [("APP", "% do trecho na faixa de 30 m", lambda d: d["app"] / max(d["L"], 1) * 100, [0, 1, 50, 100.01], ["#e8eef3", "#ffd9a0", "#ff9f0a"], ["sem APP", "até 50 %", "> 50 %"]),
       ("Cota baixa", "trecho com cota ≤ 5 m (DSM 30 m)", lambda d: d["baixa"] / max(d["L"], 1) * 100, [0, 1, 50, 100.01], ["#e8eef3", "#b9dbf7", "#0a84ff"], ["não", "até 50 %", "> 50 %"]),
       ("Edificações", "edificações a ≤ 12 m por 100 m", lambda d: d["edif"] / max(d["L"], 1) * 100, [0, 1, 10, 1e9], ["#e8eef3", "#c8ead9", "#0f9a6b"], ["0", "1–10", "> 10"]),
       ("Tráfego", "classe viária (peso do impacto)", lambda d: d["traf"] / max(d["L"], 1), [0, .75, 1.5, 9], ["#e8eef3", "#f7c6d4", "#e0245e"], ["local (≤ 0,5)", "residencial (1)", "coletora+ (2–3)"])]
for i, (tt, sub, fn, brk, cols, lab) in enumerate(pan):
    a = fig.add_axes([0.02 + i * 0.1385, 0.075, 0.133, 0.185]); base(a, bb)
    for u_, v_, d in D.edges(data=True):
        if u_ > v_: continue
        val = fn(d); k = 0 if val < brk[1] else (1 if val < brk[2] else 2)
        a.plot(*d["geom"].xy, color=cols[k], lw=(.5 if k == 0 else 1.1), zorder=2 + k)
    linhas(a, M["C"], color="#14202b", lw=.9, zorder=8)
    a.set_title(tt, fontsize=9.5, weight="bold", loc="left", color="#14202b", pad=2)
    a.text(0.02, -0.02, sub, transform=a.transAxes, fontsize=6.4, va="top", color=INK)
    a.legend([Line2D([0], [0], color=c, lw=2.2) for c in cols], lab, loc="lower right", fontsize=5.8, framealpha=.95, edgecolor=CINZA, handlelength=1.2, borderpad=.3, labelspacing=.25)
fig.text(0.02, 0.043, "Linha preta fina = rota C. Critério de subida contra o fluxo e de travessias é por rota (ver tabela).", fontsize=7.5, color=INK)

# ---------- coluna direita ----------
tx = 0.595
fig.text(tx, 0.915, "1 · Rotas comparadas nos 7 critérios", fontsize=11, weight="bold", color="#14202b")
tb = fig.add_axes([tx, 0.655, 0.39, 0.25]); tb.axis("off"); tb.set_xlim(0, 1); tb.set_ylim(0, 1)
cols_x = [0.01, 0.50, 0.65, 0.80, 0.95]
hdr = ["Critério (peso AHP)", "A", "B", "C"]
for k, (t, c) in enumerate(zip(hdr, [INK, ROSA, TEAL, AZ])):
    tb.text(cols_x[k] if k == 0 else cols_x[k] + .03, .96, t, fontsize=9, weight="bold", color=c, ha="left" if k == 0 else "right", va="center")
rows = [(f"{NOM[c]} ({str(round(W[c] * 100)).replace('.', ',')} %)", [R[r][c] for r in "ABC"], c) for c in CRIT]
for i, (nm, vs, c) in enumerate(rows):
    y = .87 - i * .09; best = min(vs)
    tb.add_patch(Rectangle((0, y - .045), 1, .09, fc=("#f4f7fa" if i % 2 == 0 else "white"), ec="none"))
    tb.text(.01, y, nm, fontsize=8.2, va="center", color="#14202b")
    for k, v in enumerate(vs):
        tb.text(cols_x[k + 1] + .03, y, (fmt(v) if c != "sub" else f"{v:.1f}".replace(".", ",")), fontsize=8.6, ha="right", va="center", weight=("bold" if v == best else "normal"), color="#14202b")
y = .87 - 7 * .09
for k, (lab_, key) in enumerate((("Índice composto (0 = ideal; 1 = pior)", "indice"), ("Interferências (cursos d'água e lagoa)", "n_int"))):
    yy = y - k * .09
    tb.add_patch(Rectangle((0, yy - .045), 1, .09, fc="#e6f1ff" if k == 0 else "white", ec="none"))
    tb.text(.01, yy, lab_, fontsize=8.2, va="center", weight="bold" if k == 0 else "normal", color="#14202b")
    for j, r in enumerate("ABC"):
        v = R[r][key]; tb.text(cols_x[j + 1] + .03, yy, (f"{v:.3f}".replace(".", ",") if key == "indice" else str(v)), fontsize=9, ha="right", va="center", weight="bold", color=[ROSA, TEAL, AZ][j])
tb.text(.01, .0, "Em negrito, o melhor valor da linha. Padronização linear entre o ideal e o pior de cada critério (quadro de payoff).", fontsize=6.8, color=INK)

fig.text(tx, 0.625, "2 · Perfil padronizado (0 = melhor possível · 1 = pior)", fontsize=11, weight="bold", color="#14202b")
bx = fig.add_axes([tx + 0.075, 0.46, 0.315, 0.15]); ys = np.arange(len(CRIT))
for k, (r, c) in enumerate(zip("ABC", [ROSA, TEAL, AZ])):
    vals = [(R[r][cr] - PAD["ideal"][cr]) / (PAD["anti_ideal"][cr] - PAD["ideal"][cr]) for cr in CRIT]
    bx.barh(ys + (k - 1) * .26, vals, height=.24, color=c, alpha=.9, label=r)
bx.set_yticks(ys); bx.set_yticklabels([NOM[c].split(" (")[0] for c in CRIT], fontsize=7.8); bx.invert_yaxis(); bx.set_xlim(0, 1)
bx.tick_params(axis="x", labelsize=7.5); bx.legend(fontsize=7.5, ncol=3, loc="lower right", frameon=False)
for s in ("top", "right"): bx.spines[s].set_visible(False)
bx.grid(axis="x", color="#e6ebf0", lw=.6); bx.set_axisbelow(True)

fig.text(tx, 0.425, "3 · Pesos (AHP, Saaty) e consistência", fontsize=11, weight="bold", color="#14202b")
wt = fig.add_axes([tx, 0.36, 0.39, 0.055]); wt.axis("off"); wt.set_xlim(0, 1); wt.set_ylim(0, 1); xx = 0
cor_w = ["#0a84ff", "#ff9f0a", "#5ac8fa", "#e0245e", "#0f9a6b", "#8e8e93", "#af52de"]
for c, col in zip(CRIT, cor_w):
    w = W[c]; wt.add_patch(Rectangle((xx, .35), w, .6, fc=col, alpha=.85, ec="white", lw=1))
    wt.text(xx + w / 2, .65, f"{round(w * 100)} %", ha="center", va="center", fontsize=8, color="white", weight="bold")
    wt.text(xx + w / 2, .12, NOM[c].split(" (")[0].replace("Travessias de curso d'água", "Travess.").replace("Impacto no tráfego", "Tráfego").replace("Subida contra o fluxo", "Subida").replace("Trecho em cota ≤ 5 m", "Cota baixa").replace("Trecho em APP de 30 m", "APP").replace("Edificações a ≤ 12 m do eixo", "Edific."), ha="center", fontsize=6.6, color=INK, rotation=0)
    xx += w
fig.text(tx, 0.343, "CR = %s (limite 0,10) · julgamentos propostos pela autora, sem especialista: validar com projetista/órgão ambiental." % str(J["ahp"]["CR"]).replace(".", ","), fontsize=7.6, color=INK)

fig.text(tx, 0.31, "4 · Teste de sensibilidade (a escolha resiste?)", fontsize=11, weight="bold", color="#14202b")
cen = J["cenarios"]
lin = ["• Cenários: Menor caminho = A; Ambiental = B (%s m, %s %% em APP); Obra e operação = %s m; Equilibrado (AHP) = C." % (fmt(cen["Ambiental"]["ext"]), cen["Ambiental"]["pct_app"], fmt(cen["Obra e operação"]["ext"])),
       "• Um peso por vez ±20 %% (%d testes): a rota C não mudou em nenhum." % len(J["oat"]),
       "• Monte Carlo (1.000 sorteios, Dirichlet): C em %s %%; B em %s %%; %d rotas distintas no total." % (str(J["monte_carlo"]["freq_rota_C_pct"]).replace(".", ","), str(J["monte_carlo"]["mais_frequentes"][1]["freq_pct"]).replace(".", ","), J["monte_carlo"]["rotas_distintas"]),
       "• B é a melhor em APP e travessias, mas a pior em cota baixa e edificações. C custa %s m a mais que A e tem %d %% menos APP, %d travessias a menos e %d %% menos subida."
       % (fmt(R["C"]["ext"] - R["A"]["ext"]), round((1 - R["C"]["app"] / R["A"]["app"]) * 100), R["A"]["trav"] - R["C"]["trav"], round((1 - R["C"]["sub"] / R["A"]["sub"]) * 100)),
       "• B atravessa mais zona baixa (%s m) e passa perto de mais edificações (%d) que C (%s m; %d)." % (fmt(R["B"]["baixa"]), R["B"]["edif"], fmt(R["C"]["baixa"]), R["C"]["edif"])]
import textwrap
fig.text(tx, 0.298, "\n".join("\n".join(textwrap.wrap(l, 108, subsequent_indent="   ")) for l in lin), fontsize=7.6, va="top", color="#14202b", linespacing=1.4)

fig.text(tx, 0.155, "5 · Limitações (leia antes de usar)", fontsize=11, weight="bold", color="#14202b")
lim = ["• Triagem: o MDE de 30 m (Copernicus, superfície com copas/edifícios) é grosseiro para 'cota baixa' e 'subida'.",
       "• Sem cadastro de interferências, solo, lençol freático, custo (SINAPI) nem consulta à lei municipal: edificações e cota baixa são proxies.",
       "• Pesos e classes de tráfego são julgamentos da autora; o resultado vale como método e como hipótese a validar."]
fig.text(tx, 0.142, "\n".join("\n".join(textwrap.wrap(l, 112, subsequent_indent="   ")) for l in lim), fontsize=7.4, va="top", color="#14202b", linespacing=1.35)
fig.text(tx, 0.022, "Fontes: Overture Maps (vias, edificações, água, rel. 2026-11-18) · Prefeitura de Niterói, Mapa 6 – hidrografia (2019) · Copernicus GLO-30 ·\ncálculo: Python (networkx, shapely). Autora: Amanda Marcelie · exercício de portfólio, sem valor de projeto executivo.", fontsize=7, color=INK, linespacing=1.4)
fig.savefig(OUT + ".pdf"); fig.savefig(OUT + ".png", dpi=200); print("ok")
