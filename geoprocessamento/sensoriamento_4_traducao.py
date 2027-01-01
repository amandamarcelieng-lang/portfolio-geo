# Tradução para o inglês, no formato do idioma.js. É executado pelo sensoriamento_4_pagina.py
# (usa html, R, M, TOP, OBS, br, s, fora_uc, cenas_n, REPO). "blocos" troca o HTML de um elemento inteiro.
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


bloco('Onde Niterói <em>perdeu vegetação</em> e o que vale vistoriar?', 'Where Niterói <em>lost vegetation</em> and what is worth inspecting?')
texto("Estudo de caso · Sensoriamento remoto · Geoprocessamento", "Case study · Remote sensing · GIS")
texto("Comparei imagens de satélite dos invernos de 2019 a 2026 para achar lugares em que a vegetação caiu e não voltou. O resultado é uma lista por tamanho, para decidir por onde começar a olhar.",
      "I compared satellite images from the winters of 2019 to 2026 to find places where vegetation dropped and did not come back. The result is a list ordered by size, to decide where to look first.")
texto("Censo 2022", "2022 Census")
texto("manchas de 0,25 ha ou mais com queda persistente", "patches of 0.25 ha or more with persistent loss")
texto(f"é a soma delas, de {br(R['vegetada_antes_ha'], 0)} ha que tinham vegetação",
      f"is their total, out of {_en(R['vegetada_antes_ha'], 0)} ha that had vegetation")
texto(f"{br(R['manchas_ha'])} ha", f"{_en(R['manchas_ha'])} ha")
texto(f"{br(R['top10_ha'])} ha", f"{_en(R['top10_ha'])} ha")
texto("estão nas 10 maiores", "are in the 10 largest")
texto(f"{fora_uc} de {R['manchas']}", f"{fora_uc} of {R['manchas']}")
texto("ficam inteiramente fora das unidades de proteção integral", "are entirely outside strictly protected areas")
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
for pt, en in (("Contorno das manchas", "Patch outline"), ("Queda persistente", "Persistent loss"),
               ("Número das 10 maiores", "Rank of the 10 largest"), ("Proteção integral", "Strict protection"),
               ("Cursos d'água", "Waterways"), ("Queda de 0,20 ou mais", "Drop of 0.20 or more"),
               ("Queda de 0,10 a 0,20", "Drop of 0.10 to 0.20"), ("Pouca mudança", "Little change"),
               ("Ganho de mais de 0,10", "Gain above 0.10")):
    texto(pt, en)
bloco('As 10 maiores, <em>uma a uma</em>', 'The 10 largest, <em>one by one</em>')
texto("A frase em negrito descreve o que aparece ao comparar as duas imagens. Em 10 metros dá para notar que algo mudou, mas não a causa. Pode ser obra licenciada, poda, fogo, pedreira ou sombra. Só a vistoria ou uma imagem de alta resolução responde.",
      "The bold sentence describes what shows when the two images are compared. At 10 metres you can tell something changed, but not why. It may be licensed works, pruning, fire, quarrying or shadow. Only a site visit or a high-resolution image can answer.")
bloco("<b>Por onde começar:</b> manchas 3, 8 e 9. Nelas a vegetação virou solo exposto ou ocupação, e o contorno toca um curso d'água do mapa.",
      "<b>Where to start:</b> patches 3, 8 and 9. There vegetation became bare soil or occupation, and the outline touches a waterway on the map.")
for m in TOP:
    i = int(m["id"])
    texto(f"{br(m['area_ha'], 2)} ha", f"{_en(m['area_ha'], 2)} ha")
    texto(OBS[str(i)][0], OBS[str(i)][1])
    pct = float(m["uc_integral_pct"])
    uc_pt, uc_en = ("Sim", "Yes") if pct > 50 else (("Em parte", "Partly") if pct > 0 else ("Não", "No"))
    bloco(f"NDVI {br(m['ndvi_antes'], 2)} → {br(m['ndvi_depois'], 2)}<br>Queda visível no índice desde {m['ano_queda']}<br>Em UC de proteção integral: {uc_pt}<br>Curso d'água mais próximo: {br(m['dist_curso_m'], 0)} m",
          f"NDVI {_en(m['ndvi_antes'], 2)} → {_en(m['ndvi_depois'], 2)}<br>Drop visible in the index since {m['ano_queda']}<br>Inside a strictly protected area: {uc_en}<br>Nearest waterway: {_en(m['dist_curso_m'], 0)} m")
    for ano in (2019, 2026):
        texto(f"Mancha {i} no inverno de {ano}", f"Patch {i} in winter {ano}")
texto("Ver o local no mapa →", "See the place on the map →")
texto(f"Só estas {len(TOP)} passaram por conferência visual. As outras {sem_conferir} ainda não foram olhadas uma a uma.",
      f"Only these {len(TOP)} were checked by eye. The other {sem_conferir} have not been reviewed one by one yet.")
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
texto("Por isso a lista serve para priorizar a vistoria, não para dizer quanto Niterói desmatou.",
      "So the list helps to prioritise inspections; it does not say how much Niterói has deforested.")
