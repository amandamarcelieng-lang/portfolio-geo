# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: chuvas de projeto (IDF), escoamento SCS-CN e hidrograma unitário do SCS.

Uso: python-qgis-ltr.bat -P -s hidro_jm_3_chuva.py
Lê e completa geoprocessamento/dados/hidro_jm_resultados.json; grava a tabela em CSV.
Tempo de concentração: Kirpich, escolhido pelo desempenho em bacias urbanas de até 26 km² medido por
Silveira (2005), https://lume.ufrgs.br/handle/10183/231244 (erro médio de 1%, erro padrão de 39%).
Chuva: SGB/CPRM (2013), equação IDF de Niterói, estação Horto Florestal 02243236,
https://rigeo.sgb.gov.br/bitstream/doc/23734/1/rj_niteroi_relatorio_idf_2013.pdf
Modelo NÃO calibrado: não há série de vazão no rio João Mendes.
"""
import csv, json, math
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json"
EST = RAIZ / "estudos/hidrologia-joao-mendes"
res = json.loads(SAIDA.read_text(encoding="utf-8"))
A = res["morfometria"]["area_km2"]
TRS = [2, 10, 25, 50, 100]
DT = 1 / 6                 # h (10 min)
DUR = 24.0                 # h


def idf(T, t):
    """Intensidade (mm/h) para tempo de retorno T (anos) e duração t (h)."""
    if t <= 1:
        a, b, c, d, delta = 6.5985, 10.0027, 14.5338, 22.0042, 7
    else:
        a, b, c, d, delta = 6.1006, 9.2347, 15.1909, 23.0024, 1
    return ((a * math.log(T) + b) * math.log(t + delta / 60) + c * math.log(T) + d) / t


# conferência com o exemplo do próprio relatório: 45 mm em 15 min corresponde a TR de 65 anos
assert abs(idf(65, 0.25) - 180) < 1


def blocos(T, dur=DUR):
    """Hietograma pelo método dos blocos alternados (pico no meio); 24 h por padrão."""
    n = int(round(dur / DT))
    acum = np.array([0.0] + [idf(T, k * DT) * k * DT for k in range(1, n + 1)])
    inc = np.diff(acum)
    assert (inc > 0).all(), "IDF com incremento negativo"
    inc = np.sort(inc)[::-1]
    h = np.zeros(n)
    centro = (n - 1) // 2
    for i, v in enumerate(inc):
        h[centro + ((i + 1) // 2) * (1 if i % 2 else -1)] = v
    return h


def s_mm(cn):
    return 25400 / cn - 254


def excedente(P, cn, lam=0.2):
    """Lâmina escoada acumulada (mm). Para lambda = 0,05, converte S pela relação de Woodward et al. (2003)."""
    S = s_mm(cn)
    if lam == 0.05:
        S = 1.33 * (S / 25.4) ** 1.15 * 25.4
    Ia = lam * S
    P = np.asarray(P, float)
    return np.where(P > Ia, (P - Ia) ** 2 / (P - Ia + S), 0.0)


def cn_umido(cn):
    return 23 * cn / (10 + 0.13 * cn)


# hidrograma unitário adimensional do SCS (NEH, parte 630, cap. 16)
T_TP = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 2.2, 2.4,
        2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.5, 5.0]
Q_QP = [0, .03, .1, .19, .31, .47, .66, .82, .93, .99, 1.0, .99, .93, .86, .78, .68, .56, .46, .39, .33, .28, .207,
        .147, .107, .077, .055, .04, .029, .021, .015, .011, .005, 0]


def hidrograma(ex_inc, tc):
    """Vazão (m³/s) em passos DT a partir dos incrementos de chuva excedente (mm)."""
    tp = DT / 2 + 0.6 * tc
    t = np.arange(0, 5 * tp + DT, DT)
    u = np.interp(t / tp, T_TP, Q_QP)
    u *= A * 1e3 / (u.sum() * DT * 3600)       # volume unitário exato: 1 mm sobre a bacia
    return np.convolve(ex_inc, u)


def evento(T, cn, tc, lam=0.2, dur=DUR):
    h = blocos(T, dur)
    acum = np.cumsum(h)
    ex = excedente(acum, cn, lam)
    q = hidrograma(np.diff(np.concatenate([[0], ex])), tc)
    P, Pe = float(acum[-1]), float(ex[-1])
    return dict(P_mm=round(P, 1), Pe_mm=round(Pe, 2), C=round(Pe / P, 2), volume_mil_m3=round(Pe * A, 0),
                Qp_m3s=round(float(q.max()), 2), t_pico_h=round(float((np.argmax(q) + 1) * DT), 2)), q, h


# ------------------------------------------------------------ tempos de concentração
L = res["morfometria"]["talvegue_km"] * 1000
Y = res["morfometria"]["decl_media_pct"]


def tc_scs(cn):
    """Método do retardo do SCS: tc = tlag / 0,6."""
    l_pes = L / 0.3048
    s_pol = 1000 / cn - 10
    return l_pes ** 0.8 * (s_pol + 1) ** 0.7 / (1900 * Y ** 0.5) / 0.6


cn = res["cn"]
res["tc_h"] = {k: v for k, v in res["tc_h"].items() if not k.startswith("SCS")}
res["tc_h"]["SCS (retardo, CN atual)"] = round(tc_scs(cn["provavel"]["atual"]), 2)
TC = round(res["tc_h"]["Kirpich"], 1)
EP_KIRPICH = 0.39
res["tc_adotado_h"] = TC
print("tc:", res["tc_h"], "adotado", TC)

# ------------------------------------------------------------ resultados principais
CEN = ["mb1985", "mb2024", "atual", "adensamento"]
HIP = ["mais_permeavel", "provavel", "menos_permeavel"]
tabela = []
for T in TRS:
    for hip in HIP:
        for cen in CEN:
            r, _, _ = evento(T, cn[hip][cen], TC)
            tabela.append(dict(TR_anos=T, solo=hip, cenario=cen, CN=cn[hip][cen], **r))
res["tabela"] = tabela
# efeito de cada mudança no volume, calculado sem arredondar a lâmina (mesma conta da planilha)
def lamina(T, c):
    return float(excedente(blocos(T).sum(), c))


res["efeitos"] = {str(T): {hip: dict(historico_pct=100 * (lamina(T, cn[hip]["mb2024"]) / lamina(T, cn[hip]["mb1985"]) - 1),
                                     adensamento_pct=100 * (lamina(T, cn[hip]["adensamento"]) / lamina(T, cn[hip]["atual"]) - 1))
                          for hip in HIP} for T in TRS}
hidros, hieto = {}, None
for cen in CEN:
    _, q, h = evento(25, cn["provavel"][cen], TC)
    hidros[cen] = [round(float(v), 2) for v in q[: int(30 / DT)]]
    hieto = [round(float(v), 2) for v in h]
for hip in ("mais_permeavel", "menos_permeavel"):
    _, q, _ = evento(25, cn[hip]["atual"], TC)
    hidros[f"atual_{hip}"] = [round(float(v), 2) for v in q[: int(30 / DT)]]
res["hidrograma_TR25"] = hidros
res["hietograma_TR25"] = hieto
res["passo_h"] = DT
# a comparação 1985 x 2024 sob outras premissas de cobertura
res["mapbiomas_sensibilidade_TR25"] = []
for nome, v in res["mapbiomas_sensibilidade_cn"].items():
    antes, depois = evento(25, v["mb1985"], TC)[0], evento(25, v["mb2024"], TC)[0]
    res["mapbiomas_sensibilidade_TR25"].append(dict(
        caso=nome, CN_1985=v["mb1985"], CN_2024=v["mb2024"], Qp_1985=antes["Qp_m3s"], Qp_2024=depois["Qp_m3s"],
        volume_pct=100 * (lamina(25, v["mb2024"]) / lamina(25, v["mb1985"]) - 1)))
res["chuva"] = [dict(TR_anos=T, P_1h_mm=round(idf(T, 1), 1), P_tc_mm=round(idf(T, TC) * TC, 1),
                     P_24h_mm=round(idf(T, 24) * 24, 1)) for T in TRS]

# ------------------------------------------------------------ sensibilidade (TR 25, cenário atual)
base_cn = cn["provavel"]["atual"]
base, _, _ = evento(25, base_cn, TC)
casos = [("Base (solo provável, umidade II, Ia = 0,2 S)", base)]


def caso(nome, cn_, tc=TC, lam=0.2, dur=DUR):
    casos.append((nome, evento(25, cn_, tc, lam, dur)[0]))


def h(valor):
    return f"{valor:.1f} h".replace(".", ",")


caso("Solo mais permeável (Argissolo no grupo B)", cn["mais_permeavel"]["atual"])
caso("Solo menos permeável (Argissolo no grupo D)", cn["menos_permeavel"]["atual"])
caso("Umidade antecedente III (solo encharcado)", cn_umido(base_cn))
caso("Ia = 0,05 S (Woodward et al., 2003)", base_cn, lam=0.05)
caso("Impermeabilização 15 pontos menor", res["cn_sensibilidade"]["imperm_menos"])
caso("Impermeabilização 15 pontos maior", res["cn_sensibilidade"]["imperm_mais"])
caso("Cobertura pelo WorldCover 2021", res["cn_sensibilidade"]["worldcover"])
caso("Gleissolo no grupo C", res["cn_sensibilidade"]["gleissolo_c"])
caso("Gleissolo no grupo B", res["cn_sensibilidade"]["gleissolo_b"])
for dur in (3, 6, 12):
    caso(f"Chuva de {dur} h em vez de 24 h", base_cn, dur=float(dur))
caso(f"tc 39% menor, erro padrão de Kirpich ({h(TC * (1 - EP_KIRPICH))})", base_cn, tc=TC * (1 - EP_KIRPICH))
caso(f"tc 39% maior, erro padrão de Kirpich ({h(TC * (1 + EP_KIRPICH))})", base_cn, tc=TC * (1 + EP_KIRPICH))
# sem CN composto: escoamento de cada classe, ponderado pela área
acum = np.cumsum(blocos(25))
ex = sum(frac * excedente(acum, c) for c, frac in res["cn_classes"]["atual"])
q = hidrograma(np.diff(np.concatenate([[0], ex])), TC)
casos.append(("Escoamento por classe, sem CN composto", dict(P_mm=base["P_mm"], Pe_mm=round(float(ex[-1]), 2),
              C=round(float(ex[-1] / acum[-1]), 2), volume_mil_m3=round(float(ex[-1] * A), 0),
              Qp_m3s=round(float(q.max()), 2), t_pico_h=round(float((np.argmax(q) + 1) * DT), 2))))
res["sensibilidade_TR25"] = [dict(caso=n, **v) for n, v in casos]
# faixas com uma premissa mudada de cada vez
res["faixa_pico_TR25"] = [min(v["Qp_m3s"] for _, v in casos), max(v["Qp_m3s"] for _, v in casos)]


def aumento(dur, a, b):
    p = blocos(25, dur).sum()
    return 100 * (float(excedente(p, b)) / float(excedente(p, a)) - 1)


res["historico_por_duracao_TR25"] = {str(d): aumento(float(d), cn["provavel"]["mb1985"], cn["provavel"]["mb2024"]) for d in (3, 6, 12, 24)}
todos = ([r["volume_pct"] for r in res["mapbiomas_sensibilidade_TR25"]] + list(res["historico_por_duracao_TR25"].values())
         + [res["efeitos"]["25"][x]["historico_pct"] for x in HIP])
res["faixa_historico_TR25"] = [min(todos), max(todos)]

# urbanização encurtando o tempo de resposta: tc do SCS próprio de cada cenário
res["pico_tc_por_cenario_TR25"] = {c: dict(tc_h=round(tc_scs(cn["provavel"][c]), 2),
                                           Qp_m3s=evento(25, cn["provavel"][c], tc_scs(cn["provavel"][c]))[0]["Qp_m3s"]) for c in CEN}
SAIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

EST.mkdir(parents=True, exist_ok=True)
NOME_C = dict(mb1985="1985 (MapBiomas)", mb2024="2024 (MapBiomas)", atual="Atual (SIGeo 2023)", adensamento="Adensamento")
NOME_H = dict(mais_permeavel="Mais permeável", provavel="Provável", menos_permeavel="Menos permeável")
with open(EST / "AmandaRodrigues_JoaoMendes_Resultados.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["TR (anos)", "Hipótese de solo", "Cenário", "CN", "Chuva 24 h (mm)", "Escoamento (mm)",
                "Coeficiente", "Volume (mil m³)", "Vazão de pico (m³/s, não calibrada)", "Hora do pico (h)"])
    for r in tabela:
        w.writerow([r["TR_anos"], NOME_H[r["solo"]], NOME_C[r["cenario"]]] +
                   [str(r[k]).replace(".", ",") for k in ("CN", "P_mm", "Pe_mm", "C", "volume_mil_m3", "Qp_m3s", "t_pico_h")])

print("\nTR  solo             cenário        CN     P24    Pe    C    Qp")
for r in tabela:
    if r["solo"] == "provavel":
        print(f'{r["TR_anos"]:>3} {r["solo"]:<16} {r["cenario"]:<12} {r["CN"]:>6} {r["P_mm"]:>6} {r["Pe_mm"]:>6} {r["C"]:>5} {r["Qp_m3s"]:>6}')
print("\nsensibilidade TR25:")
for r in res["sensibilidade_TR25"]:
    print(f'  {r["caso"]:<55} Pe {r["Pe_mm"]:>6}  Qp {r["Qp_m3s"]:>6}')
print("pico com tc por cenário:", res["pico_tc_por_cenario_TR25"])
print("faixas: pico", res["faixa_pico_TR25"], "1985-2024", res["faixa_historico_TR25"], "por duração", res["historico_por_duracao_TR25"])
for hip in HIP:
    for T in TRS:
        v = {r["cenario"]: r for r in tabela if r["TR_anos"] == T and r["solo"] == hip}
        print(hip, T, "1985-2024 +%.0f%% volume | adensamento +%.1f%%" % (
            res["efeitos"][str(T)][hip]["historico_pct"], res["efeitos"][str(T)][hip]["adensamento_pct"]))
print("sensibilidade 1985-2024:", [(r["caso"], r["CN_1985"], r["CN_2024"], round(r["volume_pct"])) for r in res["mapbiomas_sensibilidade_TR25"]])
print("chuva:", res["chuva"])
