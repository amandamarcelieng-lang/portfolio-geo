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


def bloco(pt, en):
    assert pt in html, "trecho sumiu da pagina: " + pt[:80]
    blocos[_resumo(pt)] = en


def texto(pt, en):
    assert pt in html or pt in ("Manchas", "Diferença de NDVI", "Inverno de 2026"), pt
    textos[pt] = en


bloco('Onde a vegetação <em>caiu em Niterói</em> e o que vale conferir?', 'Where vegetation <em>dropped in Niterói</em> and what is worth checking?')
texto("Estudo de caso · Sensoriamento remoto · Geoprocessamento", "Case study · Remote sensing · GIS")
texto("Comparei imagens de satélite dos invernos de 2019 a 2026 para achar lugares em que a vegetação caiu e não voltou. As manchas foram separadas em três grupos, para decidir por onde começar a olhar.",
      "I compared satellite images from the winters of 2019 to 2026 to find places where vegetation dropped and did not come back. The patches were split into three groups, to decide where to look first.")
texto("Censo 2022", "2022 Census")
texto("manchas de 0,25 ha ou mais com queda persistente", "patches of 0.25 ha or more with persistent loss")
texto(f"é a soma delas, de {br(R['vegetada_antes_ha'], 0)} ha que tinham vegetação",
      f"is their total, out of {_en(R['vegetada_antes_ha'], 0)} ha that had vegetation")
texto(f"{br(R['manchas_ha'])} ha", f"{_en(R['manchas_ha'])} ha")
texto(f"para conferir primeiro, somando {br(HA[1])} ha", f"to check first, totalling {_en(HA[1])} ha")
texto(f"{R['em_todas_variacoes']} de {R['manchas']}", f"{R['em_todas_variacoes']} of {R['manchas']}")
texto("aparecem em todas as variações de corte e período testadas", "show up in every threshold and period variation tested")
texto("Imagem 2026", "2026 image")
texto("Manchas", "Patches")
texto("Diferença", "Difference")
texto("Diferença de NDVI", "NDVI difference")
texto("Inverno de 2019", "Winter 2019")
texto("Inverno de 2026", "Winter 2026")
texto("Arraste para comparar", "Drag to compare")
texto("O que comparar com 2019", "What to compare with 2019")
texto("Niterói vista pelo Sentinel-2 no inverno de 2019", "Niterói seen by Sentinel-2 in winter 2019")
texto("Camada comparada com a imagem de 2019", "Layer compared with the 2019 image")
for pt, en in (("Contorno das manchas", "Patch outline"), ("Conferir primeiro (numeradas)", "Check first (numbered)"), ("Conferir em imagem melhor", "Check on a better image"),
               ("Provável falso ou esperado", "Likely false or expected"), ("Proteção integral", "Strict protection"),
               ("Cursos d'água", "Waterways"), ("Queda de 0,20 ou mais", "Drop of 0.20 or more"),
               ("Queda de 0,10 a 0,20", "Drop of 0.10 to 0.20"), ("Pouca mudança", "Little change"),
               ("Ganho de mais de 0,10", "Gain above 0.10")):
    texto(pt, en)
bloco('Conferir <em>primeiro</em>', 'Check <em>first</em>')
texto("Entram aqui as manchas em que a mudança é clara nas imagens e que, além disso, tocam uma unidade de proteção integral, ou caíram de 2023 em diante, não se recuperaram e continuam aparecendo com um corte mais exigente. A frase em negrito descreve o que se vê. Em 10 metros dá para notar que algo mudou, mas não a causa: pode ser obra licenciada, poda, fogo ou pedreira.",
      "This group holds the patches where the change is clear in the images and that also either touch a strictly protected area, or dropped from 2023 onwards, have not recovered and still show up with a stricter threshold. The bold sentence describes what is visible. At 10 metres you can tell something changed, but not why: it may be licensed works, pruning, fire or quarrying.")
texto(f"As {g1_uc} primeiras tocam proteção integral. Em {g1_uc_voltando} delas o índice já volta a subir; ficaram no grupo por estarem em área protegida.",
      f"The first {g1_uc} touch a strictly protected area. In {g1_uc_voltando} of them the index is already rising again; they stay in the group because they are in protected land.")
