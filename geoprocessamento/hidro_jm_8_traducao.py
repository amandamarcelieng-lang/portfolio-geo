# -*- coding: utf-8 -*-
# Tradução para o inglês, no formato do idioma.js. É executado pelo hidro_jm_7_pagina.py
# (usa as variáveis do passo 7). "blocos" troca o HTML de um elemento inteiro; "textos", um texto solto.
import re as _re


def _normal(t):
    return _re.sub(r"\s+", " ", t).strip()


def _resumo(t):
    h = 5381
    for c in _normal(t):
        h = ((h * 33) ^ ord(c)) & 0xFFFFFFFF
    d, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while h:
        h, r = divmod(h, 36)
        out = d[r] + out
    return out or "0"


def e(x, casas=0):
    return f"{x:,.{casas}f}"


blocos, textos = {}, {}
_pagina_dom = pagina.replace("&#x27;", "'")   # é assim que o navegador devolve o innerHTML


def bloco(pt, en):
    pt = pt.replace("&#x27;", "'")
    assert pt in _pagina_dom, "trecho sumiu da pagina: " + pt[:90]
    blocos[_resumo(pt)] = en


def texto(pt, en):
    assert pt in html.unescape(pagina), "texto sumiu da pagina: " + pt[:90]
    textos[_normal(pt)] = en


def link(url, rotulo):
    return f'<a href="{url}" target="_blank" rel="noopener">{rotulo}</a>'


# abertura
texto("Estudo de caso · Recursos hídricos · Geoprocessamento", "Case study · Water resources · GIS")
bloco("Quanto de uma chuva forte vira escoamento no <em>rio João Mendes?</em>",
      "How much of a heavy rain becomes runoff in the <em>João Mendes river?</em>")
texto("O João Mendes corta a Região Oceânica de Niterói e deságua na Lagoa de Itaipu. A Prefeitura registra pontos de enchente na área dele. Delimitei a bacia no modelo de terreno de 2019, cruzei o uso do solo com o mapa de solos e calculei o escoamento para chuvas de projeto. O modelo não é calibrado: não usei medição do rio.",
      "The João Mendes river crosses the Região Oceânica district of Niterói and flows into Itaipu Lagoon. The City Hall records flooding spots along it. I delineated the basin on the 2019 terrain model, combined land use with the soil map and estimated runoff for design storms. The model is not calibrated: I did not use any river measurement.")
texto("Ferramentas e métodos", "Tools and methods")
texto("Hidrograma unitário", "Unit hydrograph")

# números em destaque
bloco(f"<b>{v(hoje['Pe_mm'])} mm</b>escoam hoje numa chuva de 25 anos, de {v(hoje['P_mm'])} mm em 24 horas.",
      f"<b>{e(hoje['Pe_mm'])} mm</b>run off today in a 25-year storm of {e(hoje['P_mm'])} mm in 24 hours.")
bloco(f"<b>{v(hoje['Qp_m3s'])} m³/s</b>de pico nessa chuva. Vai de {v(fx[0])} a {v(fx[1])} mudando uma premissa de cada vez.",
      f"<b>{e(hoje['Qp_m3s'])} m³/s</b>of peak flow in that storm. It ranges from {e(fx[0])} to {e(fx[1])} when one assumption changes at a time.")
bloco(f"<b>{v(m['area_km2'], 2)} km²</b>de bacia delimitada no terreno. O limite oficial mede {v(res['oficial']['area_geometria_km2'], 2)} km².",
      f"<b>{e(m['area_km2'], 2)} km²</b>of basin delineated on the terrain model. The official boundary measures {e(res['oficial']['area_geometria_km2'], 2)} km².")
bloco(f"<b>{v(imp_pct)}%</b>da bacia impermeável hoje, pelas minhas premissas.",
      f"<b>{e(imp_pct)}%</b>of the basin is impervious today, under my assumptions.")

