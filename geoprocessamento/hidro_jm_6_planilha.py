# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: planilha de resultados (.xlsx) com as contas do SCS-CN em fórmulas.

Uso: python hidro_jm_6_planilha.py
A chuva, o hietograma, o hidrograma unitário, a vazão de pico, o volume e os efeitos são fórmulas;
CN e áreas vêm do SIG. A sensibilidade do pico vem do modelo em Python (hidro_jm_3_chuva.py).
"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as COL

RAIZ = Path(__file__).resolve().parents[1]
res = json.loads((RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json").read_text(encoding="utf-8"))
SAIDA = RAIZ / "estudos/hidrologia-joao-mendes/AmandaRodrigues_JoaoMendes_Resultados.xlsx"

CEN = [("mb1985", "1985 (MapBiomas)"), ("mb2024", "2024 (MapBiomas)"), ("atual", "Atual (SIGeo 2023)"),
       ("adensamento", "Adensamento")]
HIP = [("mais_permeavel", "Mais permeável"), ("provavel", "Provável"), ("menos_permeavel", "Menos permeável")]
TRS = [2, 10, 25, 50, 100]

NORMAL, NEG = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
TITULO = Font(name="Arial", size=13, bold=True)
ENTRADA = Font(name="Arial", size=10, color="0000FF")
CAB = PatternFill("solid", fgColor="EAF1FC")
FIO = Border(bottom=Side(style="thin", color="AAB4BF"))

wb = Workbook()
wb.properties.creator = "Amanda M. P. Rodrigues, estudante de Engenharia"
wb.properties.title = "Bacia do rio João Mendes: chuva e escoamento"


def folha(nome, titulo, larguras):
    ws = wb.create_sheet(nome)
    ws["A1"] = titulo; ws["A1"].font = TITULO
    for i, w in enumerate(larguras):
        ws.column_dimensions[COL(i + 1)].width = w
    return ws


def linha(ws, r, valores, fonte=NORMAL, cab=False, formatos=None):
    for c, v in enumerate(valores, 1):
        x = ws.cell(r, c, v)
        x.font = NEG if cab else fonte
        x.border = FIO
        x.alignment = Alignment(wrap_text=True, vertical="center")
        if cab:
            x.fill = CAB
        elif formatos and c - 1 < len(formatos) and formatos[c - 1]:
            x.number_format = formatos[c - 1]


wb.remove(wb.active)
# ------------------------------------------------------------ Leia-me
ws = folha("Leia-me", "Bacia do rio João Mendes (Niterói, RJ): chuva e escoamento", [24, 40, 90, 14])
ws["A2"] = "Amanda M. P. Rodrigues, estudante de Engenharia. Janeiro/2027. Exercício acadêmico, sem ART/TRT."
ws["A3"] = "Modelo NÃO calibrado: não há série de vazão no rio. Não usar para projeto, obra ou alerta de inundação."
ws["A4"] = "Letra azul: dado de entrada (pode ser alterado para testar). Letra preta: fórmula ou resultado."
for c in ("A2", "A3", "A4"):
    ws[c].font = NORMAL
linha(ws, 6, ["Fonte", "Órgão", "Endereço", "Consulta"], cab=True)
FONTES = [
    ("Modelo digital de terreno 2019 (CC BY 4.0)", "Prefeitura de Niterói", "https://zenodo.org/records/15608807"),
    ("Sub-bacias, hidrografia e uso do solo (camadas 5, 25, 175)", "SIGeo, Prefeitura de Niterói",
     "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer"),
    ("Solos do RJ, 1:250.000 (CC BY-NC)", "Embrapa Solos (GeoInfo)", "https://geoinfo.dados.embrapa.br/catalogue/#/dataset/1680"),
    ("WorldCover 2021 v200 (CC BY 4.0)", "Agência Espacial Europeia", "https://zenodo.org/records/7254221"),
    ("Cobertura e uso da terra, Coleção 11, anos 1985 e 2024 (CC BY 4.0)", "Projeto MapBiomas",
     "https://brasil.mapbiomas.org/en/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/"),
    ("Equação IDF de Niterói (2013), estação 02243236", "Serviço Geológico do Brasil (SGB/CPRM)",
     "https://rigeo.sgb.gov.br/bitstream/doc/23734/1/rj_niteroi_relatorio_idf_2013.pdf"),
    ("Inventário de estações (sem série de vazão no rio)", "ANA", "https://telemetriaws1.ana.gov.br/ServiceANA.asmx"),
    ("TR-55, tabelas de número da curva (1986)", "USDA NRCS",
     "https://directives.nrcs.usda.gov/sites/default/files2/1712930818/31754.pdf"),
    ("Grupos hidrológicos de solos brasileiros (2005)", "Sartori et al., RBRH 10(4)",
     "https://doi.org/10.21168/rbrh.v10n4.p5-18"),
    ("Desempenho das fórmulas de tempo de concentração (2005)", "Silveira, RBRH 10(1)", "https://lume.ufrgs.br/handle/10183/231244"),
    ("Logradouros (camada 150)", "SIGeo, Prefeitura de Niterói",
     "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer/150"),
    ("Plano Municipal de Saneamento, diagnóstico de drenagem (2015)", "Prefeitura de Niterói",
     "https://www.prosustentavel.niteroi.rj.gov.br/wp-content/uploads/2024/11/diagnostico_drenagem.pdf"),
    ("Plano de Contingência 2025-2026", "Defesa Civil de Niterói", "https://www.defesacivildeniteroi.com.br/static/Plancon.pdf"),
    ("Drenagem urbana no vale do rio João Mendes (2010)", "Galvão, UFF", "https://app.uff.br/riuff/handle/1/17277"),
    ("Suscetibilidade à inundação na bacia (resumo)", "Leal, dissertação, UERJ", "https://www.bdtd.uerj.br:8443/handle/1/13446"),
]
for i, f in enumerate(FONTES):
    linha(ws, 7 + i, list(f) + ["01/01/2027"])

# ------------------------------------------------------------ Premissas
pr = folha("Premissas", "Premissas e entradas", [34, 18, 18, 18, 18])
linha(pr, 3, ["Grandeza", "Valor"], cab=True)
linha(pr, 4, ["Área de drenagem (km²)", res["morfometria"]["area_km2"]], ENTRADA)
linha(pr, 5, ["Ia / S", 0.2], ENTRADA)
linha(pr, 6, ["Tempo de concentração adotado (h)", res["tc_adotado_h"]], ENTRADA)
pr["C6"] = "Kirpich (Silveira, 2005), erro padrão de 39%. Mude aqui e os picos são recalculados (até 4,8 h)."; pr["C6"].font = NORMAL
linha(pr, 8, ["IDF, 1 h a 24 h (SGB/CPRM 2013)", "a", "b", "c", "d"], cab=True)
linha(pr, 9, ["Coeficientes (T em anos, t em horas)", 6.1006, 9.2347, 15.1909, 23.0024], ENTRADA)
linha(pr, 10, ["δ (minutos)", 1], ENTRADA)
linha(pr, 12, ["CN composto da bacia"] + [n for _, n in HIP], cab=True)
for i, (c, nome) in enumerate(CEN):
    linha(pr, 13 + i, [nome] + [res["cn"][h][c] for h, _ in HIP], ENTRADA, formatos=[None] + ["0.00"] * 3)
pr["A17"] = "Grupo do Argissolo: B, C e D nas três hipóteses; Gleissolo sempre D (Sartori et al., 2005)."
pr["A17"].font = NORMAL
linha(pr, 18, ["Fração impermeável por classe", "Fração"], cab=True)
for i, (k, v) in enumerate(res["fracao_impermeavel"].items()):
    linha(pr, 19 + i, [k, v], formatos=[None, "0%"])
pr.cell(20 + len(res["fracao_impermeavel"]), 1,
        "Premissa adotada antes do CN; alterar aqui não refaz os mapas nem o CN.").font = NORMAL

pr.cell(22 + len(res["fracao_impermeavel"]), 1,
        f"MapBiomas, área urbanizada: {res['mapbiomas_impermeavel_urbano']:.0%} impermeável. "
        "Mosaico de usos: área aberta em condição regular.").font = NORMAL

# ------------------------------------------------------------ hidrograma unitário do SCS
PASSOS_HU, PASSOS_CHUVA, PAD = 90, 144, 89
hu = folha("HU", "Hidrograma unitário do SCS (NEH, parte 630, capítulo 16)", [22, 12, 4, 8, 9, 9, 9, 22, 18])
linha(hu, 3, ["Passo de tempo (min)", 10])
linha(hu, 4, ["Tempo de pico Tp (h)", "=B3/60/2+0.6*Premissas!B6"], formatos=[None, "0.000"])
linha(hu, 5, ["Área (km²)", "=Premissas!B4"])
T_TP = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 2.2, 2.4,
        2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.5, 5.0]
Q_QP = [0, .03, .1, .19, .31, .47, .66, .82, .93, .99, 1.0, .99, .93, .86, .78, .68, .56, .46, .39, .33, .28, .207,
        .147, .107, .077, .055, .04, .029, .021, .015, .011, .005, 0]
linha(hu, 7, ["t / Tp (adimensional)", "q / qp"], cab=True)
for i, (x, y) in enumerate(zip(T_TP, Q_QP)):
    linha(hu, 8 + i, [x, y], ENTRADA)
for c, t in zip("DEFGHI", ["Passo", "t (h)", "t / Tp", "q / qp", "U (m³/s por mm)", "U invertido"]):
    hu[c + "7"] = t; hu[c + "7"].font = NEG; hu[c + "7"].fill = CAB
fim_t = 7 + len(T_TP)
xs_, ys_ = f"$A$8:$A${fim_t}", f"$B$8:$B${fim_t}"
for i in range(PASSOS_HU):
    r = 8 + i
    k = f"MATCH(F{r},{xs_},1)"
    hu[f"D{r}"] = i
    hu[f"E{r}"] = f"=D{r}*$B$3/60"
    hu[f"F{r}"] = f"=E{r}/$B$4"
    hu[f"G{r}"] = (f"=IF(F{r}>=5,0,INDEX({ys_},{k})+(F{r}-INDEX({xs_},{k}))/(INDEX({xs_},{k}+1)-INDEX({xs_},{k}))"
                   f"*(INDEX({ys_},{k}+1)-INDEX({ys_},{k})))")
    hu[f"H{r}"] = f"=G{r}*$B$5*1000/(SUM($G$8:$G${7 + PASSOS_HU})*$B$3*60)"
    hu[f"I{r}"] = f"=INDEX($H$8:$H${7 + PASSOS_HU},{PASSOS_HU}-D{r})"
    for c, f in zip("DEFGHI", ["0", "0.00", "0.000", "0.000", "0.000", "0.000"]):
        hu[c + str(r)].font = NORMAL; hu[c + str(r)].number_format = f
hu.freeze_panes = "A8"

# ------------------------------------------------------------ hietograma de 24 h por blocos alternados
ch = folha("Chuva", "Chuva de 24 h por blocos alternados, passo de 10 min (mm)", [12, 10, 10] + [11] * 15)
linha(ch, 3, ["IDF até 1 h: a, b, c, d, δ", 6.5985, 10.0027, 14.5338, 22.0042, 7], ENTRADA)
centro = (PASSOS_CHUVA - 1) // 2
posto = [0] * PASSOS_CHUVA
for i in range(PASSOS_CHUVA):
    posto[centro + ((i + 1) // 2) * (1 if i % 2 else -1)] = i + 1
linha(ch, 5, ["Passo", "t (h)", "Posto"] + [f"Incr. TR {T}" for T in TRS] + [f"Bloco TR {T}" for T in TRS]
      + [f"Acum. TR {T}" for T in TRS], cab=True)


def idf_acum(k, T):
    """Altura de chuva (mm) acumulada em k passos, pela equação curta até 1 h e pela longa depois."""
    if k == 0:
        return "0"
    t = f"({k}*HU!$B$3/60)"
    if k <= 6:
        return (f"(($B$3*LN({T})+$C$3)*LN({t}+$F$3/60)+$D$3*LN({T})+$E$3)")
    return (f"((Premissas!$B$9*LN({T})+Premissas!$C$9)*LN({t}+Premissas!$B$10/60)"
            f"+Premissas!$D$9*LN({T})+Premissas!$E$9)")


for m_ in range(PASSOS_CHUVA):
    r = 6 + m_
    ch.cell(r, 1, m_ + 1); ch.cell(r, 2, f"=A{r}*HU!$B$3/60"); ch.cell(r, 3, posto[m_])
    for j, T in enumerate(TRS):
        inc, blo, acu = COL(4 + j), COL(9 + j), COL(14 + j)
        ch[f"{inc}{r}"] = f"={idf_acum(m_ + 1, T)}-{idf_acum(m_, T)}"
        ch[f"{blo}{r}"] = f"=LARGE({inc}$6:{inc}${5 + PASSOS_CHUVA},$C{r})"
        ch[f"{acu}{r}"] = f"=SUM({blo}$6:{blo}{r})"
    for c in range(1, 19):
        ch.cell(r, c).font = NORMAL
        ch.cell(r, c).number_format = "0" if c in (1, 3) else "0.00"
ch.freeze_panes = "D6"

# ------------------------------------------------------------ chuva excedente e hidrogramas, uma coluna por caso
combos = [(T, h, c) for T in TRS for h, _ in HIP for c, _ in CEN]
nome_h, nome_c = dict(HIP), dict(CEN)
exc = folha("Excedente", "Chuva excedente em cada passo (mm), SCS-CN", [10] + [13] * len(combos))
hid = folha("Hidrogramas", "Vazão calculada (m³/s), não calibrada", [16] + [13] * len(combos))
INICIO = 6                                  # primeira linha de dados
TEMPESTADE = INICIO + PAD                   # a chuva começa depois das linhas de zero
ULTIMA = TEMPESTADE + PASSOS_CHUVA - 1 + PAD
for ws, rotulos in ((exc, ("CN", "S (mm)")), (hid, ("Pico (m³/s)", "Hora do pico (h)"))):
    ws["A2"] = "Caso"; ws["A3"] = rotulos[0]; ws["A4"] = rotulos[1]; ws["A5"] = "t (h)"
    for c in ("A2", "A3", "A4", "A5"):
        ws[c].font = NEG; ws[c].fill = CAB
for r in range(TEMPESTADE, ULTIMA + 1):
    for ws in (exc, hid):
        ws.cell(r, 1, f"={r - TEMPESTADE + 1}*HU!$B$3/60").number_format = "0.00"
        ws.cell(r, 1).font = NORMAL
coluna = {}
for n_, (T, h, c) in enumerate(combos):
    x = COL(2 + n_); coluna[T, h, c] = x
    for ws in (exc, hid):
        ws[f"{x}2"] = f"TR {T} · {nome_c[c]} · {nome_h[h].lower()}"
        ws[f"{x}2"].font = NEG; ws[f"{x}2"].fill = CAB; ws[f"{x}2"].alignment = Alignment(wrap_text=True, vertical="center")
    j, i = [k for k, _ in HIP].index(h), [k for k, _ in CEN].index(c)
    exc[f"{x}3"] = f"=Premissas!{'BCD'[j]}{13 + i}"; exc[f"{x}4"] = f"=25400/{x}3-254"
    exc[f"{x}3"].number_format = exc[f"{x}4"].number_format = "0.0"
    acu = COL(14 + TRS.index(T))

    def pe(P, x=x):
        return (f"IF({P}>Premissas!$B$5*{x}$4,({P}-Premissas!$B$5*{x}$4)^2/({P}+(1-Premissas!$B$5)*{x}$4),0)")

    for r in range(INICIO, ULTIMA + 1):
        m_ = r - TEMPESTADE
        if not 0 <= m_ < PASSOS_CHUVA:
            exc[f"{x}{r}"] = 0
        elif m_ == 0:
            exc[f"{x}{r}"] = "=" + pe(f"Chuva!{acu}6")
        else:
            exc[f"{x}{r}"] = f"={pe(f'Chuva!{acu}{6 + m_}')}-{pe(f'Chuva!{acu}{5 + m_}')}"
        exc[f"{x}{r}"].number_format = "0.00"
    for r in range(TEMPESTADE, ULTIMA + 1):
        hid[f"{x}{r}"] = f"=SUMPRODUCT(Excedente!{x}{r - PAD}:{x}{r},HU!$I$8:$I${7 + PASSOS_HU})"
        hid[f"{x}{r}"].number_format = "0.0"
    hid[f"{x}3"] = f"=MAX({x}{TEMPESTADE}:{x}{ULTIMA})"
    hid[f"{x}4"] = f"=INDEX($A${TEMPESTADE}:$A${ULTIMA},MATCH({x}3,{x}{TEMPESTADE}:{x}{ULTIMA},0))"
    hid[f"{x}3"].number_format = "0.0"; hid[f"{x}4"].number_format = "0.00"
exc.freeze_panes = "B6"; hid.freeze_panes = f"B{TEMPESTADE}"
hid.freeze_panes = "B5"
for r in range(INICIO, TEMPESTADE):
    exc.row_dimensions[r].hidden = True
    hid.row_dimensions[r].hidden = True

# ------------------------------------------------------------ Escoamento (fórmulas)
es = folha("Escoamento", "Escoamento em 24 h pelo SCS-CN", [10, 18, 30, 8, 12, 10, 14, 12, 14, 18, 12])
linha(es, 3, ["TR (anos)", "Hipótese de solo", "Cenário", "CN", "Chuva 24 h (mm)", "S (mm)", "Escoamento (mm)",
              "Coeficiente", "Volume (mil m³)", "Vazão de pico (m³/s, não calibrada)", "Hora do pico (h)"], cab=True)
tab = {(r["TR_anos"], r["solo"], r["cenario"]): r for r in res["tabela"]}
pos, r = {}, 4
for T in TRS:
    for j, (h, nh) in enumerate(HIP):
        for i, (c, nc) in enumerate(CEN):
            cn_ref = f"=Premissas!{'BCD'[j]}{13 + i}"
            chuva = (f"=(Premissas!$B$9*LN(A{r})+Premissas!$C$9)*LN(24+Premissas!$B$10/60)"
                     f"+Premissas!$D$9*LN(A{r})+Premissas!$E$9")
            escoa = f"=IF(E{r}>Premissas!$B$5*F{r},(E{r}-Premissas!$B$5*F{r})^2/(E{r}+(1-Premissas!$B$5)*F{r}),0)"
            linha(es, r, [T, nh, nc, cn_ref, chuva, f"=25400/D{r}-254", escoa, f"=G{r}/E{r}", f"=G{r}*Premissas!$B$4",
                          f"=Hidrogramas!{coluna[T, h, c]}3", f"=Hidrogramas!{coluna[T, h, c]}4"],
                  formatos=["0", None, None, "0.0", "0.0", "0.0", "0.0", "0.00", "#,##0", "0.0", "0.00"])
            pos[T, h, c] = r
            r += 1
es.freeze_panes = "A4"

# ------------------------------------------------------------ Efeitos (fórmulas)
ef = folha("Efeitos", "Volume escoado a mais em cada mudança de cobertura", [10, 22, 26, 26])
linha(ef, 3, ["TR (anos)", "Hipótese de solo", "De 1985 a 2024 (MapBiomas)", "Adensamento (× atual)"], cab=True)
r = 4
for T in TRS:
    for h, nh in HIP:
        linha(ef, r, [T, nh, f"=Escoamento!G{pos[T, h, 'mb2024']}/Escoamento!G{pos[T, h, 'mb1985']}-1",
                      f"=Escoamento!G{pos[T, h, 'adensamento']}/Escoamento!G{pos[T, h, 'atual']}-1"],
              formatos=["0", None, "0.0%", "0.0%"])
        r += 1

# ------------------------------------------------------------ Sensibilidade
se = folha("Sensibilidade", "Sensibilidade (TR 25 anos, cenário atual)", [56, 18, 18, 22])
linha(se, 3, ["Caso", "Escoamento (mm)", "Vazão de pico (m³/s)", "Pico em relação à base"], cab=True)
for i, c in enumerate(res["sensibilidade_TR25"]):
    linha(se, 4 + i, [c["caso"], c["Pe_mm"], c["Qp_m3s"], f"=C{4 + i}/$C$4-1"], formatos=[None, "0.0", "0.0", "+0%;-0%;0%"])
n = 5 + len(res["sensibilidade_TR25"])
se["A2"] = "Valores calculados no modelo em Python: não mudam quando a planilha é editada."; se["A2"].font = NORMAL
linha(se, n, ["Tempo de concentração do SCS próprio de cada cenário", "tc (h)", "Vazão de pico (m³/s)"], cab=True)
for i, (c, nome) in enumerate(CEN):
    v = res["pico_tc_por_cenario_TR25"][c]
    linha(se, n + 1 + i, [nome, v["tc_h"], v["Qp_m3s"]], formatos=[None, "0.00", "0.0"])

# a comparação 1985 x 2024 sob outras premissas, com o volume em fórmula
b = n + len(CEN) + 3
linha(se, b - 1, ["1985 x 2024 sob outras premissas de cobertura (TR 25, solo provável)"], cab=True)
linha(se, b, ["Premissa", "CN 1985", "CN 2024", "Volume a mais em 2024"], cab=True)
chuva25 = f"Escoamento!$E${pos[25, 'provavel', 'atual']}"


def lamina(cel):
    S = f"(25400/{cel}-254)"
    return f"({chuva25}-Premissas!$B$5*{S})^2/({chuva25}+(1-Premissas!$B$5)*{S})"


for i, c in enumerate(res["mapbiomas_sensibilidade_TR25"]):
    k = b + 1 + i
    linha(se, k, [c["caso"], c["CN_1985"], c["CN_2024"], f"={lamina(f'C{k}')}/({lamina(f'B{k}')})-1"],
          formatos=[None, "0.00", "0.00", "0.0%"])
    for col in (2, 3):
        se.cell(k, col).font = ENTRADA

# ------------------------------------------------------------ Morfometria
m, d = res["morfometria"], res["delimitacao"]
mo = folha("Morfometria", "Morfometria e tempo de concentração", [52, 16, 12])
linha(mo, 3, ["Grandeza", "Valor", "Unidade"], cab=True)
itens = [("Área delimitada no MDT", m["area_km2"], "km²"),
         ("Área do polígono oficial (SIGeo)", res["oficial"]["area_geometria_km2"], "km²"),
         ("Sobreposição (interseção ÷ união)", d["com_hidrografia"]["sobreposicao_iou"], ""),
         ("Perímetro (contorno generalizado em 30 m)", m["perimetro_km"], "km"),
         ("Coeficiente de compacidade (Kc)", m["kc"], ""), ("Fator de forma (Kf)", m["kf"], ""),
         ("Altitude mínima", m["cota_min_m"], "m"), ("Altitude média", m["cota_media_m"], "m"),
         ("Altitude máxima", m["cota_max_m"], "m"), ("Declividade média do terreno", m["decl_media_pct"], "%"),
         ("Talvegue mais longo", m["talvegue_km"], "km"),
         ("Declividade do talvegue (10–85%)", m["decl_talvegue_1085_m_m"], "m/m"),
         ("Hidrografia SIGeo na bacia", m["hidrografia_sigeo_km"], "km"),
         ("Densidade de drenagem (SIGeo)", m["dd_sigeo_km_km2"], "km/km²")]
itens += [(f"Tempo de concentração: {k}", v, "h") for k, v in res["tc_h"].items()]
for i, it in enumerate(itens):
    linha(mo, 4 + i, list(it))

# ------------------------------------------------------------ Uso e solos
us = folha("Uso e solos", "Área por classe de cobertura e por ordem de solo (km²)", [46, 28, 18, 18])


def bloco(ini, titulo, colunas, dados):
    """Tabela de áreas com linha de total em fórmula; devolve a próxima linha livre."""
    linha(us, ini, [titulo] + [n for n, _ in colunas], cab=True)
    for i, k in enumerate(dados):
        linha(us, ini + 1 + i, [k] + [d.get(k, 0) for _, d in colunas], formatos=[None] + ["0.00"] * len(colunas))
    t = ini + 1 + len(dados)
    linha(us, t, ["Total"] + [f"=SUM({c}{ini + 1}:{c}{t - 1})" for c in "BCD"[:len(colunas)]], NEG,
          formatos=[None] + ["0.00"] * len(colunas))
    return t + 2


u = res["uso_area_km2"]
r = bloco(3, "Classe (SIGeo 2023)", [("Atual", u["atual"]), ("Adensamento", u["adensamento"])],
          list(dict.fromkeys([*u["atual"], *u["adensamento"]])))
mb_ = res["mapbiomas_area_km2"]
r = bloco(r, "Classe (MapBiomas)", [("1985", mb_["1985"]), ("2024", mb_["2024"])], list(dict.fromkeys([*mb_["1985"], *mb_["2024"]])))
linha(us, r, ["De (1985)", "Para (2024)", "Área (km²)"], cab=True)
for i, tr_ in enumerate([t for t in res["mapbiomas_transicoes"] if t["area_km2"] >= 0.1]):
    linha(us, r + 1 + i, [tr_["de"], tr_["para"], tr_["area_km2"]], formatos=[None, None, "0.00"])
    ult = r + 1 + i
r = ult + 2
linha(us, r, ["Unidade de solo (Embrapa)", "Ordem", "Área (km²)"], cab=True)
for i, s in enumerate(res["solos"]):
    linha(us, r + 1 + i, [s["sigla"], (s["ordem"] or "Água").capitalize(), s["area_km2"]], formatos=[None, None, "0.00"])

for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToHeight = 0
wb.save(SAIDA)
print("planilha gravada:", SAIDA.name)