bloco(f"<b>Por onde começar:</b> mancha 9, em Camboinhas. O NDVI foi de {br(m9['ndvi_2023'], 2)} em 2023 para {br(m9['ndvi_2026'], 2)} em 2026, o contorno toca um curso d'água e parte dela está em proteção integral.",
      f"<b>Where to start:</b> patch 9, in Camboinhas. NDVI went from {_en(m9['ndvi_2023'], 2)} in 2023 to {_en(m9['ndvi_2026'], 2)} in 2026, the outline touches a waterway and part of it is strictly protected.")
texto("As manchas 21, 29, 32 e 55 ficam na orla de Piratininga, onde a Prefeitura tem o projeto do Parque Orla de Piratininga. Parte das mudanças ali pode ser obra pública; os locais ainda não foram comparados com o projeto.",
      "Patches 21, 29, 32 and 55 are on the Piratininga lagoon shore, where the City Hall has the Piratininga Waterfront Park project. Some of the changes there may be public works; the locations have not yet been compared with the project.")
bloco("<b>Isto não é denúncia.</b> O satélite mostra que a vegetação mudou, não o motivo nem se havia autorização. Pode ser obra licenciada ou pública, poda, fogo ou erro da leitura. Aparecer dentro de proteção integral no mapa também não significa irregularidade, e nada aqui aponta responsável.",
      "<b>This is not an accusation.</b> The satellite shows that vegetation changed, not why or whether it was authorised. It may be licensed or public works, pruning, fire or a misreading. Falling inside a strictly protected area on the map does not mean anything irregular either, and nothing here points to anyone responsible.")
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
bloco('Os outros <em>dois grupos</em>', 'The other <em>two groups</em>')
texto("Continuam na lista, mas pedem outra conferência antes de uma ida a campo.", "They stay on the list, but need another check before a site visit.")
texto(TIT2, f"Check on a better image: {NG[2]} patches, {_en(HA[2])} ha")
texto(TIT3, f"Likely false or expected change: {NG[3]} patches, {_en(HA[3])} ha")
for pt, en in (("Nº", "No."), ("Bairro", "Neighbourhood"), ("Área", "Area"), ("Por que está aqui", "Why it is here"), ("Local", "Location"), ("mapa", "map")):
    texto(pt, en)
MOTIVOS = {"mudança esperada (pista de atletismo)": "expected change (running track)", "leitura visual duvidosa": "unclear in the image",
           "mudança sutil ou duvidosa na imagem": "subtle change in the image", "o índice já volta a subir": "index already rising again",
           "queda anterior a 2023": "drop before 2023", "some com corte mais exigente": "disappears with a stricter threshold"}
for m in G[2] + G[3]:
    texto(f"{br(m['area_ha'], 2)} ha", f"{_en(m['area_ha'], 2)} ha")
    texto(motivo(m), MOTIVOS[motivo(m)])
texto("Ver o local no mapa →", "See the place on the map →")
texto(f"A Prancha 02 e a camada Diferença mostram {br(R['dif_ha']['queda_020'], 0)} ha com queda de 0,20 ou mais porque contam todo pixel de terra, sem esses dois filtros.",
      f"Sheet 02 and the Difference layer show {_en(R['dif_ha']['queda_020'], 0)} ha with a drop of 0.20 or more because they count every land pixel, without these two filters.")
bloco('Bairros com <em>mais área</em>', 'Neighbourhoods with <em>the most area</em>')
texto("Hectares e número de manchas. Bairros do Censo 2022.", "Hectares and number of patches. Neighbourhoods from the 2022 Census.")
for _b, n, h in R["por_bairro"][:8]:
    texto(f"{br(h)} ha · {n}", f"{_en(h)} ha · {n}")
