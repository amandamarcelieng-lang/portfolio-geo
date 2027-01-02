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
texto("Censo 2022", "2022 Census")
texto(f"{br(HV)} ha", f"{_en(HV)} ha")
texto(f"{R['em_todas_variacoes']} de {NV}", f"{R['em_todas_variacoes']} of {NV}")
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
               ("Construção confirmada, sinal mais forte (numeradas)", "Confirmed construction — strongest signal (numbered)"),
               ("Outras construções confirmadas", "Other confirmed constructions"), ("Proteção integral", "Strict protection"),
               ("Cursos d'água", "Waterways"), ("Queda de 0,20 ou mais", "Drop of 0.20 or more"),
               ("Queda de 0,10 a 0,20", "Drop of 0.10 to 0.20"), ("Pouca mudança", "Little change"),
               ("Ganho de mais de 0,10", "Gain above 0.10")):
    texto(pt, en)
bloco('Construções com <em>sinal mais forte</em>', 'Constructions with <em>strongest signal</em>')
texto(f"Das {NG[1]}, {g1_uc} tocam uma unidade de proteção integral no mapa, o que não significa irregularidade.",
      f"Of the {NG[1]}, {g1_uc} touch a strictly protected area on the map, which does not mean anything irregular.")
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
texto(TIT2, f"Other confirmed constructions: {NG[2]} patches, {_en(HA[2])} ha")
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
texto("Estar dentro da área não prova que a obra causou a mudança. Os contornos são do OpenStreetMap, um mapa colaborativo; o da pista, que não está lá, foi traçado sobre a imagem Esri World Imagery. Não achar uma obra não quer dizer que as outras manchas não sejam de obra pública.",
      "Being inside the area does not prove the works caused the change. The outlines come from OpenStreetMap, a collaborative map; the track is not there, so it was traced over Esri World Imagery. Not finding works does not mean the other patches are not public works.")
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
bloco(f"<b>Antes e depois.</b> Antes é a mediana de 2019 a 2021. Depois é a de 2024 a 2026. Assim uma única data ruim não decide o resultado. Em {desde_2021} das construções confirmadas a queda já aparece em 2021, ainda dentro do período anterior. Isso tem um custo: quando o terreno é limpo cedo, a mediana dos três anos abaixa e a mudança pode escapar, como mostra <a href=\"#fora\">o que o método deixou passar</a>.",
      f"<b>Before and after.</b> Before is the median of 2019 to 2021. After is 2024 to 2026. This way one bad date does not decide the result. In {desde_2021} of the confirmed constructions the drop already shows in 2021, still inside the earlier period. This has a cost: when land is cleared early, the three-year median drops and the change can slip through, as shown in <a href=\"#fora\">what the method missed</a>.")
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

