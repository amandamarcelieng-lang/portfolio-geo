"""Gera estudo-parcelamento.html a partir dos JSON do parcelamento e da drenagem. Uso: python gerar_pagina_parcelamento.py (na raiz do repositório)"""
import json, re, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
r = json.load(open(R / "estudos/parcelamento-gleba/parcelamento-gleba.json")); d = json.load(open(R / "estudos/parcelamento-gleba/drenagem-gleba.json"))
EX = json.load(open(R / "estudos/parcelamento-gleba/exutorio-inundacao.json"))
g, q, l, tp = r["gleba"], r["quadro_areas"], r["lotes"], r["topografia_triagem"]; dq, dv, pr, dt = d["quantitativos"], d["verificacao"], d["premissas"], d["terreno"]
f = lambda v, n=0: f"{v:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
src = open(R / "estudo-coletor.html").read()
head = src[:src.index("<body")]
sub = lambda pat, new, s: re.sub(pat, lambda m: new, s, flags=re.S)
head = sub(r"<title>.*?</title>", "<title>Parcelamento e drenagem de uma gleba · Amanda M. Rodrigues</title>", head)
head = sub(r'<meta name="description" content="[^"]*">', "<meta name=\"description\" content=\"Pré-dimensionamento de parcelamento e drenagem pluvial de uma gleba hipotética em Niterói: poligonal, lotes, galerias pelo método racional e desenho em CAD (DXF). Estudo de triagem.\">", head)
head = sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Parcelamento e drenagem de uma gleba">', head)
head = sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="Poligonal, lotes, drenagem pluvial e CAD. Estudo de triagem, gleba hipotética.">', head)
head = head.replace("estudo-coletor.html", "estudo-parcelamento.html").replace("img/prancha-coletor.jpg", "img/parcelamento-prancha.jpg")
head = sub(r'<script type="importmap">.*?</script>\n', "", head)
nav = src[src.index("<body"):src.index("<main")]
nav = sub(r'<nav class="menu">.*?</nav>', '<nav class="menu"><a href="#planta">Planta</a><a href="#areas">Áreas</a><a href="#drenagem">Drenagem</a><a href="#arquivos">Arquivos</a></nav>', nav)
rows = "".join(f'<div class="es-r"><span>{a}</span><span>{b}</span><span>{c}</span></div>' for a, b, c in [(f"Lotes ({l['n']})", f(q["lotes_m2"]) + " m²", f(q["lotes_pct"], 1) + "%"), ("Ruas de 12 m", f(q["vias_m2"]) + " m²", f(q["vias_pct"], 1) + "%"), ("Faixa de 30 m do curso d'água (APP)", f(q["app_m2"]) + " m²", f(q["app_pct"], 1) + "%"), ("Área verde e de lazer", f(q["verde_m2"]) + " m²", f(q["verde_pct"], 1) + "%"), ("Sobras e remanescentes", f(q["remanescente_m2"]) + " m²", f(q["remanescente_pct"], 1) + "%")])
lados = "".join(f'<div class="es-r"><span>{x["de"]} → {x["ate"]}</span><span>{x["az_dms"]}</span><span>{f(x["L"], 2)} m</span></div>' for x in g["lados"])
dnl = ", ".join(f"DN {k}: {f(v)} m" for k, v in sorted(dq["por_DN_m"].items(), key=lambda kv: int(kv[0])))
main = f'''<main class="es-wrap es-wide">
  <p class="kicker">Pré-projeto · CAD · Agrimensura e saneamento</p>
  <h1 class="dh">Parcelamento e drenagem de uma <em>gleba</em></h1>
  <p class="lead">Pré-dimensionamento em escala de triagem de uma gleba hipotética em Niterói: poligonal com azimutes e área, faixa de proteção do curso d'água, arruamento, {l["n"]} lotes e drenagem pluvial pelo método racional, com desenho em CAD por camadas. É um projeto separado do estudo do coletor-tronco.</p>
  <div class="actions es-top"><a class="btn" href="estudos/parcelamento-gleba/parcelamento-gleba.pdf" target="_blank" rel="noopener">Prancha do parcelamento (PDF)</a><a class="btn btn-ghost" href="estudos/parcelamento-gleba/drenagem-gleba.pdf" target="_blank" rel="noopener">Prancha da drenagem (PDF)</a><a class="btn btn-ghost" href="estudos/parcelamento-gleba/drenagem-gleba.dxf" download>Desenho CAD (DXF)</a></div>
  <p class="es-flag">Exercício de portfólio: gleba hipotética, dados reais. Sem responsabilidade técnica.</p>
  <section class="es-sec es-nivel"><h2>Nível deste estudo</h2><p><b>Estudo de viabilidade, de triagem.</b> O limite da gleba é ilustrativo e não corresponde a um imóvel real; não verifiquei zoneamento, unidade de conservação, risco de inundação nem propriedade. Não há levantamento topográfico: o relevo vem de um modelo de 30 m (declividade média de {f(tp["declividade_media_pct"], 1)}%, cotas de {f(tp["cota_min_m"], 1)} a {f(tp["cota_max_m"], 1)} m). A chuva de projeto usa a equação IDF oficial de Niterói (SGB/CPRM, 2013).</p></section>
  <span id="planta"></span>
  <a class="es-fig" href="estudos/parcelamento-gleba/parcelamento-gleba.pdf" target="_blank" rel="noopener" aria-label="Abrir a prancha em PDF"><img src="img/parcelamento-prancha-hd.jpg" width="3308" height="2338" alt="Prancha A3: planta do parcelamento com poligonal, lotes, ruas, área verde e faixa de proteção do curso d'água, tabela da poligonal e quadro de áreas"><span>Abrir a prancha 01/02 em PDF (A3)</span></a>
  <section class="es-sec"><h2>O que foi feito no parcelamento</h2><ul class="es-read">
    <li><b>Escolha do terreno.</b> Procurei uma área sem edificações nem ruas, perto de um curso d'água e com declividade baixa no modelo de 30 m. Duas tentativas foram descartadas: a primeira caiu numa encosta de cerca de 40% e a segunda numa várzea de cota 0,5 a 3 m, onde o fundo das galerias ficava abaixo do nível do mar e a drenagem por gravidade não fechava. A gleba atual está em terreno de cota 10 a 16 m.</li>
    <li><b>Poligonal.</b> 7 vértices em coordenadas UTM (SIRGAS 2000), com azimute e distância de cada lado. A área de {f(g["area_m2"], 2)} m² ({f(g["area_ha"], 4)} ha) foi conferida por duas fórmulas (Gauss e geometria), com diferença menor que 1 cm².</li>
    <li><b>Faixa do curso d'água.</b> Faixa de 30 m do eixo (Código Florestal), em triagem: ocupa só {f(q["app_m2"])} m² ({f(q["app_pct"], 1)}%) e fica sem lotes. A definição vale pela regra do município e do INEA.</li>
    <li><b>Arruamento e lotes.</b> Ruas de 12 m e quadras de até 100 m, sobre uma grade girada para acompanhar a gleba. {l["n"]} lotes de {f(l["area_min_m2"])} a {f(l["area_max_m2"])} m² (média de {f(l["area_media_m2"])} m²) e uma quadra de área verde. Os parâmetros precisam ser conferidos na lei de parcelamento do município.</li></ul></section>
  <section class="es-sec" id="areas"><h2>Quadro de áreas</h2><div class="es-tab" role="table" aria-label="Quadro de áreas">
    <div class="es-r es-h"><span>Uso</span><span>Área</span><span>Parte da gleba</span></div>{rows}
    <div class="es-r"><span><b>Total da gleba</b></span><span><b>{f(g["area_m2"])} m²</b></span><span><b>100%</b></span></div></div></section>
  <section class="es-sec"><h2>Poligonal</h2><div class="es-tab" role="table" aria-label="Poligonal"><div class="es-r es-h"><span>Lado</span><span>Azimute</span><span>Distância</span></div>{lados}</div><p>Coordenadas dos vértices e minuta do memorial descritivo nos arquivos abaixo.</p></section>
  <span id="drenagem"></span>
  <a class="es-fig" href="estudos/parcelamento-gleba/drenagem-gleba.pdf" target="_blank" rel="noopener" aria-label="Abrir a prancha da drenagem em PDF"><img src="img/drenagem-prancha-hd.jpg" width="3308" height="2338" alt="Prancha A3 da drenagem pluvial: galerias por diâmetro sobre o parcelamento, tabela dos trechos, quantitativos e alertas" loading="lazy" decoding="async"><span>Abrir a prancha 02/02 em PDF (A3)</span></a>
  <section class="es-sec"><h2>Drenagem pluvial</h2>
    <ul class="es-read">
    <li><b>Método.</b> Racional: Q = C · i · A / 360, com chuva de 10 anos e tempo de entrada de 10 min ({f(pr["i_10min_mmh"])} mm/h pela equação IDF oficial de Niterói, SGB/CPRM, 2013, estação Horto Florestal). O coeficiente de escoamento médio sai da mistura de lotes (0,60), ruas (0,90) e áreas verdes (0,20).</li>
    <li><b>Rede.</b> {len(d["galerias"])} galerias nas ruas longitudinais, correndo para o curso d'água, com {f(dq["extensao_total_m"])} m ({dnl}), cerca de {dq["pv_aprox"]} poços de visita e {dq["bocas_de_lobo_aprox"]} bocas de lobo. Vazão máxima de {f(dv["vazao_maxima_Ls"])} L/s.</li>
    <li><b>Verificação.</b> Manning (n = 0,013), com a declividade de cada galeria igual à do terreno no modelo de 30 m (entre 0,5% e 4%). Os {dv["n_trechos"]} trechos atendem a velocidade entre 0,75 e 5 m/s e lâmina de até 85% do diâmetro.</li></ul>
    <div class="es-two"><article class="es-alt a"><span>O que este resultado sinaliza</span><p>O terreno cai para o curso d'água, com relevo de {f(dt["relevo_m"], 1)} m na gleba. {EX["leitura"]}</p></p></article>
    <article class="es-alt b"><span>O que falta</span><p>Levantamento topográfico de campo, greide das ruas, sarjetas e bocas de lobo dimensionadas, verificação de remanso e estudo de inundação. As áreas contribuintes cobrem cerca de 91% da gleba (o resto fica nas bordas).</p></article></div></section>
  <section class="es-sec"><h2>Desenho em CAD</h2><p>O DXF reúne parcelamento e drenagem em 19 camadas (limite, vértices, azimutes e distâncias, faixa de proteção, hidrografia, ruas, lotes numerados, área verde, galerias por diâmetro, poços de visita, exutórios e carimbo) e foi verificado sem erros. Abre no AutoCAD.</p>
  <a class="pj-img rd-img" href="img/drenagem-cad-hd.jpg" target="_blank" rel="noopener"><img src="img/drenagem-cad-hd.jpg" width="3200" height="3100" alt="Desenho CAD do parcelamento com as galerias de drenagem, poços de visita e exutórios" loading="lazy" decoding="async"></a></section>
  <section class="es-sec es-lim"><h2>O que este estudo ainda não faz</h2><ul>
    <li><b>Não é um terreno real.</b> Falta levantamento de campo, confrontantes, matrícula e responsável técnico.</li>
    <li><b>Sem topografia de campo.</b> Sem curvas de nível não há greide das ruas, movimento de terra nem drenagem de projeto.</li>
    <li><b>Parâmetros só estimados.</b> Lote mínimo, percentual de áreas públicas, largura das vias, tempo de retorno e coeficientes de escoamento dependem da lei e do manual do município.</li>
    <li><b>Sem água e esgoto.</b> As outras redes ficam para um próximo passo.</li></ul></section>
  <section class="es-sec" id="arquivos"><h2>Arquivos</h2><div class="es-dl">
    <a href="estudos/parcelamento-gleba/parcelamento-gleba.pdf" target="_blank" rel="noopener"><b>Prancha 01/02 em PDF</b><span>parcelamento, A3</span></a>
    <a href="estudos/parcelamento-gleba/drenagem-gleba.pdf" target="_blank" rel="noopener"><b>Prancha 02/02 em PDF</b><span>drenagem, A3</span></a>
    <a href="estudos/parcelamento-gleba/drenagem-gleba.dxf" download><b>Desenho CAD completo (DXF)</b><span>19 camadas, AutoCAD</span></a>
    <a href="estudos/parcelamento-gleba/parcelamento-gleba.dxf" download><b>CAD só do parcelamento</b><span>13 camadas</span></a>
    <a href="estudos/parcelamento-gleba/memorial-descritivo.txt" download><b>Memorial descritivo</b><span>minuta, texto</span></a>
    <a href="estudos/parcelamento-gleba/parcelamento-gleba.json" download><b>Resultados do parcelamento</b><span>coordenadas, áreas, lotes</span></a>
    <a href="estudos/parcelamento-gleba/drenagem-gleba.json" download><b>Resultados da drenagem</b><span>trechos, vazões, diâmetros</span></a>
    <a href="geoprocessamento/parcelamento_gleba.py"><b>Script do parcelamento</b><span>Python</span></a>
    <a href="geoprocessamento/drenagem_gleba.py"><b>Script da drenagem</b><span>Python</span></a></div></section>
</main>
<script src="site.js?v=lp6"></script>
</body>
</html>
'''
open(R / "estudo-parcelamento.html", "w").write(head + nav + main)
h = open(R / "index.html").read()
h = re.sub(r'<a class="dz-card" href="estudo-parcelamento.html">.*?</a>\n', lambda m: '<a class="dz-card" href="estudo-parcelamento.html"><span class="dz-img"><img src="img/parcelamento-prancha.jpg" alt="Prancha do pré-dimensionamento de parcelamento e drenagem de uma gleba" width="1400" height="990" loading="lazy" decoding="async"></span><span class="dz-tx"><small>Pré-projeto · CAD · Agrimensura</small><b>Parcelamento e drenagem de uma gleba</b><span>Poligonal com azimutes, lotes, faixa de proteção e drenagem pluvial pelo método racional, com desenho em CAD. Gleba hipotética, nível de triagem.</span></span></a>\n', h, flags=re.S)
open(R / "index.html", "w").write(h)
print("ok")
