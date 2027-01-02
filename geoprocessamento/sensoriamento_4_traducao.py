# Tradução para o inglês, no formato do idioma.js. É executado pelo sensoriamento_4_pagina.py
# (usa as variáveis do passo 4). "blocos" troca o HTML de um elemento inteiro.
import re as _re


def _resumo(t):
    h = 5381
    for c in _re.sub(r"\s+", " ", t).strip():
        h = ((h * 33) ^ ord(c)) & 0xFFFFFFFF
    d, out = "0123456789abcdefghijklmnopqrstuvwxyz", ""
    while h:
        h, r = divmod(h, 36)
        out = d[r] + out
    return out or "0"


def _en(v, c=1):
    return f"{float(v):,.{c}f}"


blocos, textos = {}, {}
NOMES_OBRA = {"Pista de atletismo da UFF": "UFF athletics track", "Parque Orla de Piratininga": "Piratininga Waterfront Park", "Terminal do Caramujo": "Caramujo Bus Terminal",
              "Parque Poliesportivo da Concha Acústica": "Concha Acústica Sports Park"}


def obra_en(m):
    inicio = "Inside a public works area" if int(m["obra_publica_pct"]) >= 50 else "Partly inside a public works area"
    return f"{inicio}: {NOMES_OBRA[m['obra_publica']]}"


def bloco(pt, en):
    assert pt in html, "trecho sumiu da pagina: " + pt[:80]
    blocos[_resumo(pt)] = en


def texto(pt, en):
    assert pt in html or pt in ("Construções confirmadas", "Diferença de NDVI", "Inverno de 2026"), pt
    textos[pt] = en


bloco('Onde houve <em>construção sobre vegetação</em> em Niterói?', 'Where was there <em>construction over vegetation</em> in Niterói?')
texto("Estudo de caso · Sensoriamento remoto · Geoprocessamento", "Case study · Remote sensing · GIS")
texto("Comparei imagens de satélite dos invernos de 2019 a 2026 para achar lugares em que a vegetação caiu e não voltou, e conferi cada mancha em alta resolução. Entram nos mapas e totais apenas as construções e obras confirmadas (incluindo obras públicas); áreas só com solo exposto, pátio, vegetação seca ou grama sintética ficam de fora.",
      "I compared satellite images from the winters of 2019 to 2026 to find places where vegetation dropped and did not come back, then checked every patch on high-resolution imagery. Only confirmed constructions and works (including public works) enter the maps and totals; bare soil, yards, dry vegetation and synthetic turf are left out.")
texto("Censo 2022", "2022 Census")
texto(f"construções confirmadas em alta resolução (de {R['manchas']} manchas detectadas pelo satélite; {NG[3]} sem construção ficam fora)",
      f"confirmed constructions on high-resolution imagery (out of {R['manchas']} satellite-detected patches; {NG[3]} without visible construction are left out)")
texto(f"é a soma delas, de {br(R['vegetada_antes_ha'], 0)} ha que tinham vegetação",
      f"is their total, out of {_en(R['vegetada_antes_ha'], 0)} ha that had vegetation")
texto(f"{br(HV)} ha", f"{_en(HV)} ha")
texto(f"com sinal mais forte no satélite, somando {br(HA[1])} ha", f"with the strongest satellite signal, totalling {_en(HA[1])} ha")
texto(f"{R['em_todas_variacoes']} de {NV}", f"{R['em_todas_variacoes']} of {NV}")
texto("aparecem em todas as variações de corte e período testadas", "show up in every threshold and period variation tested")
texto("Imagem 2026", "2026 image")
texto("Construções", "Constructions")
texto("Construções confirmadas", "Confirmed constructions")
texto("Diferença", "Difference")
texto("Diferença de NDVI", "NDVI difference")
texto("Inverno de 2019", "Winter 2019")
texto("Inverno de 2026", "Winter 2026")
texto("Arraste para comparar", "Drag to compare")
texto("O que comparar com 2019", "What to compare with 2019")
texto("Niterói vista pelo Sentinel-2 no inverno de 2019", "Niterói seen by Sentinel-2 in winter 2019")
texto("Camada comparada com a imagem de 2019", "Layer compared with the 2019 image")
for pt, en in (("Contorno das construções confirmadas", "Outline of confirmed constructions"), ("Em área de obra pública (numeradas)", "Inside a public works area (numbered)"),
               ("Aparecem em roxo as construções com metade ou mais da área dentro do contorno de uma obra pública.", "Constructions with half or more of their area inside a public works outline are shown in purple."),
               ("Construção confirmada — sinal mais forte (numeradas)", "Confirmed construction — strongest signal (numbered)"),
               ("Outras construções confirmadas", "Other confirmed constructions"), ("Proteção integral", "Strict protection"),
               ("Cursos d'água", "Waterways"), ("Queda de 0,20 ou mais", "Drop of 0.20 or more"),
               ("Queda de 0,10 a 0,20", "Drop of 0.10 to 0.20"), ("Pouca mudança", "Little change"),
               ("Ganho de mais de 0,10", "Gain above 0.10")):
    texto(pt, en)