# o que dá para afirmar
bloco("O que dá para <em>afirmar</em>", "What can be <em>said</em>")
bloco(f"Pelo modelo, cerca de {v(100 * hoje['C'])}% de uma chuva de 25 anos vira escoamento hoje. Conforme o grupo do Argissolo, vão de {v(mais['Pe_mm'])} a {v(menos['Pe_mm'])} mm.",
      f"In the model, about {e(100 * hoje['C'])}% of a 25-year storm becomes runoff today. Depending on the soil group of the Argissolo (a clay-rich soil), it ranges from {e(mais['Pe_mm'])} to {e(menos['Pe_mm'])} mm.")
texto("A vazão de pico é o número mais incerto. O que mais pesa nela é o tempo de concentração.",
      "Peak flow is the most uncertain number. What weighs most on it is the time of concentration.")
bloco(f"Com o solo já encharcado, a mesma chuva escoa {v(enchar['Pe_mm'])} mm em vez de {v(base['Pe_mm'])} mm.",
      f"With the soil already saturated, the same storm produces {e(enchar['Pe_mm'])} mm of runoff instead of {e(base['Pe_mm'])} mm.")
bloco(f"Ocupar os lotes vagos muda pouco: {v(ef['25']['provavel']['adensamento_pct'], 1)}% a mais de volume. Restam {v(vazios, 2)} km² de lotes não edificados ou subutilizados.",
      f"Building on the vacant lots changes little: {e(ef['25']['provavel']['adensamento_pct'], 1)}% more volume. There are {e(vazios, 2)} km² of unbuilt or underused lots left.")
bloco(f"Desde 1985 o modelo calcula mais {v(ef['25']['provavel']['historico_pct'])}% de volume, mas esse número é frágil: fica entre {v(fh[0])}% e {v(fh[1])}%.",
      f"Since 1985 the model estimates {e(ef['25']['provavel']['historico_pct'])}% more volume, but this number is weak: it falls between {e(fh[0])}% and {e(fh[1])}%.")
texto("Não comparei o cálculo de escoamento com nenhuma medição. O relevo em 3D foi comparado só com os poucos registros de alagamento que achei. Não encontrei publicada a série do sensor de nível do rio.",
      "I did not compare the runoff calculation with any measurement. The 3D terrain was compared only with the few flood records I found. I did not find the river level sensor series published.")

# o rio
bloco("O que já se sabe sobre o <em>rio</em>", "What is already known about the <em>river</em>")
texto("Mapa da bacia do rio João Mendes com o ponto de alagamento, o sensor de nível e a galeria trocada em 2005",
      "Map of the João Mendes river basin with the flooding spot, the level sensor and the culvert replaced in 2005")
bloco(f"O {link(lit['pmsb_2015']['url'], 'plano de saneamento de Niterói')} (2015) registra dois pontos de enchente na área de inundação do João Mendes: a Estrada Francisco da Cruz Nunes em frente ao Restaurante Rincão e o entorno das ruas Dr. Mario Picanço e Ezequio Araujo, no Maravista. Só o segundo está no mapa, porque não achei o endereço do primeiro com segurança.",
      f"The {link(lit['pmsb_2015']['url'], 'Niterói sanitation plan')} (2015) records two flooding spots in the João Mendes floodplain: Estrada Francisco da Cruz Nunes in front of the Rincão restaurant, and the surroundings of Dr. Mario Picanço and Ezequio Araujo streets, in Maravista. Only the second one is on the map, because I could not locate the address of the first with confidence.")
bloco(f"A {link('https://www.defesacivildeniteroi.com.br/static/Plancon.pdf', 'Defesa Civil')} tem um sensor de nível no rio, na Avenida Irene Lopes Sodré. As cotas são {v(cotas['atencao'], 2)} m para atenção, {v(cotas['alerta'], 2)} m para alerta e {v(cotas['transbordo'], 2)} m para transbordo. A estação {link('https://niteroi.rj.gov.br/rede-com-oito-estacoes-hidrometeorologicas-entra-em-operacao/', 'entrou em operação em novembro de 2024')}.",
      f"The {link('https://www.defesacivildeniteroi.com.br/static/Plancon.pdf', 'Civil Defence')} has a level sensor on the river, at Avenida Irene Lopes Sodré. The thresholds are {e(cotas['atencao'], 2)} m for attention, {e(cotas['alerta'], 2)} m for alert and {e(cotas['transbordo'], 2)} m for overflow. The station {link('https://niteroi.rj.gov.br/rede-com-oito-estacoes-hidrometeorologicas-entra-em-operacao/', 'started operating in November 2024')}.")