bloco('O resultado <em>muda</em> com o corte', 'The result <em>changes</em> with the threshold')
texto("O tamanho da queda que entra na conta é uma escolha, e ela pesa. Área de pixels que tinham vegetação antes e continuaram baixos em 2025 e em 2026, ainda sem descartar as manchas pequenas:",
      "How large a drop must be to count is a choice, and it matters. Area of pixels that had vegetation before and stayed low in 2025 and 2026, before small patches are discarded:")
bloco(f"queda de 0,15 ou mais: <b>{br(s['-0.15'])} ha</b>", f"drop of 0.15 or more: <b>{_en(s['-0.15'])} ha</b>")
bloco(f"queda de 0,20 ou mais (a usada aqui): <b>{br(s['-0.2'])} ha</b>", f"drop of 0.20 or more (used here): <b>{_en(s['-0.2'])} ha</b>")
bloco(f"queda de 0,25 ou mais: <b>{br(s['-0.25'])} ha</b>", f"drop of 0.25 or more: <b>{_en(s['-0.25'])} ha</b>")
texto(f"Mudando o corte, o período ou a vegetação mínima, o total de manchas vai de {min(var_n)} a {max(var_n)}, e {R['em_todas_variacoes']} das {R['manchas']} aparecem em todas as variações.",
      f"Changing the threshold, the period or the minimum vegetation, the total goes from {min(var_n)} to {max(var_n)} patches, and {R['em_todas_variacoes']} of the {R['manchas']} show up in every variation.")
texto("Por isso a lista serve para priorizar a conferência, não para dizer quanto Niterói desmatou.",
      "So the list helps to prioritise checks; it does not say how much Niterói has deforested.")
bloco('O estudo <em>em prancha</em>', 'The study <em>as map sheets</em>')
texto("Mapas em A3 feitos no QGIS. Toque para abrir o PDF.", "A3 maps made in QGIS. Tap to open the PDF.")
for pt, en in (("Onde conferir", "Where to check"), ("Quanto mudou", "How much changed"), ("Antes e depois do grupo 1", "Before and after, group 1")):
    n = {"Onde conferir": 1, "Quanto mudou": 2, "Antes e depois do grupo 1": 3}[pt]
    texto(f"Prancha 0{n} · {pt}", f"Sheet 0{n} · {en}")
    texto(f"Prancha 0{n}: {pt}", f"Sheet 0{n}: {en}")
    bloco(f"Prancha 0{n}<small>{pt}, PDF A3</small>", f"Sheet 0{n}<small>{en}, A3 PDF</small>")
texto("Arquivos", "Files")
bloco(f"Lista das manchas<small>Todas as {R['manchas']}, com grupo, CSV</small>", f"Patch list<small>All {R['manchas']}, with group, CSV</small>")
bloco("Projeto QGIS<small>Camadas e pranchas (.zip)</small>", "QGIS project<small>Layers and sheets (.zip)</small>")
bloco('Como foi feito e <em>até onde vale</em>', 'How it was done and <em>how far it holds</em>')
bloco(f"<b>Imagens.</b> Sentinel-2 L2A, de junho a setembro, {cenas_n} datas com pouca nuvem entre 2019 e 2026. De cada inverno entra a mediana dos pixels sem nuvem.",
      f"<b>Images.</b> Sentinel-2 L2A, June to September, {cenas_n} low-cloud dates between 2019 and 2026. Each winter is the median of the cloud-free pixels.")
bloco(f"<b>Antes e depois.</b> Antes é a mediana de 2019 a 2021. Depois é a de 2024 a 2026. Assim uma única data ruim não decide o resultado. Em {desde_2021} manchas a queda já aparece em 2021, ainda dentro do período anterior. Nelas a mediana dos três anos tende a ficar com o valor de 2019 ou 2020, então a comparação continua valendo.",
      f"<b>Before and after.</b> Before is the median of 2019 to 2021. After is 2024 to 2026. This way one bad date does not decide the result. In {desde_2021} patches the drop already shows in 2021, still inside the earlier period. There the three-year median tends to take the 2019 or 2020 value, so the comparison still holds.")