# textos explicativos definidos no passo 4
bloco(LEAD, f'I wanted to find where Niterói had vegetation and now has buildings or works. I compared satellite images from 2019 to 2026 and then each place was checked in high resolution with AI assistance.')
bloco(K1, f'places with construction or works. The satellite flagged {R["manchas"]}, and the other {NG[3]} were left out')
bloco(K2, f'is their total area, close to {CAMPOS} football pitches')
bloco(K3, f'are the firmest cases, totalling {_en(HA[1])} ha')
bloco(K4, f'still show up when I change the rules of the calculation')
bloco(T_UM, f'The study in <em>one minute</em>')
bloco(H_NDVI, f'How does a satellite see vegetation?')
bloco(P_NDVI, f'For each 10 metre square I calculated NDVI, a vegetation index. Living plants reflect a lot of infrared and absorb red light. So dense forest sits near 0.8, while roofs, asphalt and soil sit far below. When the number drops sharply and does not recover, something changed on the ground.')
bloco(H_PASSOS, f'How I got to {NV}')
bloco(L1, f'I gathered winter images of every year from 2019 to 2026, on {cenas_n} low-cloud dates.')
bloco(L2, f'I marked where there was vegetation in 2019 to 2021 and the index dropped and stayed low in 2025 and 2026. That gave {R["manchas"]} patches.')
bloco(L3, f'Each patch was checked in high resolution with AI assistance, comparing the City Hall’s 2019 aerial photo with a recent Esri image.')
bloco(L4, f'The {NV} where construction or works are visible are counted.')
bloco(H_NAO, f'What the number does not say')
bloco(N1, f'It is not the total number of works in Niterói. Works under 0.25 ha (about a third of a football pitch), on land that had no vegetation to begin with, or hidden under the trees are left out. <a href="#fora">Plots cleared right at the start of the period</a> also slipped through.')
bloco(N2, f'It does not say whether the works are legal or who carried them out. Permits were not assessed, and there are both public and private works.')
bloco(N3, f'Land that was only cleared or excavated was left out. Deciding what counts as construction was a visual reading, with borderline cases such as a paved yard.')
bloco(N4, f'The recent image used for the check is from September 2025 or January 2026.')
bloco(H_MAPA, f'How to read the map')
bloco(P_MAPA, f'Drag the bar to compare with 2019. The buttons change what appears on the other side: the 2026 image, the marked constructions or the index difference, where red is a drop and green is a gain.')
bloco(DENUNCIA, f'<b>This is not an accusation.</b> The images show that construction or works took place, not whether there was a permit. It may be public works or a licensed development. Appearing in a protected area on the map does not mean anything irregular either, and nothing here points to anyone responsible.')
bloco(G1_INTRO, f'These are the firmest cases: the index has not risen again and the patch still shows up under stricter rules.')
bloco(FOTOS, f'The card photos come from the Sentinel-2 satellite, at 10 metres per pixel, which is why they look blurry. The bold sentence describes what is visible on the high-resolution image. Each card links to the place on Google Maps.')
bloco(EXEMPLO, f'<b>A reading example:</b> patch 9, in Camboinhas. The index went from {_en(m9["ndvi_2023"], 2)} in 2023 to {_en(m9["ndvi_2026"], 2)} in 2026. On the high-resolution image, the vegetated plot became a residential complex under construction.')
bloco(G2_INTRO, f'These are the other constructions. Here the index has already risen again over part of the area, or the patch disappears under stricter rules.')
bloco(FORA, f'Another {NG[3]} patches were left out of the maps and totals: {len(SOLO)} of bare soil or yards without clear buildings, {len(SECA)} of dried, dead or mowed vegetation and {SINT} lawn turned into synthetic turf. All are in the CSV.')
bloco(NATIVA, f'Native vegetation is what belongs to the region, such as the Atlantic Forest, not lawns or gardens. I overlaid the patches with two maps. On both, {len(NAT["ambos"])} of the {NV} constructions had half or more of their area on native vegetation: {lista_en(NAT["ambos"])}.')
bloco(CORTE, f'How far the index must drop to count is a choice, and it weighs on the result. This is the area that dropped and stayed low, before small patches are discarded:')

# uso de IA
bloco(T_IA, 'Where <em>AI</em> came in')
bloco(H_FEZ, 'What AI did in this study')
bloco(F1, 'It helped write the scripts that download the images, calculate the index and build the maps.')
bloco(F2, 'It compared the 2019 photo with the recent image, patch by patch, and described what is visible.')
bloco(F3, 'It helped draft the text on this page.')
bloco(ERRA, 'AI also makes mistakes. A second review found three patches with visible construction left out (6, 26 and 46) and one with only excavation counted in (41). All four were fixed. That is why its reading needs to be checked by a person, and by a site visit when the decision matters.')
bloco(H_MON, 'How AI could help with monitoring')
bloco(P_MON, 'This is a proposal, it is not running yet.')
bloco(M1, 'Every year, after winter, the script downloads the new images and redoes the calculation.')
bloco(M2, 'New patches are set apart from those already on the list.')
bloco(M3, 'AI does the first screening in high resolution: construction, dry vegetation, bare soil or unsure.')
bloco(M4, 'A person checks, especially the unsure ones, before any number changes.')
bloco(M5, 'The page and the maps are updated, with the date of each image.')
bloco(LIM, 'Limits: the free high-resolution imagery is not updated on a fixed date, and 61 examples are too few to train a dedicated recognition model. Monitoring serves to know where to look, not to accuse anyone.')
bloco(TAG_IA, 'AI')

