# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: gráficos (SVG) usados nas pranchas e na página.

Uso: python-qgis-ltr.bat -P -s hidro_jm_4_graficos.py        (todos, em português)
     python-qgis-ltr.bat -P -s hidro_jm_4_graficos.py en     (só os hidrogramas da página, em inglês: *_en.svg)
"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
res = json.loads((RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json").read_text(encoding="utf-8"))
GRAF = RAIZ / "estudos/hidrologia-joao-mendes/qgis/graficos"
GRAF.mkdir(parents=True, exist_ok=True)
EN = "en" in sys.argv[1:]


def tr(pt, en):
    return en if EN else pt

TINTA, SUAVE, GRADE = "#15202a", "#5b6b7a", "#e4e8ee"
# paleta categórica fixa por cenário
COR = dict(atual="#2a78d6", adensamento="#eb6834", mb1985="#1baf7a", mb2024="#4a3aa7")
NOME = dict(atual=tr("Atual (SIGeo 2023)", "Current (SIGeo 2023)"), adensamento=tr("Adensamento", "Infill"),
            mb1985="1985 (MapBiomas)", mb2024="2024 (MapBiomas)")
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 7, "text.color": TINTA, "axes.labelcolor": SUAVE,
                     "xtick.color": SUAVE, "ytick.color": SUAVE, "axes.edgecolor": "#aab4bf", "axes.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRADE,
                     "grid.linewidth": 0.5, "svg.fonttype": "path"})
mm = 1 / 25.4


def virgula(ax, casas_x=0, casas_y=0):
    for eixo, c in ((ax.xaxis, casas_x), (ax.yaxis, casas_y)):
        eixo.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _, c=c: f"{v:.{c}f}".replace(".", tr(",", "."))))


def salvar(fig, nome):
    fig.savefig(GRAF / f"{nome}.svg", transparent=True)
    plt.close(fig)


if not EN:
    # 1) curva hipsométrica e perfil do talvegue
    fig, (a, b) = plt.subplots(1, 2, figsize=(109 * mm, 42 * mm), gridspec_kw=dict(wspace=0.42))
    h = res["hipsometria"]
    m = res["morfometria"]
    alt = [m["cota_min_m"] + p["altura_relativa"] * (m["cota_max_m"] - m["cota_min_m"]) for p in h]
    a.plot([p["area_acima_pct"] for p in h], alt, color=COR["atual"], lw=1.6)
    a.set_title("Curva hipsométrica", fontsize=7.5, loc="left", fontweight="bold")
    a.set_xlabel("área acima da cota (%)"); a.set_ylabel("cota (m)"); a.set_xlim(0, 100); a.set_ylim(0, None); virgula(a)
    p = res["perfil"]
    b.plot([v[0] for v in p], [v[1] for v in p], color=COR["atual"], lw=1.6)
    b.set_title("Perfil do talvegue", fontsize=7.5, loc="left", fontweight="bold")
    b.set_xlabel("distância da foz (km)"); b.set_ylabel("cota (m)"); b.set_xlim(0, None); b.set_ylim(0, None); virgula(b)
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.23)
    salvar(fig, "morfometria")

# 2) hietograma e hidrograma, TR 25: um para hoje e o adensamento, outro para 1985 x 2024
dt = res["passo_h"]
hie = np.array(res["hietograma_TR25"])
t = np.arange(len(hie)) * dt
dentro = (t >= 8 - 1e-9) & (t < 20 - 1e-9)


def pico(c):
    return next(r["Qp_m3s"] for r in res["tabela"] if (r["TR_anos"], r["solo"], r["cenario"]) == (25, "provavel", c))


