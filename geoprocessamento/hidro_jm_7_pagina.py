# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: página de prévia do estudo, com os números lidos do resultado do modelo.

Uso: python hidro_jm_7_pagina.py   (grava ../estudo-bacia-joao-mendes.html e a tradução em ../idioma/)
"""
import html, json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
res = json.loads((RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json").read_text(encoding="utf-8"))
BASE = "estudos/hidrologia-joao-mendes"
NOME = "AmandaRodrigues_JoaoMendes"


def v(x, casas=0):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


tab = {(r["TR_anos"], r["solo"], r["cenario"]): r for r in res["tabela"]}
ef = res["efeitos"]
HIPS = ("mais_permeavel", "provavel", "menos_permeavel")
m = res["morfometria"]
sens = {r["caso"]: r for r in res["sensibilidade_TR25"]}
base = sens["Base (solo provável, umidade II, Ia = 0,2 S)"]
enchar = sens["Umidade antecedente III (solo encharcado)"]
mais = sens["Solo mais permeável (Argissolo no grupo B)"]
menos = sens["Solo menos permeável (Argissolo no grupo D)"]
tcc = res["pico_tc_por_cenario_TR25"]
vazios = res["uso_area_km2"]["atual"]["Não edificado ou subutilizado"]
mba = res["mapbiomas_area_km2"]
u85, u24 = mba["1985"]["Área urbanizada"], mba["2024"]["Área urbanizada"]
prem = res["mapbiomas_sensibilidade_TR25"]
co, lit = res["conferencias"], res["literatura"]
fx, fh = res["faixa_pico_TR25"], res["faixa_historico_TR25"]
dur = res["historico_por_duracao_TR25"]
hoje = tab[25, "provavel", "atual"]
d_ = res["delimitacao"]
TC = res["tc_adotado_h"]
imp_pct = 100 * co["impermeavel_hoje_km2"] / m["area_km2"]
G = next(o for o in res["ocorrencias"] if o["codigo"] == "G")
exu = d_["exutorio"]
dist_g = ((G["x"] - exu[0]) ** 2 + (G["y"] - exu[1]) ** 2) ** 0.5 / 1000
cotas = res["cotas_defesa_civil_m"]


def faixa(T, chave):
    vals = [ef[str(T)][h][chave] for h in HIPS]
    casas = 0 if min(vals) >= 10 else 1
    return f"+{v(ef[str(T)]['provavel'][chave], casas)}% <small>({v(min(vals), casas)} a {v(max(vals), casas)})</small>"


CAB_EN = {
    "Tempo de retorno": "Return period", "Chuva em 24 h": "24 h rainfall", "Escoado 1985": "Runoff 1985",
    "Escoado 2024": "Runoff 2024", "Pico 1985": "Peak 1985", "Pico 2024": "Peak 2024", "Escoado hoje": "Runoff today",
    "Escoado adensado": "Runoff with infill", "Pico hoje": "Peak today", "Pico adensado": "Peak with infill",
    "Volume a mais com o adensamento": "Extra volume with infill", "O que mudou (TR 25, hoje)": "What changed (25-year storm, today)",
    "Escoado": "Runoff", "Pico": "Peak", "Premissa de cobertura (TR 25)": "Land cover assumption (25-year storm)",
    "CN 1985": "CN 1985", "CN 2024": "CN 2024", "Volume a mais": "Extra volume", "O que comparei": "What I compared",
    "Neste estudo": "In this study", "Em outra fonte ou outro jeito": "Another source or method", "Dado": "Data",
    "Órgão ou autor": "Agency or author", "Endereço": "Address", "Licença ou tipo": "Licence or type",
    "Altura acima do leito": "Height above the channel", "Área": "Area", "Parte da bacia": "Share of the basin",
    "Vias nessa área": "Streets in it", "Altura": "Height", "Ruas citadas": "Reported streets",
    "Ruas da bacia": "All basin streets", "Ruas da planície": "Plain streets",
    "Sorteios que igualam": "Random draws that match"}


def tabela(cab, linhas, ident=None, titulos=None):
    th = "".join(f"<th scope=col>{c}</th>" for c in (titulos or cab))
    rot = [html.escape(c, quote=True) for c in cab]
    rot_en = [html.escape(CAB_EN[c], quote=True) for c in cab]
    tr = "".join("<tr>" + "".join(f'<td data-l="{rot[i]}" data-l-en="{rot_en[i]}">{c}</td>' for i, c in enumerate(l)) + "</tr>" for l in linhas)
    abre = f'<table id="{ident}">' if ident else "<table>"
    return f'<div class="rol">{abre}<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


t_hist = tabela(["Tempo de retorno", "Chuva em 24 h", "Escoado 1985", "Escoado 2024", "Pico 1985", "Pico 2024"], [
    [f"{T} anos", f"{v(tab[T, 'provavel', 'mb1985']['P_mm'])} mm", f"{v(tab[T, 'provavel', 'mb1985']['Pe_mm'])} mm",
     f"{v(tab[T, 'provavel', 'mb2024']['Pe_mm'])} mm", f"{v(tab[T, 'provavel', 'mb1985']['Qp_m3s'])} m³/s",
     f"{v(tab[T, 'provavel', 'mb2024']['Qp_m3s'])} m³/s"] for T in (2, 10, 25, 50, 100)])
t_res = tabela(["Tempo de retorno", "Chuva em 24 h", "Escoado hoje", "Escoado adensado", "Pico hoje", "Pico adensado"], [
    [f"{T} anos", f"{v(tab[T, 'provavel', 'atual']['P_mm'])} mm", f"{v(tab[T, 'provavel', 'atual']['Pe_mm'])} mm",
     f"{v(tab[T, 'provavel', 'adensamento']['Pe_mm'])} mm", f"{v(tab[T, 'provavel', 'atual']['Qp_m3s'])} m³/s",
     f"{v(tab[T, 'provavel', 'adensamento']['Qp_m3s'])} m³/s"] for T in (2, 10, 25, 50, 100)])
t_ef = tabela(["Tempo de retorno", "Volume a mais com o adensamento"],
              [[f"{T} anos", faixa(T, "adensamento_pct")] for T in (2, 10, 25, 50, 100)])
t_sens = tabela(["O que mudou (TR 25, hoje)", "Escoado", "Pico"],
                [[html.escape(r["caso"].replace("Base (solo provável, umidade II, Ia = 0,2 S)", "Nada: é o caso adotado")),
                  f"{v(r['Pe_mm'])} mm", f"{v(r['Qp_m3s'])} m³/s"] for r in res["sensibilidade_TR25"]])
NOMES_P = {"Base (mosaico em condição regular, urbano 65% impermeável)": "Base adotada",
           "Mosaico de usos como área aberta em boa condição": "Mosaico de usos como área aberta em boa condição",
           "Mosaico de usos como lavoura": "Mosaico de usos como lavoura",
           "Área urbanizada 15 pontos menos impermeável": "Área urbanizada 50% impermeável",
           "Área urbanizada 15 pontos mais impermeável": "Área urbanizada 80% impermeável",
           "Gleissolo no grupo C": "Gleissolo no grupo C", "Gleissolo no grupo B": "Gleissolo no grupo B",
           "1985 com 14% da bacia urbanizada, como em 1976": "1985 com 14% da bacia urbanizada, como em 1976",
           "1985 com 14% da bacia toda impermeável": "1985 com 14% da bacia toda impermeável"}
t_prem = tabela(["Premissa de cobertura (TR 25)", "CN 1985", "CN 2024", "Volume a mais"],
                [[NOMES_P[r["caso"]], v(r["CN_1985"], 1), v(r["CN_2024"], 1), f"+{v(r['volume_pct'])}%"] for r in prem])

t_conf = tabela(["O que comparei", "Neste estudo", "Em outra fonte ou outro jeito"], [
    ["Área da bacia", f"{v(m['area_km2'], 2)} km²",
     f"{v(res['oficial']['area_geometria_km2'], 2)} km² (polígono do SIGeo) e {v(lit['pmsb_2015']['area_km2'], 2)} km² (plano de saneamento)"],
    ["Área sem rebaixar a hidrografia no relevo", f"{v(m['area_km2'], 2)} km²", f"{v(d_['sem_hidrografia']['area_km2'], 2)} km²"],
    ["Densidade de drenagem", f"{v(m['dd_sigeo_km_km2'], 2)} km/km²", f"{v(lit['pmsb_2015']['dd_km_km2'], 2)} km/km² (plano de saneamento)"],
    ["Altitude máxima", f"{v(m['cota_max_m'])} m", f"{v(lit['pmsb_2015']['cota_max_m'])} m (plano de saneamento)"],
    ["Área construída hoje", f"{v(co['construido_sigeo_km2'], 2)} km² (SIGeo)",
     f"{v(co['urbano_mapbiomas_km2'], 2)} km² (MapBiomas 2024), com {v(co['concordancia_pct'])}% de sobreposição"],
    ["Área impermeável", f"{v(co['impermeavel_hoje_km2'], 2)} km² (minhas premissas)",
     f"{v(lit['leal_2019']['edificado_km2'], 2)} km² edificados em ortofotos de 2014 (Leal e Rocha Leão)"],
    ["Galeria da Estrada Francisco da Cruz Nunes", f"{v(dist_g, 2)} km da foz, em linha reta", "1,35 km da laguna (Galvão)"],
    ["Posição do sensor de nível", "cruzamento do rio com a Avenida Irene Lopes Sodré", "a 7 m da coordenada publicada pela Prefeitura"]])

# altura acima do leito (hidro_jm_4b_altura_leito.py): triagem, não validada
R = json.loads((RAIZ / "geoprocessamento/dados/hidro_jm_altura_leito.json").read_text(encoding="utf-8"))
T = {t["h"]: t for t in R["tabela"]}
principal = str(R["limiar_km2"])
C = {x["h"]: x for x in R["conjunto"] if x["limiar"] == R["limiar_km2"]}
S = R["sensibilidade"]
p6 = next(p for p in R["pontos"] if p["codigo"] == "6")["limiares"][principal]
PRANCHA = f"{BASE}/{NOME}_Prancha05_AlturaAcimaDoLeito.pdf"
PMSB = lit["pmsb_2015"]["url"]


def link(url, rotulo):
    return f'<a href="{url}" target="_blank" rel="noopener">{rotulo}</a>'


def secao(en):
    """Seção em um idioma. A estrutura é a mesma nos dois, para casar os blocos na tradução."""
    def L(pt, ingles):
        return ingles if en else pt

    def n(x, casas=1):
        return f"{x:,.{casas}f}" if en else v(x, casas)

    def tab_alt(ident, cabecas, linhas):
        cab = [L(pt, ingles) for pt, ingles in cabecas]
        return tabela([pt for pt, _ in cabecas], linhas, ident=ident, titulos=cab)

    nomes = [f"{r['tipo']} {r['nome']}" for r in R["ruas"]]
    lista = ", ".join(nomes[:-1]) + L(" e ", " and ") + nomes[-1]
    fontes = {}
    for rua in R["ruas"]:
        for veiculo, data, url in rua["fontes"]:
            if en:
                veiculo = veiculo.replace("alagamento com esgoto", "flooding mixed with sewage")
            meses = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
            dia = f"{int(data[8:])} {meses[int(data[5:7]) - 1]} {data[:4]}" if en else f"{data[8:]}/{data[5:7]}/{data[:4]}"
            fontes[url] = f"{veiculo}, {dia}"
    alturas = tab_alt("t3d", [("Altura acima do leito", "Height above the channel"), ("Área", "Area"),
                             ("Parte da bacia", "Share of the basin"), ("Vias nessa área", "Streets in it")],
                     [[f"{n(h)} m", f"{n(T[h]['km2'], 2)} km²", f"{n(T[h]['pct'])}%", f"{n(T[h]['vias_km'])} km"] for h in (1.0, 2.0, 3.0)])
    teste = tab_alt("tteste", [("Altura", "Height"), ("Ruas citadas", "Reported streets"), ("Ruas da bacia", "All basin streets"),
                              ("Ruas da planície", "Plain streets"), ("Sorteios que igualam", "Random draws that match")],
                   [[f"{n(h)} m", f"{n(C[h]['ruas_citadas_pct'], 0)}%", f"{n(C[h]['bacia']['media_ruas_pct'], 0)}%",
                     f"{n(C[h]['planicie']['media_ruas_pct'], 0)}%", f"{n(C[h]['planicie']['sorteios_iguais_ou_maiores_pct'], 0)}%"]
                    for h in (1.0, 2.0, 3.0)])
    nr = len(R["ruas"])
    sorteio2 = n(C[2.0]["planicie"]["sorteios_iguais_ou_maiores_pct"], 0)
    titulo = L("Onde o terreno é baixo em relação ao <em>rio</em>", "Where the ground is low relative to the <em>river</em>")
    aviso = L("<b>Triagem conceitual.</b> Não é mapa de inundação nem previsão. Testei contra os poucos registros que achei e <b>não está validada</b>.",
              "<b>Conceptual screening.</b> This is not a flood map or a forecast. I tested it against the few records I found and it is <b>not validated</b>.")
    metodo = L("Para cada célula de 5 m do modelo de terreno, calculei a altura até o ponto do leito para onde a água daquele terreno escoa (método HAND). No modelo 3D, o controle deslizante destaca em azul o que fica até a altura escolhida, e as ruas em laranja são as noticiadas como alagadas. Os marcadores mostram o ponto de alagamento (em vermelho), o sensor de nível e a galeria trocada em 2005; os dois últimos são só referências de posição.",
               "For each 5 m cell of the terrain model, I computed its height above the channel point that the ground drains to (HAND method). In the 3D model, the slider highlights in blue what lies within the chosen height, and the orange streets are the ones reported as flooded. The markers show the flood point (in red), the level sensor and the culvert replaced in 2005; the last two are location references only.")
    alt = L("Mapa da bacia do rio João Mendes com o terreno até 3 m acima do leito em tons de azul e as ruas noticiadas como alagadas em laranja",
            "Map of the João Mendes river basin with ground up to 3 m above the channel in shades of blue and the reported streets in orange")
    legenda = L("Na imagem, exportada do QGIS: terreno até 1, 2 e 3 m acima do leito, em três tons de azul.",
                "Image exported from QGIS: ground up to 1, 2 and 3 m above the channel, in three shades of blue.")
    abrir_pdf = link(PRANCHA, L("Abrir a prancha em PDF", "Open the map sheet (PDF, in Portuguese)"))
    p_teste = L(f"Comparei a mancha com {nr} ruas que a imprensa cita como alagadas: {lista}. A medida é a parte da extensão de cada rua que cai dentro da mancha.",
                f"I compared the highlighted area with {nr} streets that local news reports as flooded: {lista}. The measure is the share of each street's length that falls inside it.")
    p_acaso = L(f"As ruas citadas ficam mais dentro da mancha que a média. Mas, na última coluna, grupos de {nr} ruas sorteadas na planície chegam ao mesmo valor ou mais com frequência: a 2 m, em {sorteio2}% dos sorteios. <b>Com tão poucas ruas, não dá para separar o resultado do acaso.</b>",
                f"The reported streets fall inside the area more than average. But, as the last column shows, groups of {nr} streets drawn at random from the plain often reach the same figure or more: at 2 m, in {sorteio2}% of draws. <b>With so few streets, the result cannot be told apart from chance.</b>")
    plano_pt, plano_en = link(PMSB, "plano de saneamento"), link(PMSB, "city sanitation plan")
    p_ponto = L(f"O único ponto de alagamento com endereço que localizei no {plano_pt} fica {n(p6['hand_m'], 2)} m acima do leito.",
                f"The only flood point with an address that I could locate in the {plano_en} is {n(p6['hand_m'], 2)} m above the channel.")
    p_leito = L(f"Considerei leito o que drena pelo menos {n(R['limiar_km2'])} km². A 2 m de altura, a área destacada seria de {n(S['1.0']['2.0'], 2)} km² com 1,0 km² e de {n(S['0.1']['2.0'], 2)} km² com 0,1 km², contra {n(S[principal]['2.0'], 2)} km² com o valor adotado.",
                f"I treated as channel whatever drains at least {n(R['limiar_km2'])} km². At 2 m, the highlighted area would be {n(S['1.0']['2.0'], 2)} km² with 1.0 km² and {n(S['0.1']['2.0'], 2)} km² with 0.1 km², against {n(S[principal]['2.0'], 2)} km² with the value I used.")
    itens = [L("As fontes não dizem em que trecho de cada rua houve alagamento.", "The sources do not say which stretch of each street flooded."),
             L("Parte dos episódios ocorreu durante obras de drenagem no bairro, que o modelo não representa.", "Some of the events happened during drainage works in the district, which the model does not represent."),
             L("Na Rua 56, o relato mistura alagamento com esgoto.", "For Rua 56, the report mixes flooding with sewage."),
             L("Chuva, vazão, tempo, galerias, bueiros, maré e o nível da lagoa não entram no cálculo.", "Rainfall, flow, timing, storm drains, culverts, tide and lagoon level are not part of the calculation.")]
    lis = "\n".join(f"<li>{i}</li>" for i in itens)
    noticias = L("Notícias: ", "News sources (in Portuguese): ") + "; ".join(link(u, v) for u, v in fontes.items()) + ". " + L("Consulta em 01/01/2027.", "Accessed on 1 January 2027.")
    return f'''<section class="band" id="tresd"><div class="in"><div class="card"><h2>{titulo}</h2>
<p class="es-flag">{aviso}</p>
<p>{metodo}</p>
<div id="q3d"><img src="{BASE}/3d/capa.jpg" width="2362" height="1886" loading="lazy" alt="{alt}"><button type="button" class="btn">{L("Abrir o modelo 3D", "Open the 3D model")}</button></div>
<p class="mut sm">{legenda} {abrir_pdf}</p>
{alturas}
<h3>{L("O que o teste mostrou", "What the test showed")}</h3>
<p>{p_teste}</p>
{teste}
<p>{p_acaso}</p>
<p>{p_ponto}</p>
<ul>
{lis}
</ul>
<h3>{L("Quanto depende da escolha do leito", "How much depends on where the channel starts")}</h3>
<p>{p_leito}</p>
<p class="mut sm">{noticias}</p>
</div></div></section>

'''


sec_pt, sec_en = secao(False), secao(True)

FONTES = [
    ("Modelo digital de terreno, 2019", "Prefeitura de Niterói", "https://zenodo.org/records/15608807", "CC BY 4.0"),
    ("Sub-bacias, hidrografia, corpos d’água e uso do solo (camadas 5, 25 e 175)", "SIGeo Niterói",
     "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer", "dado aberto municipal"),
    ("Mapa de solos do RJ, 1:250.000", "Embrapa Solos", "https://geoinfo.dados.embrapa.br/catalogue/#/dataset/1680", "CC BY-NC"),
    ("WorldCover 2021 v200, cobertura do solo a 10 m", "Agência Espacial Europeia", "https://zenodo.org/records/7254221", "CC BY 4.0"),
    ("Cobertura e uso da terra, Coleção 11, anos 1985 e 2024, a 30 m", "Projeto MapBiomas",
     "https://brasil.mapbiomas.org/en/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/", "CC BY 4.0"),
    ("Equação de chuvas intensas (IDF) de Niterói, 2013", "Serviço Geológico do Brasil",
     "https://rigeo.sgb.gov.br/bitstream/doc/23734/1/rj_niteroi_relatorio_idf_2013.pdf", "publicação oficial"),
    ("Inventário de estações: sem série de vazão no rio", "ANA", "https://telemetriaws1.ana.gov.br/ServiceANA.asmx", "dado aberto"),
    ("TR-55, tabelas de número da curva, 1986", "USDA NRCS",
     "https://directives.nrcs.usda.gov/sites/default/files2/1712930818/31754.pdf", "publicação oficial"),
    ("Grupos hidrológicos de solos, 2005", "Sartori, Lombardi Neto e Genovez (RBRH)",
     "https://doi.org/10.21168/rbrh.v10n4.p5-18", "artigo"),
    ("Desempenho das fórmulas de tempo de concentração, 2005", "Silveira (RBRH)", "https://lume.ufrgs.br/handle/10183/231244", "artigo"),
    ("Logradouros (camada 150), para localizar os endereços", "SIGeo Niterói",
     "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer/150", "dado aberto municipal"),
    ("Plano Municipal de Saneamento, diagnóstico de drenagem, 2015", "Prefeitura de Niterói", lit["pmsb_2015"]["url"], "publicação municipal"),
    ("Plano de Contingência 2025-2026", "Defesa Civil de Niterói", "https://www.defesacivildeniteroi.com.br/static/Plancon.pdf", "publicação municipal"),
    ("Estações hidrológicas (posição do sensor)", "Prefeitura de Niterói", "https://services8.arcgis.com/TpaOLI1HCh5AcRQB/arcgis/rest/services/Web_Layer_outras_bases_visualiza%C3%A7%C3%A3o/FeatureServer/0", "dado aberto municipal"),
    ("Notícia sobre as oito estações hidrometeorológicas, 2024", "Prefeitura de Niterói", "https://niteroi.rj.gov.br/rede-com-oito-estacoes-hidrometeorologicas-entra-em-operacao/", "publicação municipal"),
    ("Drenagem urbana no vale do rio João Mendes, 2010", "Galvão (UFF)", "https://app.uff.br/riuff/handle/1/17277", "trabalho acadêmico"),
    ("Suscetibilidade à inundação na bacia (usei o resumo)", "Leal, dissertação (UERJ)", "https://www.bdtd.uerj.br:8443/handle/1/13446", "dissertação"),
    ("Área da bacia em estudo anterior (14,30 km²)", "Leal e Rocha Leão, Revista Continentes, 2019",
     "https://revistacontinentes.com.br/index.php/continentes/article/view/194", "artigo"),
    ("Limite municipal (mapa de localização)", "IBGE", "https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3303302?formato=application/vnd.geo+json", "dado aberto"),
    ("Mar e municípios vizinhos (mapa de localização)", "Plano Diretor de Niterói, Mapa 6, 2019",
     "https://urbanismo.niteroi.rj.gov.br/anexos/Plano%20Diretor/10.%20Plano%20Diretor%2092/15.%20PLANO%20DIRETOR%202019/01.%20Mapas/Mapa%206%20-%20Bacias%20Hidrogr%c3%a1ficas.pdf", "publicação municipal"),
]
t_fontes = tabela(["Dado", "Órgão ou autor", "Endereço", "Licença ou tipo"], [
    [html.escape(d), html.escape(o), f'<a href="{u}" target="_blank" rel="noopener">{html.escape(u)}</a>', lic] for d, o, u, lic in FONTES])

pranchas = "".join(
    f'<a href="{BASE}/{NOME}_{arq}.pdf" target="_blank" rel="noopener"><img src="{BASE}/{NOME}_{arq}.jpg" width="2480" height="1754" '
    f'loading="lazy" alt="{alt}"><span>{leg}</span></a>' for arq, leg, alt in (
        ("Prancha01_BaciaRelevo", "Prancha 01 · Delimitação, relevo e drenagem",
         "Prancha A3 com o relevo da bacia do rio João Mendes, o limite oficial e a tabela de morfometria"),
        ("Prancha02_CoberturaSolos", "Prancha 02 · Uso, cobertura e solos",
         "Prancha A3 com o uso do solo, os solos da bacia e a área de cada classe hoje e com adensamento"),
        ("Prancha03_CNEscoamento", "Prancha 03 · Número da curva e escoamento",
         "Prancha A3 com os mapas de número da curva de hoje e do adensamento, o hidrograma de 25 anos e o escoamento"),
        ("Prancha04_1985_2024", "Prancha 04 · Cobertura e escoamento em 1985 e 2024",
         "Prancha A3 com a cobertura do solo de 1985 e de 2024 pelo MapBiomas e o escoamento calculado para os dois anos")))

CSS = """
:root{color-scheme:light;--ink:#15202b;--mut:#4a5868;--blue:#0a84ff;--deep:#0060c7}
*{box-sizing:border-box;min-width:0}img{max-width:100%}
body{margin:0;color:var(--ink);font:16px/1.6 "Plus Jakarta Sans",-apple-system,system-ui,sans-serif;overflow-x:clip;background:#eceff4 radial-gradient(60vw 620px at 100% 0,#bdeed6,transparent 75%) no-repeat}
body::before{content:"";position:absolute;inset:0 auto auto 0;width:55vw;height:1200px;background:radial-gradient(closest-side at 0 50%,#b7d6fb,transparent);z-index:-1;pointer-events:none}
.band{padding-block:clamp(12px,2vw,22px);padding-inline:max(5vw,16px)}.in{max-width:1120px;margin:auto}
.nav,.card{background:rgba(255,255,255,.74);border:1px solid #fff;box-shadow:0 14px 34px -18px rgba(20,50,90,.32)}
.nav{display:flex;justify-content:space-between;align-items:center;gap:12px;border-radius:24px;padding:10px 12px 10px 20px;font-weight:700;margin-bottom:clamp(24px,4vw,44px)}
.nav a.logo{color:inherit;text-decoration:none}
.dot{display:inline-block;width:22px;height:22px;border-radius:50%;background:linear-gradient(135deg,#12a37a,#3b82f6);vertical-align:-5px;margin-right:10px}
.card{border-radius:26px;padding:clamp(16px,2.4vw,28px)}
.chip{display:inline-block;background:rgba(255,255,255,.85);border-radius:999px;padding:6px 16px;font-size:13.5px;font-weight:600}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.tags span{background:rgba(255,255,255,.85);border:1px solid rgba(60,60,67,.12);border-radius:12px;padding:6px 14px;font-size:14px;font-weight:600;color:var(--mut)}
h1{font-size:clamp(32px,5.4vw,54px);font-weight:800;line-height:1.08;letter-spacing:-.035em;margin:16px 0 14px;max-width:19ch}
h2{font-size:clamp(23px,3.2vw,34px);font-weight:800;line-height:1.14;letter-spacing:-.03em;margin:0 0 8px}
em{font:italic 400 1.12em/1 "Instrument Serif",Georgia,serif;letter-spacing:-.02em;background:linear-gradient(90deg,#0a84ff,#12a37a);-webkit-background-clip:text;background-clip:text;color:transparent;padding-right:.08em}
p{margin:8px 0;max-width:70ch}.mut{color:var(--mut)}.sm{font-size:14px}
a{color:var(--deep)}ul,ol{padding-left:20px;margin:10px 0}li{margin:9px 0;max-width:76ch}
.btn{background:#0071e3;color:#fff;text-decoration:none;border-radius:999px;padding:11px 20px;font-size:14px;white-space:nowrap}
.ks{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr));gap:16px}.k b{display:block;font-size:clamp(32px,4.2vw,42px);font-weight:800;letter-spacing:-.04em;line-height:1.15;color:var(--deep)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:18px}.two img{display:block;width:100%;height:auto;background:#fff;border-radius:16px;padding:8px}
.prs{display:grid;gap:18px;margin:16px 0}.prs img{display:block;width:100%;height:auto;border-radius:14px;border:1px solid #d9e1ea;background:#fff}.prs a{text-decoration:none;font-weight:600;font-size:15px}.prs span{display:block;margin-top:8px}
.rol{overflow-x:auto;margin:14px 0}table{border-collapse:collapse;width:100%;background:#fff;border-radius:16px;overflow:hidden;font-size:14.5px}
th,td{text-align:left;padding:10px 14px;border-top:1px solid #e3e9f0;white-space:nowrap}th{background:#eaf1fc;border-top:0;font-size:13.5px}td small{color:var(--mut)}
.dl{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}.dl a{background:#fff;border:1px solid #d5e0ec;border-radius:16px;padding:10px 16px;text-decoration:none;font-weight:700;font-size:15px}.dl small{display:block;color:var(--mut);font-weight:500;font-size:13.5px}
.fig{max-width:760px;margin:12px 0}.fig img{display:block;width:100%;height:auto;background:#fff;border-radius:16px;padding:8px}
.l-en{display:none}html[lang="en"] .l-en{display:block}html[lang="en"] .l-pt{display:none}
.es-flag{font-size:14px;color:var(--mut);border-left:3px solid var(--blue);padding-left:12px}
.mapa{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:22px;align-items:start}.mapa img{display:block;width:100%;height:auto;border-radius:16px;border:1px solid #d9e1ea}
h3{font-size:19px;font-weight:800;letter-spacing:-.02em;margin:26px 0 4px}
#fontes td:first-child{white-space:normal;min-width:240px}#fontes td:nth-child(2){white-space:normal;min-width:180px}#fontes td:nth-child(3){white-space:normal;word-break:break-all;min-width:260px;font-size:13px}
td{white-space:normal}td:first-child{white-space:nowrap}#sens td:first-child,#prem td:first-child,#conf td:first-child{white-space:normal}
@media (max-width:600px){
.band{padding-inline:12px}.card{padding:16px}
.rol{overflow:visible}.rol table,.rol tbody,.rol tr{display:block;width:100%}.rol thead{position:absolute;left:-9999px}
.rol table{background:transparent;border-radius:0;overflow:visible}
.rol tr{background:#fff;border:1px solid #dfe7f0;border-radius:14px;padding:10px 12px;margin-bottom:10px}
.rol td{display:flex;justify-content:space-between;gap:14px;border:0;padding:3px 0;text-align:right;white-space:normal}
.rol td::before{content:attr(data-l);color:var(--mut);font-weight:600;text-align:left}
.rol td:first-child{display:block;text-align:left;font-weight:800;white-space:normal}.rol td:first-child::before{content:none}
#conf td,#fontes td{display:block;text-align:left;min-width:0!important}#conf td::before,#fontes td::before{display:block}
html[lang="en"] .rol td:not(:first-child)::before{content:attr(data-l-en)}
}
#q3d{position:relative;margin:16px 0 4px;border-radius:18px;overflow:hidden;background:#fff;border:1px solid #d9e1ea}
#q3d img{display:block;width:100%;height:auto;max-height:640px;object-fit:contain}
#q3d button{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);border:0;font:inherit;font-size:14px;font-weight:700;cursor:pointer}
#q3d iframe{display:block;width:100%;height:760px;border:0}
@media (max-width:600px){#q3d iframe{height:640px}#q3d button{position:static;transform:none;display:block;margin:0 auto 12px}}
"""

def figura(arq, alt, alt_en):
    def um(classe, sufixo, texto):
        return (f'<picture class="{classe}"><source media="(max-width:600px)" srcset="{BASE}/qgis/graficos/{arq}_cel{sufixo}.svg">'
                f'<img src="{BASE}/qgis/graficos/{arq}{sufixo}.svg" alt="{texto}" loading="lazy"></picture>')

    return f'<div class="fig">{um("l-pt", "", alt)}{um("l-en", "_en", alt_en)}</div>'


fig_hoje = figura("hidrograma_tr25", f"Chuva de 24 horas e vazão calculada para 25 anos, hoje e com adensamento. Picos de {v(hoje['Qp_m3s'])} e {v(tab[25, 'provavel', 'adensamento']['Qp_m3s'])} metros cúbicos por segundo",
                  f"24-hour rain and computed 25-year flow, today and with infill. Peaks of {hoje['Qp_m3s']:.0f} and {tab[25, 'provavel', 'adensamento']['Qp_m3s']:.0f} cubic metres per second")
fig_1985 = figura("hidrograma_mapbiomas", f"Chuva de 24 horas e vazão calculada para 25 anos com a cobertura de 1985 e de 2024. Picos de {v(tab[25, 'provavel', 'mb1985']['Qp_m3s'])} e {v(tab[25, 'provavel', 'mb2024']['Qp_m3s'])} metros cúbicos por segundo",
                  f"24-hour rain and computed 25-year flow with the 1985 and 2024 land cover. Peaks of {tab[25, 'provavel', 'mb1985']['Qp_m3s']:.0f} and {tab[25, 'provavel', 'mb2024']['Qp_m3s']:.0f} cubic metres per second")

pagina = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' https://gc.zgo.at; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https://amandaportfolio.goatcounter.com; connect-src 'self' https://amandaportfolio.goatcounter.com; object-src 'none'; base-uri 'self';">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quanto de uma chuva forte vira escoamento no rio João Mendes? · Amanda M. P. Rodrigues</title>
<meta name="description" content="Bacia do rio João Mendes, em Niterói: delimitação, solos, número da curva (SCS-CN), escoamento para chuvas de projeto e o que as fontes registram sobre alagamento, com pranchas A3 feitas no QGIS.">
<meta property="og:title" content="Quanto de uma chuva forte vira escoamento no rio João Mendes?">
<meta property="og:type" content="website">
<meta property="og:url" content="https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-bacia-joao-mendes.html">
<meta property="og:image" content="https://amandamarcelieng-lang.github.io/portfolio-geo/{BASE}/{NOME}_Prancha01_BaciaRelevo.jpg">
<meta property="og:locale" content="pt_BR">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='15' fill='%231f9be0'/%3E%3Cpath d='M32 11c-8 10-13 16-13 23a13 13 0 0 0 26 0c0-7-5-13-13-23z' fill='%23fff'/%3E%3C/svg%3E">
<style>{CSS}</style>
</head>
<body>
<header class="band"><div class="in">
<div class="nav"><a class="logo" href="index.html"><span class="dot"></span>Amanda M. P. Rodrigues</a><a class="btn" href="index.html#destaques">← Início</a></div>
<span class="chip">Estudo de caso · Recursos hídricos · Geoprocessamento</span>
<h1>Quanto de uma chuva forte vira escoamento no <em>rio João Mendes?</em></h1>
<p class="mut">O João Mendes corta a Região Oceânica de Niterói e deságua na Lagoa de Itaipu. A Prefeitura registra pontos de enchente na área dele. Delimitei a bacia no modelo de terreno de 2019, cruzei o uso do solo com o mapa de solos e calculei o escoamento para chuvas de projeto. O modelo não é calibrado: não usei medição do rio.</p>
<div class="tags" role="list" aria-label="Ferramentas e métodos"><span role="listitem">QGIS 3.44</span><span role="listitem">GRASS 8.5</span><span role="listitem">Python</span><span role="listitem">SCS-CN</span><span role="listitem">Hidrograma unitário</span><span role="listitem">SIGeo Niterói</span><span role="listitem">Embrapa Solos</span><span role="listitem">ESA WorldCover</span><span role="listitem">MapBiomas</span></div>
</div></header>

<section class="band"><div class="in ks">
<div class="card k"><b>{v(hoje['Pe_mm'])} mm</b>escoam hoje numa chuva de 25 anos, de {v(hoje['P_mm'])} mm em 24 horas.</div>
<div class="card k"><b>{v(hoje['Qp_m3s'])} m³/s</b>de pico nessa chuva. Vai de {v(fx[0])} a {v(fx[1])} mudando uma premissa de cada vez.</div>
<div class="card k"><b>{v(m['area_km2'], 2)} km²</b>de bacia delimitada no terreno. O limite oficial mede {v(res['oficial']['area_geometria_km2'], 2)} km².</div>
<div class="card k"><b>{v(imp_pct)}%</b>da bacia impermeável hoje, pelas minhas premissas.</div>
</div></section>

<section class="band"><div class="in"><div class="card"><h2>O que dá para <em>afirmar</em></h2>
<ul>
<li>Pelo modelo, cerca de {v(100 * hoje['C'])}% de uma chuva de 25 anos vira escoamento hoje. Conforme o grupo do Argissolo, vão de {v(mais['Pe_mm'])} a {v(menos['Pe_mm'])} mm.</li>
<li>A vazão de pico é o número mais incerto. O que mais pesa nela é o tempo de concentração.</li>
<li>Com o solo já encharcado, a mesma chuva escoa {v(enchar['Pe_mm'])} mm em vez de {v(base['Pe_mm'])} mm.</li>
<li>Ocupar os lotes vagos muda pouco: {v(ef['25']['provavel']['adensamento_pct'], 1)}% a mais de volume. Restam {v(vazios, 2)} km² de lotes não edificados ou subutilizados.</li>
<li>Desde 1985 o modelo calcula mais {v(ef['25']['provavel']['historico_pct'])}% de volume, mas esse número é frágil: fica entre {v(fh[0])}% e {v(fh[1])}%.</li>
<li>Não comparei o cálculo de escoamento com nenhuma medição. O relevo em 3D foi comparado só com os poucos registros de alagamento que achei. Não encontrei publicada a série do sensor de nível do rio.</li>
</ul></div></div></section>

<section class="band" id="rio"><div class="in"><div class="card"><h2>O que já se sabe sobre o <em>rio</em></h2>
<div class="mapa"><img src="{BASE}/{NOME}_Mapa_Ocorrencias.jpg" width="1299" height="1299" loading="lazy" alt="Mapa da bacia do rio João Mendes com o ponto de alagamento, o sensor de nível e a galeria trocada em 2005">
<ul>
<li>O <a href="{lit['pmsb_2015']['url']}" target="_blank" rel="noopener">plano de saneamento de Niterói</a> (2015) registra dois pontos de enchente na área de inundação do João Mendes: a Estrada Francisco da Cruz Nunes em frente ao Restaurante Rincão e o entorno das ruas Dr. Mario Picanço e Ezequio Araujo, no Maravista. Só o segundo está no mapa, porque não achei o endereço do primeiro com segurança.</li>
<li>A <a href="https://www.defesacivildeniteroi.com.br/static/Plancon.pdf" target="_blank" rel="noopener">Defesa Civil</a> tem um sensor de nível no rio, na Avenida Irene Lopes Sodré. As cotas são {v(cotas['atencao'], 2)} m para atenção, {v(cotas['alerta'], 2)} m para alerta e {v(cotas['transbordo'], 2)} m para transbordo. A estação <a href="https://niteroi.rj.gov.br/rede-com-oito-estacoes-hidrometeorologicas-entra-em-operacao/" target="_blank" rel="noopener">entrou em operação em novembro de 2024</a>.</li>
<li>Um <a href="https://app.uff.br/riuff/handle/1/17277" target="_blank" rel="noopener">trabalho da UFF</a> (2010) conta que o canal principal foi desviado no início dos anos 1980 e que a galeria da Estrada Francisco da Cruz Nunes foi trocada em 2005 para passar mais água. Os alagamentos continuavam.</li>
<li><b>A série de medições desse sensor não está publicada.</b> Procurei em 01/01/2027 no site da Defesa Civil, no Plano de Contingência e no mapa público da Prefeitura: há o local da estação e as cotas, mas não o histórico do nível. Sem ele não dá para testar o modelo contra o rio.</li>
</ul></div></div></div></section>

{sec_pt}<section class="band"><div class="in"><div class="card"><h2>O estudo <em>em prancha</em></h2><p class="mut">Quatro pranchas em A3, feitas no QGIS. Toque para abrir o PDF.</p>
<div class="prs">{pranchas}</div></div></div></section>

<section class="band"><div class="in"><div class="card"><h2>Chuva e <em>escoamento</em> hoje</h2>
<p class="mut">Uso do solo do SIGeo, solo na hipótese provável, chuva de 24 horas.</p>
{fig_hoje}
{t_res}
<h3>Quanto o número muda</h3>
<p class="mut sm">Uma premissa de cada vez, na chuva de 25 anos.</p>
<div id="sens">{t_sens}</div>
<h3>Adensamento</h3>
<p class="mut sm">Lotes vagos virando residência. Entre parênteses, a faixa das três hipóteses de solo.</p>
{t_ef}</div></div></section>

<section class="band"><div class="in"><div class="card"><h2>Comparação com <em>1985</em></h2>
<p>A área urbanizada no MapBiomas passou de {v(u85, 2)} para {v(u24, 2)} km². Na chuva de 25 anos o modelo calcula {v(ef['25']['provavel']['historico_pct'])}% a mais de volume.</p>
<p>Leia com reserva. Uma dissertação da UERJ fala em 14% da bacia urbanizada já em 1976, bem acima dos {v(100 * u85 / m['area_km2'])}% que o MapBiomas mostra para 1985. O canal também foi desviado nos anos 1980, e o modelo usa o mesmo traçado nos dois anos.</p>
<p>O aumento é bem menor que o da área urbana porque o mosaico de usos de 1985 já escoava mais que mata, e porque {v(co['construido_no_gleissolo_km2'], 1)} dos {v(co['construido_sigeo_km2'], 1)} km² construídos hoje estão em Gleissolo, onde o número da curva já era alto.</p>
{fig_1985}
{t_hist}
<h3>O mesmo cálculo com outras premissas</h3>
<div id="prem">{t_prem}</div>
<p class="mut sm">Com chuva de 3, 6 e 12 horas o aumento é de {v(dur['3'])}%, {v(dur['6'])}% e {v(dur['12'])}%. Se a cidade também acelerou a água, usando o método do retardo do SCS em cada ano, o pico sobe {v(100 * (tcc['mb2024']['Qp_m3s'] / tcc['mb1985']['Qp_m3s'] - 1))}% em vez de {v(100 * (tab[25, 'provavel', 'mb2024']['Qp_m3s'] / tab[25, 'provavel', 'mb1985']['Qp_m3s'] - 1))}%.</p></div></div></section>

<section class="band"><div class="in"><div class="card"><h2>Como <em>conferi</em></h2>
<div id="conf">{t_conf}</div>
<p class="mut sm">Isso confere o terreno e a cobertura. Não confere a vazão: para isso falta medição.</p></div></div></section>

<section class="band"><div class="in"><div class="card"><h2>Como foi <em>feito</em></h2>
<ol>
<li><b>Terreno.</b> Modelo de terreno reamostrado a 5 m, com a hidrografia oficial rebaixada 5 m para a água seguir os canais. Fluxo D8 no GRASS. O resultado coincide {v(100 * d_['com_hidrografia']['sobreposicao_iou'])}% com o limite oficial.</li>
<li><b>Cobertura de hoje.</b> Uso do solo do SIGeo. Ruas e vazios sem polígono foram classificados com o WorldCover 2021.</li>
<li><b>Cobertura de 1985.</b> MapBiomas, Coleção 11, para 1985 e 2024. Comparo os dois anos pela mesma fonte para a diferença não misturar mapeamentos.</li>
<li><b>Solos.</b> Argissolo e Gleissolo no mapa da Embrapa. O Gleissolo entra no grupo D, e testei C e B. O Argissolo pode ser B, C ou D, e a escala 1:250.000 não resolve. Por isso calculei os três.</li>
<li><b>Número da curva.</b> Tabelas do TR-55, umidade antecedente II. A fração impermeável de cada classe é premissa minha (residencial 60%, comércio 85%, área urbanizada do MapBiomas 65%), testada com 15 pontos para cima e para baixo.</li>
<li><b>Chuva.</b> Equação IDF de Niterói para 2, 10, 25, 50 e 100 anos, por blocos alternados, em 24 horas. É a duração usual do método do SCS e, entre 3 e 24 horas, a que dá o maior pico.</li>
<li><b>Vazão.</b> Hidrograma unitário do SCS, com tempo de concentração de {v(TC, 1)} h pela fórmula de Kirpich. No teste de <a href="https://lume.ufrgs.br/handle/10183/231244" target="_blank" rel="noopener">Silveira (2005)</a> ela foi bem em bacias urbanas de até 26 km², com erro padrão de 39%. Esta bacia é quase metade mata, então a referência vale com reserva.</li>
</ol></div></div></section>

<section class="band"><div class="in"><div class="card"><h2>Até onde <em>vale</em></h2>
<ul>
<li>Nada foi calibrado. Não há série de vazão no rio, e a do sensor de nível não está publicada. Pelo mesmo motivo não usei o SWAT.</li>
<li>A fração impermeável e o tempo de concentração são escolhas minhas, e mudam o resultado.</li>
<li>O MapBiomas tem pixels de 30 m. A classe mosaico de usos não diz o que havia no chão em 1985.</li>
<li>A chuva vem de uma estação em outra parte da cidade (Horto Florestal, série de 1976 a 1994) e cai por igual em toda a bacia. Os tempos de retorno altos são extrapolação dessa série curta.</li>
<li>Maré, nível da lagoa, canais, pontes e o armazenamento na várzea não entram. O estudo não é um mapa de inundação.</li>
<li>O adensamento é um teto: todos os lotes vagos ocupados de uma vez.</li>
</ul></div></div></section>

<section class="band" id="arquivos"><div class="in"><div class="card"><h2>Arquivos</h2><div class="dl">
<a href="{BASE}/{NOME}_Prancha01_BaciaRelevo.pdf" target="_blank" rel="noopener">Prancha 01<small>Relevo, PDF A3</small></a>
<a href="{BASE}/{NOME}_Prancha02_CoberturaSolos.pdf" target="_blank" rel="noopener">Prancha 02<small>Cobertura e solos, PDF A3</small></a>
<a href="{BASE}/{NOME}_Prancha03_CNEscoamento.pdf" target="_blank" rel="noopener">Prancha 03<small>Escoamento, PDF A3</small></a>
<a href="{BASE}/{NOME}_Prancha04_1985_2024.pdf" target="_blank" rel="noopener">Prancha 04<small>1985 e 2024, PDF A3</small></a>
<a href="{PRANCHA}" target="_blank" rel="noopener">Prancha 05<small>Altura acima do leito, PDF A3</small></a>
<a href="{BASE}/{NOME}_Resultados.xlsx" download>Planilha<small>Contas e hidrogramas (.xlsx)</small></a>
<a href="{BASE}/{NOME}_Resultados.csv" download>Tabela<small>Resultados (.csv)</small></a>
<a href="{BASE}/AmandaRodrigues_BaciaJoaoMendes_ProjetoQGIS.zip" download>Projeto QGIS<small>Camadas e pranchas (.zip)</small></a>
</div></div></div></section>

<section class="band" id="fontes"><div class="in"><div class="card"><h2>Fontes</h2><p class="mut sm">Dados consultados em 01/01/2027.</p>
{t_fontes}
<p class="mut sm"><b>Ferramentas.</b> QGIS 3.44 (projeto e pranchas), GRASS 8.5 (delimitação), Python com NumPy e GDAL (chuva e escoamento), Matplotlib (gráficos), openpyxl e Excel (planilha), three.js (vista 3D). Scripts escritos com apoio do Claude Code.</p>
<p class="mut sm">Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia. Exercício acadêmico, sem responsabilidade técnica. Não usar para projeto, obra ou alerta de inundação.</p>
</div></div></section>
<script src="{BASE}/3d/abrir.js"></script>
<script src="idioma/estudo-bacia-joao-mendes.js?v=1"></script>
<script src="idioma.js?v=6"></script>
<script data-goatcounter="https://amandaportfolio.goatcounter.com/count" async src="https://gc.zgo.at/count.v5.js" crossorigin="anonymous" integrity="sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ"></script>
</body>
</html>
"""
(RAIZ / "estudo-bacia-joao-mendes.html").write_text(pagina, encoding="utf-8", newline="\n")

faltam = [x for x in __import__("re").findall(r'(?:href|src|srcset)="(estudos/[^"]+)"', pagina) if not (RAIZ / x).exists()]
print("página gravada; arquivos citados que não existem:", faltam)
exec((RAIZ / "geoprocessamento/hidro_jm_8_traducao.py").read_text(encoding="utf-8"))