bloco(f"Um {link('https://app.uff.br/riuff/handle/1/17277', 'trabalho da UFF')} (2010) conta que o canal principal foi desviado no início dos anos 1980 e que a galeria da Estrada Francisco da Cruz Nunes foi trocada em 2005 para passar mais água. Os alagamentos continuavam.",
      f"A {link('https://app.uff.br/riuff/handle/1/17277', 'study from UFF')} (2010) reports that the main channel was diverted in the early 1980s and that the culvert under Estrada Francisco da Cruz Nunes was replaced in 2005 to let more water through. The flooding continued.")
bloco("<b>A série de medições desse sensor não está publicada.</b> Procurei em 01/01/2027 no site da Defesa Civil, no Plano de Contingência e no mapa público da Prefeitura: há o local da estação e as cotas, mas não o histórico do nível. Sem ele não dá para testar o modelo contra o rio.",
      "<b>The measurement series from this sensor is not published.</b> On 1 January 2027 I looked on the Civil Defence website, in the Contingency Plan and on the City Hall's public map: they give the station location and the thresholds, but not the level history. Without it the model cannot be tested against the river.")

# pranchas
bloco("O estudo <em>em prancha</em>", "The study <em>as map sheets</em>")
texto("Quatro pranchas em A3, feitas no QGIS. Toque para abrir o PDF.", "Four A3 sheets made in QGIS. Tap to open the PDF.")
for _pt, _en in (
        ("Prancha 01 · Delimitação, relevo e drenagem", "Sheet 01 · Delineation, relief and drainage"),
        ("Prancha 02 · Uso, cobertura e solos", "Sheet 02 · Land use, land cover and soils"),
        ("Prancha 03 · Número da curva e escoamento", "Sheet 03 · Curve number and runoff"),
        ("Prancha 04 · Cobertura e escoamento em 1985 e 2024", "Sheet 04 · Land cover and runoff in 1985 and 2024"),
        ("Prancha A3 com o relevo da bacia do rio João Mendes, o limite oficial e a tabela de morfometria",
         "A3 sheet with the relief of the João Mendes river basin, the official boundary and the morphometry table"),
        ("Prancha A3 com o uso do solo, os solos da bacia e a área de cada classe hoje e com adensamento",
         "A3 sheet with land use, soils of the basin and the area of each class today and with infill"),
        ("Prancha A3 com os mapas de número da curva de hoje e do adensamento, o hidrograma de 25 anos e o escoamento",
         "A3 sheet with curve number maps for today and for infill, the 25-year hydrograph and runoff"),
        ("Prancha A3 com a cobertura do solo de 1985 e de 2024 pelo MapBiomas e o escoamento calculado para os dois anos",
         "A3 sheet with MapBiomas land cover for 1985 and 2024 and the runoff computed for both years")):
    texto(_pt, _en)

# hoje
bloco("Chuva e <em>escoamento</em> hoje", "Rainfall and <em>runoff</em> today")
texto("Uso do solo do SIGeo, solo na hipótese provável, chuva de 24 horas.", "SIGeo land use, most likely soil hypothesis, 24-hour storm.")
texto("Quanto o número muda", "How much the number changes")
texto("Uma premissa de cada vez, na chuva de 25 anos.", "One assumption at a time, for the 25-year storm.")
texto("Adensamento", "Infill development")
texto("Lotes vagos virando residência. Entre parênteses, a faixa das três hipóteses de solo.",
      "Vacant lots turned into houses. In brackets, the range across the three soil hypotheses.")
for _pt, _en in CAB_EN.items():
    if f">{_pt}</th>" in pagina:
        textos[_pt] = _en