def hidrogramas(nome, series, titulo, altura, faixa=False, celular=False):
    """celular=True: versão estreita, com a legenda embaixo, para a letra não sumir em tela de 375 px."""
    largura_mm, f = (86, 1.2) if celular else (136, 1.0)
    fig, (a, b) = plt.subplots(2, 1, figsize=(largura_mm * mm, altura * mm), sharex=True,
                               gridspec_kw=dict(height_ratios=[1, 2.6], hspace=0.12))
    for eixo in (a, b):
        eixo.tick_params(labelsize=7 * f)
    a.bar(t[dentro], hie[dentro], width=dt, align="edge", color="#8a97a6", lw=0)
    a.set_ylabel(tr("chuva (mm\nem 10 min)", "rain (mm\nper 10 min)"), fontsize=7 * f); virgula(a)
    a.set_title(titulo, fontsize=8 * f, loc="left", fontweight="bold")

    def recorte(q):
        tq = np.arange(1, len(q) + 1) * dt
        d = (tq >= 8 - 1e-9) & (tq <= 20 + 1e-9)
        return tq[d], np.array(q)[d]

    picos = []
    if faixa:
        x, baixo = recorte(res["hidrograma_TR25"]["atual_mais_permeavel"])
        _, alto = recorte(res["hidrograma_TR25"]["atual_menos_permeavel"])
        b.fill_between(x, baixo, alto, color=COR["atual"], alpha=0.16, lw=0, label=tr("Atual, faixa do grupo de solo", "Current, soil group range"))
        picos.append(alto.max())
    for c, estilo, largura in series:
        x, y = recorte(res["hidrograma_TR25"][c])
        b.plot(x, y, color=COR[c], lw=largura, ls=estilo, label=f"{NOME[c]}: {tr('pico', 'peak')} {pico(c):.0f} m³/s")
        picos.append(y.max())
    b.set_xlim(8, 20); b.set_ylim(0, max(picos) * 1.12)
    b.set_ylabel(tr("vazão (m³/s)", "discharge (m³/s)"), fontsize=7 * f)
    b.set_xlabel(tr("horas desde o início da chuva", "hours since the rain started"), fontsize=7 * f); virgula(b)
    if celular:
        fig.legend(*b.get_legend_handles_labels(), frameon=False, loc="lower left", fontsize=8, bbox_to_anchor=(0.02, 0.0))
        fig.subplots_adjust(left=0.17, right=0.97, top=0.93, bottom=0.25)
    else:
        b.legend(frameon=False, loc="upper right", fontsize=6.8)
        fig.subplots_adjust(left=0.11, right=0.98, top=0.92, bottom=0.11)
    salvar(fig, nome + tr("", "_en"))


hidrogramas("hidrograma_tr25", [("atual", "-", 1.6), ("adensamento", "--", 1.2)],
            tr("Chuva de 24 h e vazão calculada, TR 25 anos (não calibrado)", "24 h rain and computed flow, 25-year storm (not calibrated)"), 96, faixa=True)
hidrogramas("hidrograma_mapbiomas", [("mb1985", "-", 1.6), ("mb2024", "-", 1.6)],
            tr("TR 25 anos: cobertura de 1985 e de 2024 (não calibrado)", "25-year storm: 1985 and 2024 land cover (not calibrated)"), 92)
hidrogramas("hidrograma_tr25_cel", [("atual", "-", 1.6), ("adensamento", "--", 1.2)],
            tr("Hoje, TR 25 anos (não calibrado)", "Today, 25-year storm (not calibrated)"), 104, faixa=True, celular=True)
hidrogramas("hidrograma_mapbiomas_cel", [("mb1985", "-", 1.6), ("mb2024", "-", 1.6)],
            tr("1985 e 2024, TR 25 anos", "1985 and 2024, 25-year storm"), 98, celular=True)

if not EN:
    # 3) lâmina escoada por tempo de retorno, com a faixa das hipóteses de solo
    tab = res["tabela"]
    TRS = sorted({r["TR_anos"] for r in tab})


    def barras(nome, cenarios, rotular_, titulo):
        fig, ax = plt.subplots(figsize=(136 * mm, 96 * mm))
        larg = 0.8 / len(cenarios)
        for i, c in enumerate(cenarios):
            v = {(r["TR_anos"], r["solo"]): r["Pe_mm"] for r in tab if r["cenario"] == c}
            x = np.arange(len(TRS)) + (i - (len(cenarios) - 1) / 2) * larg
            y = np.array([v[(T, "provavel")] for T in TRS])
            err = [y - np.array([v[(T, "mais_permeavel")] for T in TRS]), np.array([v[(T, "menos_permeavel")] for T in TRS]) - y]
            ax.bar(x, y, larg - 0.03, color=COR[c], label=NOME[c], lw=0)
            ax.errorbar(x, y, yerr=err, fmt="none", ecolor=TINTA, elinewidth=0.7, capsize=2, capthick=0.7)
            if c == rotular_:
                for xi, yi, e in zip(x, y, err[1]):
                    ax.text(xi, yi + e + 3, f"{yi:.0f}", ha="center", fontsize=6.8)
        ax.set_xticks(np.arange(len(TRS)), [f"TR {T}" for T in TRS])
        ax.set_ylabel("escoamento superficial (mm em 24 h)")
        ax.set_title(titulo, fontsize=8, loc="left", fontweight="bold")
        ax.grid(axis="x", visible=False)
        ax.legend(frameon=False, loc="upper left", fontsize=7)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}"))
        fig.subplots_adjust(left=0.09, right=0.98, top=0.93, bottom=0.07)
        salvar(fig, nome)


    barras("escoamento_tr", ("atual", "adensamento"), "atual", "Lâmina escoada hoje e adensada; traço = incerteza do solo")
    # cópias em PNG para conferência visual
    for nome in ("morfometria", "hidrograma_tr25", "hidrograma_mapbiomas", "escoamento_tr"):
        assert (GRAF / f"{nome}.svg").stat().st_size > 1000
    print("gráficos gravados em", GRAF)
print("gráficos em inglês gravados em", GRAF) if EN else None