bloco("<b>O que entra.</b> Pixel com NDVI de 0,50 ou mais no antes, queda de 0,20 ou mais, e ainda pelo menos 0,15 abaixo em 2025 e em 2026. Manchas menores que 0,25 ha ficam de fora.",
      "<b>What counts.</b> A pixel with NDVI of 0.50 or more before, a drop of 0.20 or more, and still at least 0.15 lower in both 2025 and 2026. Patches under 0.25 ha are left out.")
bloco(f"<b>Três grupos.</b> As {R['manchas']} foram comparadas nas imagens de 2019 e 2026: {leit['clara']} com mudança clara, {leit['sutil']} sutil, {leit['duvidosa']} duvidosa e {leit['esperada']} esperada. Essa leitura está na coluna leitura_visual do CSV. \"Corte mais exigente\" quer dizer aparecer também com queda de 0,25, com NDVI anterior de 0,60 e sem o ano de 2021 no período anterior. {fora_uc} manchas ficam inteiramente fora da proteção integral.",
      f"<b>Three groups.</b> All {R['manchas']} were compared on the 2019 and 2026 images: {leit['clara']} with a clear change, {leit['sutil']} subtle, {leit['duvidosa']} unclear and {leit['esperada']} expected. This reading is in the leitura_visual column of the CSV. A \"stricter threshold\" means the patch also shows up with a 0.25 drop, with a prior NDVI of 0.60 and without 2021 in the earlier period. {fora_uc} patches are entirely outside strict protection.")
bloco("<b>Validação.</b> Ainda não houve conferência com imagem de alta resolução nem visita a campo, então não sei quantas das manchas se confirmam.",
      "<b>Validation.</b> There has been no check against high-resolution imagery and no site visit yet, so I do not know how many of the patches hold up.")
bloco("<b>O que não entra.</b> Causa, legalidade e licença não foram avaliadas, e não houve visita a campo. Relevo e sombra de inverno podem criar falso alarme.",
      "<b>What is not covered.</b> Cause, legality and permits were not assessed, and there was no site visit. Terrain and winter shadow can raise false alarms.")
_ref = _re.search(r"<li>(<b>Referências\.</b>.*?)</li>", html, _re.S).group(1)
bloco(_ref, "<b>References.</b> Boundary, neighbouring cities and neighbourhoods from IBGE (2022 Census). Protected areas from SIGeo Niterói and INEA. Waterways from the City Hall’s Map 6 (2019); the distance is measured on plan and does not indicate impact. Water masked with ESA WorldCover 2021 and lagoons from Overture Maps, © OpenStreetMap contributors. Images: Copernicus Sentinel, modified data, via Earth Search on AWS. Accessed on 1 January 2027.")
# a linha de links só tem pontuação solta entre os elementos: traduz cada texto separadamente
for pt, en in (("Links das fontes.", "Source links."), ("Malhas territoriais (IBGE)", "Territorial boundaries (IBGE)"),
               ("SIGeo (Prefeitura de Niterói)", "SIGeo (Niterói City Hall)"),
               ("Parque Estadual da Serra da Tiririca (INEA)", "Serra da Tiririca State Park (INEA)"),
               ("Mapa 6 (Prefeitura de Niterói)", "Map 6 (Niterói City Hall)"),
               ("Parque Orla de Piratininga (Prefeitura de Niterói)", "Piratininga Waterfront Park (Niterói City Hall)")):
    texto(pt, en)
texto("Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia", "Author: Amanda M. P. Rodrigues — Engineering student")
texto("Exercício acadêmico, sem responsabilidade técnica. A lista indica onde olhar primeiro e não acusa ninguém.",
      "Academic exercise, without technical liability. The list shows where to look first and accuses no one.")
texto("Fechar", "Close")
texto("Imagem ampliada", "Enlarged image")

_pag = {"titulo": "Where vegetation dropped in Niterói and what is worth checking? · Amanda M. P. Rodrigues",
        "aviso": "Map sheets and downloadable files are in Portuguese.", "blocos": blocos, "textos": textos}
with open(os.path.join(REPO, "idioma", "estudo-sensoriamento.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("window.EN_PAGINA = " + json.dumps(_pag, ensure_ascii=False, indent=1) + ";\n")