# casos da tabela de sensibilidade
_casos = {
    "Nada: é o caso adotado": "Nothing: this is the adopted case",
    "Solo mais permeável (Argissolo no grupo B)": "More permeable soil (Argissolo in group B)",
    "Solo menos permeável (Argissolo no grupo D)": "Less permeable soil (Argissolo in group D)",
    "Umidade antecedente III (solo encharcado)": "Antecedent moisture III (saturated soil)",
    "Impermeabilização 15 pontos menor": "Impervious fraction 15 points lower",
    "Impermeabilização 15 pontos maior": "Impervious fraction 15 points higher",
    "Cobertura pelo WorldCover 2021": "Land cover from WorldCover 2021",
    "Gleissolo no grupo C": "Gleissolo (waterlogged soil) in group C",
    "Gleissolo no grupo B": "Gleissolo (waterlogged soil) in group B",
    "Chuva de 3 h em vez de 24 h": "3 h storm instead of 24 h",
    "Chuva de 6 h em vez de 24 h": "6 h storm instead of 24 h",
    "Chuva de 12 h em vez de 24 h": "12 h storm instead of 24 h",
    "tc 39% menor, erro padrão de Kirpich (1,4 h)": "tc 39% shorter, Kirpich standard error (1.4 h)",
    "tc 39% maior, erro padrão de Kirpich (3,2 h)": "tc 39% longer, Kirpich standard error (3.2 h)",
    "Escoamento por classe, sem CN composto": "Runoff computed class by class, no composite CN",
    # premissas de 1985 x 2024
    "Base adotada": "Adopted base case",
    "Mosaico de usos como área aberta em boa condição": "Mosaic of uses as open space in good condition",
    "Mosaico de usos como lavoura": "Mosaic of uses as cropland",
    "Área urbanizada 50% impermeável": "Urban area 50% impervious",
    "Área urbanizada 80% impermeável": "Urban area 80% impervious",
    "1985 com 14% da bacia urbanizada, como em 1976": "1985 with 14% of the basin urbanised, as in 1976",
    "1985 com 14% da bacia toda impermeável": "1985 with 14% of the basin fully impervious",
}
for _pt, _en in _casos.items():
    texto(_pt, _en)
texto("Ia = 0,05 S (Woodward et al., 2003)", "Ia = 0.05 S (Woodward et al., 2003)")

# 1985
bloco("Comparação com <em>1985</em>", "Comparison with <em>1985</em>")
texto(f"A área urbanizada no MapBiomas passou de {v(u85, 2)} para {v(u24, 2)} km². Na chuva de 25 anos o modelo calcula {v(ef['25']['provavel']['historico_pct'])}% a mais de volume.",
      f"The urban area in MapBiomas went from {e(u85, 2)} to {e(u24, 2)} km². For the 25-year storm the model estimates {e(ef['25']['provavel']['historico_pct'])}% more volume.")
texto(f"Leia com reserva. Uma dissertação da UERJ fala em 14% da bacia urbanizada já em 1976, bem acima dos {v(100 * u85 / m['area_km2'])}% que o MapBiomas mostra para 1985. O canal também foi desviado nos anos 1980, e o modelo usa o mesmo traçado nos dois anos.",
      f"Read with caution. A UERJ dissertation says 14% of the basin was already urban in 1976, well above the {e(100 * u85 / m['area_km2'])}% that MapBiomas shows for 1985. The channel was also diverted in the 1980s, and the model uses the same course for both years.")
texto(f"O aumento é bem menor que o da área urbana porque o mosaico de usos de 1985 já escoava mais que mata, e porque {v(co['construido_no_gleissolo_km2'], 1)} dos {v(co['construido_sigeo_km2'], 1)} km² construídos hoje estão em Gleissolo, onde o número da curva já era alto.",
      f"The increase is much smaller than that of the urban area because the 1985 mosaic of uses already produced more runoff than forest, and because {e(co['construido_no_gleissolo_km2'], 1)} of the {e(co['construido_sigeo_km2'], 1)} km² built today are on Gleissolo, where the curve number was already high.")