bloco('Construções com <em>sinal mais forte</em>', 'Constructions with <em>strongest signal</em>')
texto("Entram aqui as construções confirmadas cujo índice de vegetação não voltou a subir e que continuam aparecendo com um corte mais exigente. A frase em negrito descreve o que se vê na imagem de alta resolução.",
      "This group holds the confirmed constructions whose vegetation index has not risen again and that still show up with a stricter threshold. The bold sentence describes what is visible on the high-resolution image.")
texto(f"Das {NG[1]}, {g1_uc} tocam uma unidade de proteção integral no mapa, o que não significa irregularidade.",
      f"Of the {NG[1]}, {g1_uc} touch a strictly protected area on the map, which does not mean anything irregular.")
bloco(f"<b>Um exemplo de leitura:</b> mancha 9, em Camboinhas. O NDVI foi de {br(m9['ndvi_2023'], 2)} em 2023 para {br(m9['ndvi_2026'], 2)} em 2026, e na imagem de alta resolução o terreno verde deu lugar a um condomínio em construção.",
      f"<b>A reading example:</b> patch 9, in Camboinhas. NDVI went from {_en(m9['ndvi_2023'], 2)} in 2023 to {_en(m9['ndvi_2026'], 2)} in 2026, and on the high-resolution image the green plot gave way to a residential complex under construction.")
bloco("<b>Isto não é denúncia.</b> O satélite e a imagem de alta resolução mostram que houve construção ou obra, não se havia licença ou autorização. Pode ser obra pública ou empreendimento licenciado. Aparecer dentro de proteção integral no mapa também não significa irregularidade, e nada aqui aponta responsável.",
      "<b>This is not an accusation.</b> The satellite and high-resolution imagery show that construction or works took place, not whether permits were granted. It may be public works or a licensed development. Falling inside a strictly protected area on the map does not mean anything irregular either, and nothing here points to anyone responsible.")
for m in G[1]:
    i = int(m["id"])
    texto(f"{br(m['area_ha'], 2)} ha", f"{_en(m['area_ha'], 2)} ha")
    texto(OBS[str(i)][0], OBS[str(i)][1])
    if m["voltando"] == "sim":
        texto("O índice já volta a subir.", "The index is already rising again.")
    pct = float(m["uc_integral_pct"])
    uc_pt, uc_en = ("Sim", "Yes") if pct > 50 else (("Em parte", "Partly") if pct > 0 else ("Não", "No"))
    bloco(f"NDVI {br(m['ndvi_antes'], 2)} → {br(m['ndvi_depois'], 2)}<br>Queda visível no índice desde {m['ano_queda']}<br>Em UC de proteção integral: {uc_pt}<br>Curso d'água mais próximo: {br(m['dist_curso_m'], 0)} m",
          f"NDVI {_en(m['ndvi_antes'], 2)} → {_en(m['ndvi_depois'], 2)}<br>Drop visible in the index since {m['ano_queda']}<br>Inside a strictly protected area: {uc_en}<br>Nearest waterway: {_en(m['dist_curso_m'], 0)} m")
    for ano in (2019, 2026):
        texto(f"Mancha {i} no inverno de {ano}", f"Patch {i} in winter {ano}")
bloco('Outras <em>construções confirmadas</em>', 'Other <em>confirmed constructions</em>')
texto("Aqui entram as demais construções e obras públicas confirmadas em alta resolução, em que o índice de vegetação já voltou a subir em parte da área ou a mancha some com um corte mais exigente.",
      "This list holds the other constructions and public works confirmed on high-resolution imagery where the vegetation index has partly risen again or the patch disappears under a stricter threshold.")