# piloto de inventário
bloco(T_PIL, 'What if <em>every building</em> counted?')
bloco(PIL_1, f'The study above only looks for places where vegetation was lost, in patches of at least 0.25 ha. To see what is missing for a building inventory, I ran a test on a whole neighbourhood, São Domingos, {_en(PR5["area_ha"], 0)} ha: AI compared the City Hall’s 2019 aerial photo with a recent high-resolution image, and I checked all {len(PIL)} markings.')
bloco(PIL_2, f'<b>{len(novas)} new buildings</b>, about {_en(area_novas, 0)} m² of roof. There were also {leves} lightweight structure, {obras} works without a roof and {duvidas} doubtful cases.')
bloco(PIL_F1, 'The 2019 aerial photo, with what changed since then marked.')
bloco(PIL_F2, 'The same outlines on the 2026 Sentinel-2 image. At 10 m per pixel, most of them can barely be seen.')
bloco(T_MOSTRA, 'What the test shows')
bloco(PIL_M1, f'Of the {len(novas)} new buildings, {pequenas} are smaller than 0.25 ha, the minimum in the main study, and only {na_mancha} touch one of its patches. The largest, about {_en(round(int(maior["area_m2"]), -2), 0)} m², was built mostly where there was already little vegetation.')
bloco(PIL_M2, f'Comparing map outlines is not enough. The current outlines gave {PR5["candidatas"]} candidates for new buildings, and only {PR5["candidatas_em_construcao_nova"]} actually fell on a new building.')
bloco(PIL_M3, f'The current outline dataset used here has fewer buildings in the neighbourhood ({_en(PR5["predios_overture"], 0)}) than the City Hall’s 2019 one ({_en(PR5["predios_2019_sigeo"], 0)}). On its own, it cannot tell what exists today.')
bloco(PIL_M4, 'The whole neighbourhood had to be looked at: part of what changed was not in any outline.')
bloco(T_LIM, 'How far it holds')
bloco(PIL_L1, 'It is a test on a single neighbourhood. The numbers do not apply to the city.')
bloco(PIL_L2, 'Extensions, added floors and buildings under about 50 m² were not counted.')
bloco(PIL_L3, f'{desenhados} outlines were drawn by hand over the image and are approximate.')
bloco(PIL_L4, 'I checked after seeing the AI reading, so it was not a blind check.')
bloco(PIL_L5, 'The recent image used in the comparison is Esri World Imagery and is not reproduced here. A new building does not imply any irregularity.')
bloco(T_TAB, f'The {len(PIL)} markings')
bloco(PIL_FONTES, 'Aerial photo: <a href="https://geo.niteroi.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2019_mapservice/MapServer">SIGeo Niterói 2019 mosaic</a>, <a href="https://www.sigeo.niteroi.rj.gov.br/pages/dados-abertos">free to use with the source cited</a>. Outlines: <a href="https://docs.overturemaps.org/attribution/">© OpenStreetMap contributors, Overture Maps Foundation</a> (ODbL), with Google Open Buildings (CC BY 4.0) and Microsoft. Neighbourhood boundary: IBGE, 2022 Census. Copernicus Sentinel, modified data. Accessed 2 January 2027.')
for pt, en in (("Construção nova", "New building"), ("Estrutura leve", "Lightweight structure"), ("Obra sem telhado", "Works without a roof"), ("Dúvida", "Doubtful"),
               ("Conjunto de módulos ao lado da pista", "Set of modules next to the track"), ("Prédio grande de cobertura branca", "Large building with a white roof"),
               ("Prédio comprido junto à avenida", "Long building by the avenue"), ("Prédio menor ao lado do N03", "Smaller building next to N03"),
               ("Torre em terreno antes limpo", "Tower on a previously cleared plot"), ("Segunda torre no mesmo terreno", "Second tower on the same plot"),
               ("Estruturas ao lado do campo novo", "Structures next to the new pitch"), ("Galpão comprido, no lugar de construções menores", "Long shed, replacing smaller buildings"),
               ("Cobertura grande entre prédios altos", "Large roof between tall buildings"), ("Estufas novas", "New greenhouses"),
               ("Campo, quadra e arquibancada novos", "New pitch, court and stands"), ("Pátio e pisos novos junto ao prédio da UFF", "New yard and paving by the UFF building"),
               ("Estrutura pequena ao lado da pista", "Small structure next to the track"), ("Base de um prédio alto, sem ver bem", "Base of a tall building, hard to see"),
               ("Item", "Item"), ("Leitura", "Reading"), ("O que é", "What it is"), ("Área aprox.", "Approx. area"), ("Local", "Location"), ("mapa", "map"),
               ("Projeto QGIS do piloto", "Pilot QGIS project"), ("ZIP com foto de 2019 e camadas", "ZIP with the 2019 photo and layers"), ("Marcações do piloto", "Pilot markings"),
               ("Mapa de São Domingos com as marcações sobre a foto aérea de 2019", "Map of São Domingos with the markings on the 2019 aerial photo"),
               ("Mapa de São Domingos com as marcações sobre o Sentinel-2 de 2026", "Map of São Domingos with the markings on the 2026 Sentinel-2 image")):
    texto(pt, en)