texto("O mesmo cálculo com outras premissas", "The same calculation with other assumptions")
texto(f"Com chuva de 3, 6 e 12 horas o aumento é de {v(dur['3'])}%, {v(dur['6'])}% e {v(dur['12'])}%. Se a cidade também acelerou a água, usando o método do retardo do SCS em cada ano, o pico sobe {v(100 * (tcc['mb2024']['Qp_m3s'] / tcc['mb1985']['Qp_m3s'] - 1))}% em vez de {v(100 * (tab[25, 'provavel', 'mb2024']['Qp_m3s'] / tab[25, 'provavel', 'mb1985']['Qp_m3s'] - 1))}%.",
      f"With 3, 6 and 12-hour storms the increase is {e(dur['3'])}%, {e(dur['6'])}% and {e(dur['12'])}%. If the city also made water move faster, using the SCS lag method for each year, the peak rises {e(100 * (tcc['mb2024']['Qp_m3s'] / tcc['mb1985']['Qp_m3s'] - 1))}% instead of {e(100 * (tab[25, 'provavel', 'mb2024']['Qp_m3s'] / tab[25, 'provavel', 'mb1985']['Qp_m3s'] - 1))}%.")

# conferência
bloco("Como <em>conferi</em>", "How I <em>checked it</em>")
for _pt, _en in (
        ("Área da bacia", "Basin area"),
        ("Área sem rebaixar a hidrografia no relevo", "Area without burning the streams into the terrain"),
        ("Densidade de drenagem", "Drainage density"),
        ("Altitude máxima", "Highest elevation"),
        ("Área construída hoje", "Built-up area today"),
        ("Área impermeável", "Impervious area"),
        ("Galeria da Estrada Francisco da Cruz Nunes", "Culvert under Estrada Francisco da Cruz Nunes"),
        ("Posição do sensor de nível", "Position of the level sensor"),
        ("1,35 km da laguna (Galvão)", "1.35 km from the lagoon (Galvão)"),
        ("cruzamento do rio com a Avenida Irene Lopes Sodré", "where the river crosses Avenida Irene Lopes Sodré"),
        ("a 7 m da coordenada publicada pela Prefeitura", "7 m from the coordinate published by the City Hall")):
    texto(_pt, _en)
texto(f"{v(res['oficial']['area_geometria_km2'], 2)} km² (polígono do SIGeo) e {v(lit['pmsb_2015']['area_km2'], 2)} km² (plano de saneamento)",
      f"{e(res['oficial']['area_geometria_km2'], 2)} km² (SIGeo polygon) and {e(lit['pmsb_2015']['area_km2'], 2)} km² (sanitation plan)")
texto(f"{v(lit['pmsb_2015']['dd_km_km2'], 2)} km/km² (plano de saneamento)", f"{e(lit['pmsb_2015']['dd_km_km2'], 2)} km/km² (sanitation plan)")
texto(f"{v(lit['pmsb_2015']['cota_max_m'])} m (plano de saneamento)", f"{e(lit['pmsb_2015']['cota_max_m'])} m (sanitation plan)")
texto(f"{v(co['urbano_mapbiomas_km2'], 2)} km² (MapBiomas 2024), com {v(co['concordancia_pct'])}% de sobreposição",
      f"{e(co['urbano_mapbiomas_km2'], 2)} km² (MapBiomas 2024), with {e(co['concordancia_pct'])}% overlap")
texto(f"{v(co['impermeavel_hoje_km2'], 2)} km² (minhas premissas)", f"{e(co['impermeavel_hoje_km2'], 2)} km² (my assumptions)")
texto(f"{v(lit['leal_2019']['edificado_km2'], 2)} km² edificados em ortofotos de 2014 (Leal e Rocha Leão)",
      f"{e(lit['leal_2019']['edificado_km2'], 2)} km² built up on 2014 orthophotos (Leal and Rocha Leão)")
texto(f"{v(dist_g, 2)} km da foz, em linha reta", f"{e(dist_g, 2)} km from the river mouth, in a straight line")
texto("Isso confere o terreno e a cobertura. Não confere a vazão: para isso falta medição.",
      "This checks the terrain and the land cover. It does not check the flow: that needs measurements.")