texto(TIT2, f"Other confirmed constructions: {NG[2]} patches, {_en(HA[2])} ha")
texto(f"As outras {NG[3]} manchas detectadas pelo satélite ({len(SOLO)} de solo exposto ou pátio sem edificação clara, {len(SECA)} de vegetação seca, morta ou roçada e {SINT} troca de gramado por grama sintética) ficam fora dos mapas e totais, mas constam no CSV para conferência.",
      f"The other {NG[3]} satellite-detected patches ({len(SOLO)} of bare soil or yards without clear buildings, {len(SECA)} of dried, dead or mowed vegetation and {SINT} natural-to-synthetic turf swap) are left out of the maps and totals, but remain in the CSV for inspection.")
for pt, en in (("Nº", "No."), ("Bairro", "Neighbourhood"), ("Área", "Area"), ("Nativa 2019 (MapBiomas)", "Native 2019 (MapBiomas)"), ("Nativa (INEA)", "Native (INEA)"), ("O que se vê (e nota do satélite)", "What is visible (and satellite note)"), ("Local", "Location"), ("mapa", "map")):
    texto(pt, en)
MOTIVOS = {"o índice já volta a subir": "index already rising again",
           "some com corte mais exigente": "disappears with a stricter threshold"}
for m in G[2]:
    texto(f"{br(m['area_ha'], 2)} ha", f"{_en(m['area_ha'], 2)} ha")
    obs_en = OBS[m["id"]][1]
    texto(observacao(m), obs_en + (f" · {obra_en(m)}" if m["obra_publica"] else "") + f" ({MOTIVOS[motivo(m)]})")
    for campo in ("nativa_mapbiomas2019_pct", "nativa_inea_pct"):
        texto(f"{m[campo]}%", f"{m[campo]}%")
for m in G[1]:
    texto(rotulo_nativa(m), f"Native vegetation: {m['nativa_mapbiomas2019_pct']}% on MapBiomas 2019, {m['nativa_inea_pct']}% on INEA")
    if m["obra_publica"]:
        texto(rotulo_obra(m), obra_en(m))
bloco('Era <em>vegetação nativa?</em>', 'Was it <em>native vegetation?</em>')
def lista_en(ids):
    return lista(ids).replace(" e ", " and ")


nat_g1_en = f"patch {lista_en(NAT['ambos_grupo1'])}" if len(NAT["ambos_grupo1"]) == 1 else f"patches {lista_en(NAT['ambos_grupo1'])}"
texto(f"Comparei dois mapas. Nos dois, {len(NAT['ambos'])} das {NV} construções tinham metade ou mais da área sobre vegetação nativa: {lista(NAT['ambos'])}.",
      f"I compared two maps. On both, {len(NAT['ambos'])} of the {NV} constructions had half or more of their area on native vegetation: {lista_en(NAT['ambos'])}.")
bloco(f"MapBiomas, mapa de 2019: <b>{NAT['mapbiomas_2019']} manchas</b>", f"MapBiomas, 2019 map: <b>{NAT['mapbiomas_2019']} patches</b>")
bloco(f"INEA, 1:25.000: <b>{NAT['inea']} manchas</b>", f"INEA, 1:25,000: <b>{NAT['inea']} patches</b>")
bloco(f"nos dois e no grupo de sinal mais forte: <b>{nat_g1_lbl}</b>", f"on both and in the strongest-signal group: <b>{nat_g1_en}</b>")
texto(f"O MapBiomas mostra 2019, o começo do período, mas tem pixel de 30 m, grande para manchas pequenas: {br(NAT['ha']['urbana_2019'], 1)} dos {br(NAT['ha']['total'], 1)} ha caem em área urbana. O mapa do INEA é mais detalhado e não informa o ano. Onde os dois discordam, não dá para afirmar.",
      f"MapBiomas shows 2019, the start of the period, but its 30 m pixel is large for small patches: {br(NAT['ha']['urbana_2019'], 1).replace(',', '.')} of the {br(NAT['ha']['total'], 1).replace(',', '.')} ha fall on urban area. The INEA map is more detailed and does not state its year. Where the two disagree, nothing can be claimed.")