# terrenos que o método deixou passar
bloco(T_FORA, 'What the method <em>missed</em>')
bloco(FO_1, f'While checking a plot in Camboinhas, I saw that the area that became construction was much larger than the marked outline. It is about {_en(FR["exemplo_ha"], 2)} ha, and the calculation had only caught two pieces, of {_en(FR["exemplo_pedacos_ha"][0], 2)} and {_en(FR["exemplo_pedacos_ha"][1], 2)} ha, too small to count.')
bloco(FO_2, 'The reason lies in the “before”, which is the median of 2019, 2020 and 2021. When land is cleared as early as 2020 or 2021, that median drops and the fall looks smaller than it was.')
_res = (f'{FR["construcao"]} have new construction' if FR["ja_existia"] else 'all of them have new construction') + f', {_en(FR["construcao_ha"])} ha in total.'
bloco(FO_3, f'I ran the calculation again for the whole city comparing with 2019 only, and also with 2019 and 2020. {FR["novas"]} patches showed up outside the original ones, and AI saw construction or works in {FR["vistas_ia"]}. I checked those {FR["vistas_ia"]}: <b>{_res}</b>'
      + (f' In the other {FR["ja_existia"]}, what is visible already existed in 2019.' if FR["ja_existia"] else ''))
bloco(FO_4, f'They are shown separately: the {NV} constructions and the {_en(HV)} ha of the study have not changed.')
bloco(FO_F, f'In orange, the {NV} constructions in the study. In pink, the {FR["construcao"]} plots that were left out.')
bloco(T_FLIM, 'How far it holds')
bloco(FO_L1, 'The first reading was done by AI and then I checked each one. '
      + (f'In {FR["revistos"]} I had marked that it already existed in 2019 and changed after looking again with AI. ' if FR["revistos"] else '')
      + 'It was not a blind check.')
bloco(FO_L6, f'The area is that of the patch where the green disappeared, not the size of the works. In {FR["em_parte"]} of the {FR["construcao"]}, only part of the outline was built on, and some works extend beyond it.')
if FORA_NUM:
    bloco(FO_SAIU, f'{" and ".join(FORA_NUM)} were removed from the table because they already existed in 2019. They remain in the CSV.')
bloco(N5, 'The total area is that of the patches where the green disappeared, not the built area. The works may take up only part of a patch or extend beyond it.')
bloco(FO_L2, 'This is not the complete list either. Areas under 0.25 ha, or already without vegetation in 2019, are still left out.')
bloco(FO_L3, f'In {FR["queda_cedo"]} of the {FR["construcao"]}, the index was already below 0.50 in 2020 or 2021.')
bloco(FO_L4, f'Using only 2019 as the “before” does not solve it: {FR["publicadas_que_somem_com_2019"]} of the {NV} constructions in the study would no longer show up.')
bloco(FO_L5, 'A new building does not imply any irregularity. The recent image used for the reading is Esri World Imagery and is not reproduced here.')
bloco(T_FTAB, f'The {FR["construcao"]} plots')
bloco(FO_FONTES, 'Detection: Copernicus Sentinel, modified data. 2019 photo: SIGeo Niterói. Boundary and neighbourhoods: IBGE, 2022 Census. Lagoons: Overture Maps, © OpenStreetMap contributors. Accessed 2 January 2027.')
_vis = {r["o_que_se_ve"]: r["what_is_visible"] for r in csv.DictReader(open(os.path.join(FDIR, "leitura_fora_do_mapa.csv"), encoding="utf-8-sig"), delimiter=";")}
for i in FC:
    texto(i["o_que_se_ve"], _vis[i["o_que_se_ve"]])
    _a = i["area_ha"].replace(",", ".")
    texto(f"{br(_a, 2)} ha", f"{_en(_a, 2)} ha")
for pt, en in (("O que se vê", "What is visible"), ("Construção no contorno", "Construction in the outline"), ("Sim", "Yes"), ("Só em parte", "Only partly"), ("Projeto QGIS dos terrenos", "QGIS project of the plots"), ("ZIP com mapa e camadas", "ZIP with map and layers"),
               (f"Lista das {FR['novas']} manchas", f"List of the {FR['novas']} patches"), ("CSV, com o índice de cada ano", "CSV, with the index for each year"),
               ("Mapa de Niterói com as construções do estudo e os terrenos que ficaram de fora", "Map of Niterói with the constructions in the study and the plots left out")):
    texto(pt, en)

_pag = {"titulo": "Where was there construction over vegetation in Niterói? · Amanda M. P. Rodrigues",
        "aviso": "Map sheets and downloadable files are in Portuguese.", "blocos": blocos, "textos": textos}
with open(os.path.join(REPO, "idioma", "estudo-sensoriamento.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("window.EN_PAGINA = " + json.dumps(_pag, ensure_ascii=False, indent=1) + ";\n")