# método
bloco("Como foi <em>feito</em>", "How it was <em>done</em>")
bloco(f"<b>Terreno.</b> Modelo de terreno reamostrado a 5 m, com a hidrografia oficial rebaixada 5 m para a água seguir os canais. Fluxo D8 no GRASS. O resultado coincide {v(100 * d_['com_hidrografia']['sobreposicao_iou'])}% com o limite oficial.",
      f"<b>Terrain.</b> Terrain model resampled to 5 m, with the official streams lowered by 5 m so that water follows the channels. D8 flow routing in GRASS. The result overlaps {e(100 * d_['com_hidrografia']['sobreposicao_iou'])}% with the official boundary.")
bloco("<b>Cobertura de hoje.</b> Uso do solo do SIGeo. Ruas e vazios sem polígono foram classificados com o WorldCover 2021.",
      "<b>Current land cover.</b> SIGeo land use. Streets and gaps without a polygon were classified with WorldCover 2021.")
bloco("<b>Cobertura de 1985.</b> MapBiomas, Coleção 11, para 1985 e 2024. Comparo os dois anos pela mesma fonte para a diferença não misturar mapeamentos.",
      "<b>1985 land cover.</b> MapBiomas, Collection 11, for 1985 and 2024. Both years come from the same source, so the difference does not mix mappings.")
bloco("<b>Solos.</b> Argissolo e Gleissolo no mapa da Embrapa. O Gleissolo entra no grupo D, e testei C e B. O Argissolo pode ser B, C ou D, e a escala 1:250.000 não resolve. Por isso calculei os três.",
      "<b>Soils.</b> Argissolo and Gleissolo on the Embrapa map. Gleissolo goes in group D, and I tested C and B. Argissolo can be B, C or D, and the 1:250,000 scale cannot tell which. So I computed all three.")
bloco("<b>Número da curva.</b> Tabelas do TR-55, umidade antecedente II. A fração impermeável de cada classe é premissa minha (residencial 60%, comércio 85%, área urbanizada do MapBiomas 65%), testada com 15 pontos para cima e para baixo.",
      "<b>Curve number.</b> TR-55 tables, antecedent moisture II. The impervious fraction of each class is my assumption (residential 60%, commercial 85%, MapBiomas urban area 65%), tested 15 points up and down.")
bloco("<b>Chuva.</b> Equação IDF de Niterói para 2, 10, 25, 50 e 100 anos, por blocos alternados, em 24 horas. É a duração usual do método do SCS e, entre 3 e 24 horas, a que dá o maior pico.",
      "<b>Rainfall.</b> Niterói IDF equation for 2, 10, 25, 50 and 100 years, alternating block method, over 24 hours. It is the usual duration of the SCS method and, between 3 and 24 hours, the one that gives the highest peak.")
bloco(f"<b>Vazão.</b> Hidrograma unitário do SCS, com tempo de concentração de {v(TC, 1)} h pela fórmula de Kirpich. No teste de {link('https://lume.ufrgs.br/handle/10183/231244', 'Silveira (2005)')} ela foi bem em bacias urbanas de até 26 km², com erro padrão de 39%. Esta bacia é quase metade mata, então a referência vale com reserva.",
      f"<b>Flow.</b> SCS unit hydrograph, with a time of concentration of {e(TC, 1)} h from the Kirpich formula. In the test by {link('https://lume.ufrgs.br/handle/10183/231244', 'Silveira (2005)')} it did well for urban basins up to 26 km², with a standard error of 39%. This basin is almost half forest, so the reference applies with caution.")