bloco('Há <em>obra pública?</em>', 'Is there <em>public works?</em>')
for pt, en in (("Pista de atletismo da UFF", "UFF athletics track"), ("Notícia da pista", "News on the track"), ("Parque Orla de Piratininga", "Piratininga Waterfront Park"), ("Parque Poliesportivo da Concha Acústica", "Concha Acústica Sports Park"),
               ("Terminal do Caramujo", "Caramujo Bus Terminal"), ("Notícia do parque", "News on the park"),
               ("Notícia do parque esportivo", "News on the sports park"), ("Notícia do terminal", "News on the terminal")):
    texto(pt, en)
texto(f", no Gragoatá, com recuperação anunciada pela Prefeitura em 2022: mancha {lista(OBR[0]['dentro'])}.",
      f", in Gragoatá, restoration announced by the City Hall in 2022: patch {lista(OBR[0]['dentro'])}.")
texto(f", inaugurado em 2024: manchas {lista(OBR[1]['dentro'])}. Com menos da metade dentro, na cor do grupo: {lista(OBR[1]['em_parte'])}.",
      f", opened in 2024: patches {lista_en(OBR[1]['dentro'])}. Less than half inside, in the group colour: {lista_en(OBR[1]['em_parte'])}.")
texto(f", com obras em andamento em 2025: mancha {lista(OBR[2]['dentro'])}.", f", works in progress in 2025: patch {lista(OBR[2]['dentro'])}.")
texto(f", obra iniciada em 2024: mancha {lista(OBR[3]['em_parte'])}, com menos da metade dentro, na cor do grupo.",
      f", works started in 2024: patch {lista(OBR[3]['em_parte'])}, less than half inside, in the group colour.")
texto("Estar dentro da área não prova que a obra causou a mudança. Os contornos são do OpenStreetMap, um mapa colaborativo; o da pista, que não está lá, tracei sobre a imagem Esri World Imagery. Não achar uma obra não quer dizer que as outras manchas não sejam de obra pública.",
      "Being inside the area does not prove the works caused the change. The outlines come from OpenStreetMap, a collaborative map; the track is not there, so I traced it over Esri World Imagery. Not finding works does not mean the other patches are not public works.")
texto("Uso do solo 1:25.000 (INEA)", "1:25,000 land use (INEA)")
texto("MapBiomas Coleção 11, cobertura 30 m (CC BY 4.0)", "MapBiomas Collection 11, 30 m land cover (CC BY 4.0)")
bloco("<b>Vegetação nativa e obras.</b> A área de cada mancha foi cruzada com o MapBiomas de 2019 (30 m), com o mapa de uso do solo do INEA e com os contornos de quatro obras públicas. Esses cruzamentos não mudam os grupos.",
      "<b>Native vegetation and works.</b> Each patch was overlaid with the 2019 MapBiomas map (30 m), with INEA's land use map and with the outlines of four public works. These overlays do not change the groups.")
texto("Ver o local no mapa →", "See the place on the map →")
texto(f"A Prancha 02 e a camada Diferença mostram {br(R['dif_ha']['queda_020'], 0)} ha com queda de 0,20 ou mais porque contam todo pixel de terra, sem esses dois filtros.",
      f"Sheet 02 and the Difference layer show {_en(R['dif_ha']['queda_020'], 0)} ha with a drop of 0.20 or more because they count every land pixel, without these two filters.")
bloco('Bairros com <em>mais área</em>', 'Neighbourhoods with <em>the most area</em>')
texto("Hectares e número de construções confirmadas. Bairros do Censo 2022.", "Hectares and number of confirmed constructions. Neighbourhoods from the 2022 Census.")
for _b, n, h in R["por_bairro_validas"][:8]:
    texto(f"{br(h)} ha · {n}", f"{_en(h)} ha · {n}")
bloco('O resultado <em>muda</em> com o corte', 'The result <em>changes</em> with the threshold')
texto("O tamanho da queda que entra na conta é uma escolha, e ela pesa. Área de pixels que tinham vegetação antes e continuaram baixos em 2025 e em 2026, ainda sem descartar as manchas pequenas:",
      "How large a drop must be to count is a choice, and it matters. Area of pixels that had vegetation before and stayed low in 2025 and 2026, before small patches are discarded:")