bloco('O estudo <em>em prancha</em>', 'The study <em>as map sheets</em>')
texto("Mapas em A3 feitos no QGIS. Toque para abrir o PDF.", "A3 maps made in QGIS. Tap to open the PDF.")
for pt, en in (("Onde vistoriar", "Where to inspect"), ("Quanto mudou", "How much changed"), ("Antes e depois das 10", "Before and after, top 10")):
    n = {"Onde vistoriar": 1, "Quanto mudou": 2, "Antes e depois das 10": 3}[pt]
    texto(f"Prancha 0{n} · {pt}", f"Sheet 0{n} · {en}")
    texto(f"Prancha 0{n}: {pt}", f"Sheet 0{n}: {en}")
    bloco(f"Prancha 0{n}<small>{pt}, PDF A3</small>", f"Sheet 0{n}<small>{en}, A3 PDF</small>")
texto("Arquivos", "Files")
bloco(f"Lista das manchas<small>Todas as {R['manchas']}, CSV</small>", f"Patch list<small>All {R['manchas']}, CSV</small>")
bloco("Projeto QGIS<small>Camadas e pranchas (.zip)</small>", "QGIS project<small>Layers and sheets (.zip)</small>")
bloco('Como foi feito e <em>até onde vale</em>', 'How it was done and <em>how far it holds</em>')
bloco(f"<b>Imagens.</b> Sentinel-2 L2A, de junho a setembro, {cenas_n} datas com pouca nuvem entre 2019 e 2026. De cada inverno entra a mediana dos pixels sem nuvem.",
      f"<b>Images.</b> Sentinel-2 L2A, June to September, {cenas_n} low-cloud dates between 2019 and 2026. Each winter is the median of the cloud-free pixels.")
bloco(f"<b>Antes e depois.</b> Antes é a mediana de 2019 a 2021. Depois é a de 2024 a 2026. Assim uma única data ruim não decide o resultado. Em {desde_2021} manchas a queda já aparece em 2021, ainda dentro do período anterior. Nelas a mediana dos três anos tende a ficar com o valor de 2019 ou 2020, então a comparação continua valendo.",
      f"<b>Before and after.</b> Before is the median of 2019 to 2021. After is 2024 to 2026. This way one bad date does not decide the result. In {desde_2021} patches the drop already shows in 2021, still inside the earlier period. There the three-year median tends to take the 2019 or 2020 value, so the comparison still holds.")
bloco("<b>O que entra.</b> Pixel com NDVI de 0,50 ou mais no antes, queda de 0,20 ou mais, e ainda pelo menos 0,15 abaixo em 2025 e em 2026. Manchas menores que 0,25 ha ficam de fora.",
      "<b>What counts.</b> A pixel with NDVI of 0.50 or more before, a drop of 0.20 or more, and still at least 0.15 lower in both 2025 and 2026. Patches under 0.25 ha are left out.")
bloco("<b>O que não entra.</b> Causa, legalidade e licença não foram avaliadas, e não houve visita a campo. Relevo e sombra de inverno podem criar falso alarme.",
      "<b>What is not covered.</b> Cause, legality and permits were not assessed, and there was no site visit. Terrain and winter shadow can raise false alarms.")
_ref = _re.search(r"<li>(<b>Referências\.</b>.*?)</li>", html, _re.S).group(1)
bloco(_ref, "<b>References.</b> Boundary, neighbouring cities and neighbourhoods from IBGE (2022 Census). Protected areas from SIGeo Niterói and INEA. Waterways from the City Hall’s Map 6 (2019); the distance is measured on plan and does not indicate impact. Water masked with ESA WorldCover 2021 and lagoons from Overture Maps, © OpenStreetMap contributors. Images: Copernicus Sentinel, modified data, via Earth Search on AWS. Accessed on 1 January 2027.")
# a linha de links só tem pontuação solta entre os elementos: traduz cada texto separadamente
for pt, en in (("Links das fontes.", "Source links."), ("Malhas territoriais (IBGE)", "Territorial boundaries (IBGE)"),
               ("SIGeo (Prefeitura de Niterói)", "SIGeo (Niterói City Hall)"),
               ("Parque Estadual da Serra da Tiririca (INEA)", "Serra da Tiririca State Park (INEA)"),
               ("Mapa 6 (Prefeitura de Niterói)", "Map 6 (Niterói City Hall)")):
    texto(pt, en)
texto("Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia", "Author: Amanda M. P. Rodrigues — Engineering student")
texto("Exercício acadêmico, sem responsabilidade técnica. A lista indica onde olhar primeiro e não acusa ninguém.",
      "Academic exercise, without technical liability. The list shows where to look first and accuses no one.")
texto("Fechar", "Close")
texto("Imagem ampliada", "Enlarged image")

_pag = {"titulo": "Where Niterói lost vegetation and what is worth inspecting? · Amanda M. P. Rodrigues",
        "aviso": "Map sheets and downloadable files are in Portuguese.", "blocos": blocos, "textos": textos}
with open(os.path.join(REPO, "idioma", "estudo-sensoriamento.js"), "w", encoding="utf-8", newline="\n") as f:
    f.write("window.EN_PAGINA = " + json.dumps(_pag, ensure_ascii=False, indent=1) + ";\n")