# limites
bloco("Até onde <em>vale</em>", "How far it <em>holds</em>")
for _pt, _en in (
        ("Nada foi calibrado. Não há série de vazão no rio, e a do sensor de nível não está publicada. Pelo mesmo motivo não usei o SWAT.",
         "Nothing was calibrated. There is no flow series for the river, and the level sensor series is not published. For the same reason I did not use SWAT."),
        ("A fração impermeável e o tempo de concentração são escolhas minhas, e mudam o resultado.",
         "The impervious fraction and the time of concentration are my choices, and they change the result."),
        ("O MapBiomas tem pixels de 30 m. A classe mosaico de usos não diz o que havia no chão em 1985.",
         "MapBiomas has 30 m pixels. The mosaic of uses class does not say what was on the ground in 1985."),
        ("A chuva vem de uma estação em outra parte da cidade (Horto Florestal, série de 1976 a 1994) e cai por igual em toda a bacia. Os tempos de retorno altos são extrapolação dessa série curta.",
         "Rainfall comes from a station in another part of the city (Horto Florestal, 1976 to 1994) and falls evenly over the whole basin. The long return periods are an extrapolation of this short series."),
        ("Maré, nível da lagoa, canais, pontes e o armazenamento na várzea não entram. O estudo não é um mapa de inundação.",
         "Tide, lagoon level, channels, bridges and floodplain storage are not included. This study is not a flood map."),
        ("O adensamento é um teto: todos os lotes vagos ocupados de uma vez.",
         "The infill scenario is an upper bound: every vacant lot built at once.")):
    texto(_pt, _en)

# arquivos
texto("Arquivos", "Files")
for _pt, _en in (("Relevo, PDF A3", "Relief, A3 PDF"), ("Cobertura e solos, PDF A3", "Land cover and soils, A3 PDF"),
                 ("Escoamento, PDF A3", "Runoff, A3 PDF"), ("1985 e 2024, PDF A3", "1985 and 2024, A3 PDF")):
    texto(_pt, _en)
texto("Planilha", "Spreadsheet")
texto("Contas e hidrogramas (.xlsx)", "Calculations and hydrographs (.xlsx)")
texto("Tabela", "Table")
texto("Resultados (.csv)", "Results (.csv)")
texto("Projeto QGIS", "QGIS project")
texto("Camadas e pranchas (.zip)", "Layers and sheets (.zip)")

# fontes
texto("Fontes", "Sources")
texto("Dados consultados em 01/01/2027.", "Data accessed on 1 January 2027.")
for _pt, _en in (
        ("Modelo digital de terreno, 2019", "Digital terrain model, 2019"),
        ("Sub-bacias, hidrografia, corpos d’água e uso do solo (camadas 5, 25 e 175)", "Sub-basins, streams, water bodies and land use (layers 5, 25 and 175)"),
        ("Mapa de solos do RJ, 1:250.000", "Soil map of Rio de Janeiro state, 1:250,000"),
        ("WorldCover 2021 v200, cobertura do solo a 10 m", "WorldCover 2021 v200, 10 m land cover"),
        ("Cobertura e uso da terra, Coleção 11, anos 1985 e 2024, a 30 m", "Land cover and use, Collection 11, 1985 and 2024, 30 m"),
        ("Equação de chuvas intensas (IDF) de Niterói, 2013", "Intense rainfall (IDF) equation for Niterói, 2013"),
        ("Inventário de estações: sem série de vazão no rio", "Station inventory: no flow series for this river"),
        ("TR-55, tabelas de número da curva, 1986", "TR-55, curve number tables, 1986"),
        ("Grupos hidrológicos de solos, 2005", "Hydrologic soil groups, 2005"),
        ("Desempenho das fórmulas de tempo de concentração, 2005", "Performance of time of concentration formulas, 2005"),
        ("Logradouros (camada 150), para localizar os endereços", "Street names (layer 150), to locate the addresses"),
        ("Plano Municipal de Saneamento, diagnóstico de drenagem, 2015", "Municipal Sanitation Plan, drainage diagnosis, 2015"),
        ("Plano de Contingência 2025-2026", "Contingency Plan 2025-2026"),
        ("Estações hidrológicas (posição do sensor)", "Hydrological stations (sensor position)"),
        ("Notícia sobre as oito estações hidrometeorológicas, 2024", "News on the eight hydrometeorological stations, 2024"),
        ("Drenagem urbana no vale do rio João Mendes, 2010", "Urban drainage in the João Mendes valley, 2010"),
        ("Suscetibilidade à inundação na bacia (usei o resumo)", "Flood susceptibility in the basin (I used the abstract)"),
        ("Área da bacia em estudo anterior (14,30 km²)", "Basin area in an earlier study (14.30 km²)"),
        ("Limite municipal (mapa de localização)", "Municipal boundary (location map)"),
        ("Mar e municípios vizinhos (mapa de localização)", "Sea and neighbouring municipalities (location map)"),
        # órgãos e autores
        ("Prefeitura de Niterói", "Niterói City Hall"), ("Agência Espacial Europeia", "European Space Agency"),
        ("Projeto MapBiomas", "MapBiomas Project"), ("Serviço Geológico do Brasil", "Geological Survey of Brazil"),
        ("Sartori, Lombardi Neto e Genovez (RBRH)", "Sartori, Lombardi Neto and Genovez (RBRH)"),
        ("Defesa Civil de Niterói", "Niterói Civil Defence"), ("Leal, dissertação (UERJ)", "Leal, dissertation (UERJ)"),
        ("Leal e Rocha Leão, Revista Continentes, 2019", "Leal and Rocha Leão, Revista Continentes, 2019"),
        ("Plano Diretor de Niterói, Mapa 6, 2019", "Niterói Master Plan, Map 6, 2019"),
        # licenças e tipos
        ("dado aberto municipal", "municipal open data"), ("publicação oficial", "official publication"),
        ("dado aberto", "open data"), ("artigo", "paper"), ("publicação municipal", "municipal publication"),
        ("trabalho acadêmico", "academic work"), ("dissertação", "dissertation")):
    texto(_pt, _en)