bloco(f"queda de 0,15 ou mais: <b>{br(s['-0.15'])} ha</b>", f"drop of 0.15 or more: <b>{_en(s['-0.15'])} ha</b>")
bloco(f"queda de 0,20 ou mais (a usada aqui): <b>{br(s['-0.2'])} ha</b>", f"drop of 0.20 or more (used here): <b>{_en(s['-0.2'])} ha</b>")
bloco(f"queda de 0,25 ou mais: <b>{br(s['-0.25'])} ha</b>", f"drop of 0.25 or more: <b>{_en(s['-0.25'])} ha</b>")
texto(f"Mudar o corte, o período ou a vegetação mínima leva o total bruto detectado pelo satélite de {min(var_n)} a {max(var_n)} manchas. Das {NV} construções confirmadas, {R['em_todas_variacoes']} aparecem em todas as variações.",
      f"Changing the threshold, the period or the minimum vegetation moves the raw satellite total from {min(var_n)} to {max(var_n)} patches. Of the {NV} confirmed constructions, {R['em_todas_variacoes']} show up in every variation.")
texto("Por isso este é um exercício de leitura de mudança, não uma medida de quanto Niterói desmatou.",
      "So this is an exercise in reading change, not a measure of how much Niterói has deforested.")
bloco('O estudo <em>em prancha</em>', 'The study <em>as map sheets</em>')
texto("Mapas em A3 feitos no QGIS. Toque para abrir o PDF.", "A3 maps made in QGIS. Tap to open the PDF.")
for pt, en in (("Onde houve construção", "Where construction occurred"), ("Quanto mudou", "How much changed"), ("Antes e depois do grupo 1", "Before and after, group 1")):
    n = {"Onde houve construção": 1, "Quanto mudou": 2, "Antes e depois do grupo 1": 3}[pt]
    texto(f"Prancha 0{n} · {pt}", f"Sheet 0{n} · {en}")
    texto(f"Prancha 0{n}: {pt}", f"Sheet 0{n}: {en}")
    bloco(f"Prancha 0{n}<small>{pt}, PDF A3</small>", f"Sheet 0{n}<small>{en}, A3 PDF</small>")
texto("Arquivos", "Files")
bloco(f"Lista das manchas<small>Todas as {R['manchas']} (com filtro de construção), CSV</small>", f"Patch list<small>All {R['manchas']} (with construction filter), CSV</small>")
bloco("Projeto QGIS<small>Camadas e pranchas (.zip)</small>", "QGIS project<small>Layers and sheets (.zip)</small>")
bloco('Como foi feito e <em>até onde vale</em>', 'How it was done and <em>how far it holds</em>')
bloco(f"<b>Imagens.</b> Sentinel-2 L2A, de junho a setembro, {cenas_n} datas com pouca nuvem entre 2019 e 2026. De cada inverno entra a mediana dos pixels sem nuvem.",
      f"<b>Images.</b> Sentinel-2 L2A, June to September, {cenas_n} low-cloud dates between 2019 and 2026. Each winter is the median of the cloud-free pixels.")
bloco(f"<b>Antes e depois.</b> Antes é a mediana de 2019 a 2021. Depois é a de 2024 a 2026. Assim uma única data ruim não decide o resultado. Em {desde_2021} das construções confirmadas a queda já aparece em 2021, ainda dentro do período anterior. Nelas a mediana dos três anos tende a ficar com o valor de 2019 ou 2020, então a comparação continua valendo.",
      f"<b>Before and after.</b> Before is the median of 2019 to 2021. After is 2024 to 2026. This way one bad date does not decide the result. In {desde_2021} of the confirmed constructions the drop already shows in 2021, still inside the earlier period. There the three-year median tends to take the 2019 or 2020 value, so the comparison still holds.")
bloco("<b>O que entra.</b> Pixel com NDVI de 0,50 ou mais no antes, queda de 0,20 ou mais, e ainda pelo menos 0,15 abaixo em 2025 e em 2026. Manchas menores que 0,25 ha ficam de fora.",
      "<b>What counts.</b> A pixel with NDVI of 0.50 or more before, a drop of 0.20 or more, and still at least 0.15 lower in both 2025 and 2026. Patches under 0.25 ha are left out.")
bloco(f"<b>Filtro de construções confirmadas.</b> Todas as {R['manchas']} manchas detectadas pelo satélite foram conferidas em alta resolução: a ortofoto de 2019 da Prefeitura (antes) e a Esri World Imagery de 20/09/2025 ou 28/01/2026 (depois). Apenas as {CONSTR} em que há construção ou obra claramente visível (incluindo obras públicas) entram nos mapas e totais. As outras {NG[3]} ({len(SOLO)} de solo exposto ou pátio sem edificação clara, {len(SECA)} de vegetação seca, morta ou roçada e {SINT} troca de gramado por grama sintética) ficam fora, mas seguem registradas no CSV. A conferência foi feita com apoio de IA sobre as imagens em alta resolução; não substitui visita a campo nem mede o que o método deixou de detectar.",
      f"<b>Confirmed constructions filter.</b> All {R['manchas']} satellite-detected patches were checked on high-resolution imagery: the City Hall’s 2019 orthophoto (before) and Esri World Imagery from 20 September 2025 or 28 January 2026 (after). Only the {CONSTR} with clearly visible construction or works (including public works) enter the maps and totals. The other {NG[3]} ({len(SOLO)} of bare soil or yards without clear buildings, {len(SECA)} of dried, dead or mowed vegetation and {SINT} natural-to-synthetic turf swap) are left out, while remaining recorded in the CSV. The check was carried out with AI assistance on high-resolution imagery; it does not replace a site visit and does not measure what the method missed.")
bloco(f"<b>Dois grupos no mapa.</b> O grupo 1 reúne as construções cujo índice não voltou a subir e que seguem aparecendo com um corte mais exigente; o 2, as demais construções confirmadas. \"Corte mais exigente\" quer dizer aparecer também com queda de 0,25, com NDVI anterior de 0,60 e sem o ano de 2021 no período anterior. Das {NV} construções confirmadas, {fora_uc} ficam inteiramente fora da proteção integral.",
      f"<b>Two groups on the map.</b> Group 1 holds the constructions whose index has not risen again and that still show up with a stricter threshold; group 2, the other confirmed constructions. A \"stricter threshold\" means the patch also shows up with a 0.25 drop, with a prior NDVI of 0.60 and without 2021 in the earlier period. Of the {NV} confirmed constructions, {fora_uc} are entirely outside strict protection.")
bloco("<b>O que não entra.</b> Legalidade e licença não foram avaliadas, e não houve visita a campo. Relevo e sombra de inverno podem criar falso alarme na detecção inicial.",
      "<b>What is not covered.</b> Legality and permits were not assessed, and there was no site visit. Terrain and winter shadow can raise false alarms in the initial detection.")
_ref = _re.search(r"<li>(<b>Referências\.</b>.*?)</li>", html, _re.S).group(1)
bloco(_ref, "<b>References.</b> Boundary, neighbouring cities and neighbourhoods from IBGE (2022 Census). Protected areas from SIGeo Niterói and INEA. Waterways from the City Hall’s Map 6 (2019); the distance is measured on plan and does not indicate impact. Water masked with ESA WorldCover 2021 and lagoons from Overture Maps, © OpenStreetMap contributors. Images: Copernicus Sentinel, modified data, via Earth Search on AWS. Image check: SIGeo Niterói 2019 mosaic and Esri World Imagery (Esri, Vantor). Accessed on 1–2 January 2027.")
for pt, en in (("Links das fontes.", "Source links."), ("Malhas territoriais (IBGE)", "Territorial boundaries (IBGE)"),
               ("SIGeo (Prefeitura de Niterói)", "SIGeo (Niterói City Hall)"),
               ("Parque Estadual da Serra da Tiririca (INEA)", "Serra da Tiririca State Park (INEA)"),
               ("Mapa 6 (Prefeitura de Niterói)", "Map 6 (Niterói City Hall)"),
               ("Parque Orla de Piratininga (Prefeitura de Niterói)", "Piratininga Waterfront Park (Niterói City Hall)"),
               ("Mosaico 2019 (SIGeo Niterói)", "2019 mosaic (SIGeo Niterói)")):
    texto(pt, en)
texto("Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia", "Author: Amanda M. P. Rodrigues — Engineering student")
texto("Exercício acadêmico, sem responsabilidade técnica. A lista mostra onde as imagens indicam construções e não acusa ninguém.",
      "Academic exercise, without technical liability. The list shows where imagery indicates construction and accuses no one.")
texto("Fechar", "Close")
texto("Imagem ampliada", "Enlarged image")

_pag = {"titulo": "Where was there construction over vegetation in Niterói? · Amanda M. P. Rodrigues",
        "aviso": "Map sheets and downloadable files are in Portuguese.", "blocos": blocos, "textos": textos}
with open(os.path.join(REPO, "idioma", "estudo-sensoriamento.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("window.EN_PAGINA = " + json.dumps(_pag, ensure_ascii=False, indent=1) + ";\n")