bloco("<b>Ferramentas.</b> QGIS 3.44 (projeto e pranchas), GRASS 8.5 (delimitação), Python com NumPy e GDAL (chuva e escoamento), Matplotlib (gráficos), openpyxl e Excel (planilha), three.js (vista 3D). Scripts escritos com apoio do Claude Code.",
      "<b>Tools.</b> QGIS 3.44 (project and sheets), GRASS 8.5 (delineation), Python with NumPy and GDAL (rainfall and runoff), Matplotlib (charts), openpyxl and Excel (spreadsheet), three.js (3D view). Scripts written with help from Claude Code.")
texto("Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia. Exercício acadêmico, sem responsabilidade técnica. Não usar para projeto, obra ou alerta de inundação.",
      "Author: Amanda M. P. Rodrigues — Engineering student. Academic exercise, with no professional liability. Do not use for design, construction or flood warning.")

# seção "altura acima do leito": o passo 7 monta o mesmo HTML nos dois idiomas, e os blocos casam na ordem
_BLOCO = _re.compile(r"<(h2|h3|p|li|th|td|button)\b[^>]*>(.*?)</\1>", _re.S)
_pts, _ens = [m.group(2) for m in _BLOCO.finditer(sec_pt)], [m.group(2) for m in _BLOCO.finditer(sec_en)]
assert len(_pts) == len(_ens), "a seção em inglês não tem a mesma estrutura"
for _a, _b in zip(_pts, _ens):
    if _a != _b:
        bloco(_a, _b)
_ALT = _re.compile(r'alt="([^"]*)"')
texto(_ALT.search(sec_pt).group(1), _ALT.search(sec_en).group(1))
bloco("Prancha 05<small>Altura acima do leito, PDF A3</small>", "Sheet 05<small>Height above the channel, PDF A3</small>")

# números soltos: vírgula decimal vira ponto (1:250,000 fica de fora, tem três casas)
_padroes = """[
  [/^(\\d+) anos$/, "$1 years"],
  [/^Prancha (0\\d)$/, "Sheet $1"],
  [/\\((\\S+) a (\\S+)\\)/, "($1 to $2)"],
  [/(\\d),(\\d{1,2})(?!\\d)/g, "$1.$2"]
 ]"""
_dados = {"titulo": "How much of a heavy rain becomes runoff in the João Mendes river? · Amanda M. P. Rodrigues",
          "aviso": "Maps, map sheets and downloadable files are in Portuguese.", "blocos": blocos, "textos": textos}
_js = "window.EN_PAGINA = " + json.dumps(_dados, ensure_ascii=False, indent=1)[:-2] + ',\n "padroes": ' + _padroes + "\n};\n"
(RAIZ / "idioma" / "estudo-bacia-joao-mendes.js").write_text(_js, encoding="utf-8", newline="\n")
print("tradução gravada:", len(blocos), "blocos,", len(textos), "textos")
