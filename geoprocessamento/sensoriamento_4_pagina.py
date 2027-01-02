# Passo 4: monta a página do estudo e o ZIP do projeto a partir dos resultados (nenhum número é digitado à mão).
import csv, json, os, zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EST = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi")
QDIR = os.path.join(EST, "qgis")
DADOS = os.path.join(QDIR, "dados")
R = json.load(open(os.path.join(DADOS, "resumo.json"), encoding="utf-8"))
# o CSV usa vírgula decimal (Excel em português); aqui volta a ponto para calcular
M = [{k: v if k == "bairro" else v.replace(",", ".") for k, v in r.items()}
     for r in csv.DictReader(open(os.path.join(DADOS, "manchas.csv"), encoding="utf-8-sig"), delimiter=";")]
# observações da conferência visual, uma por mancha confirmada: [PT, EN]
OBS = json.load(open(os.path.join(DADOS, "conferencia_visual.json"), encoding="utf-8"))
REL = "estudos/sensoriamento-remoto-niteroi"
V = "?v=18"


def br(v, c=1):
    return f"{float(v):,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---- ZIP do projeto: só o que o .qgz usa, mais as tabelas ----
ZIP = os.path.join(EST, "AmandaRodrigues_SR_ProjetoQGIS.zip")
USADOS = ["referencia.gpkg", "manchas.gpkg", "manchas.csv", "resumo.json", "rgb_2019.tif", "rgb_2026.tif",
          "diferenca_ndvi.tif", "ndvi_antes_2019_2021.tif", "ndvi_depois_2024_2026.tif", "localizacao.gpkg", "leitura_visual.csv", "contexto.gpkg"]
LEIA = ("Projeto QGIS 3.44 do estudo de sensoriamento remoto em Niterói.\n"
        "Abra sensoriamento_remoto_niteroi.qgz. Os caminhos são relativos: mantenha a pasta dados junto.\n"
        "manchas.csv usa ponto e vírgula entre colunas e vírgula decimal. Amanda M. P. Rodrigues, estudante de Engenharia. Exercício acadêmico.\n"
        "contexto.gpkg: vegetação nativa (MapBiomas Coleção 11, 2019, CC BY 4.0; INEA) e contornos de obras (© OpenStreetMap contributors, ODbL; "
        "pista da UFF traçada sobre Esri World Imagery).\n"
        "leitura_visual.csv: conferência de cada mancha em imagem de alta resolução (grupos 1 e 2 = construções confirmadas; grupo 3 = sem construção visível, fora dos mapas e totais).\n")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(QDIR, "sensoriamento_remoto_niteroi.qgz"), "sensoriamento_remoto_niteroi.qgz")
    for n in USADOS:
        z.write(os.path.join(DADOS, n), "dados/" + n)
    z.writestr("LEIA-ME.txt", LEIA)

cenas_n = sum(len(v) for v in R["cenas"].values())
# conferência em alta resolução: o que se vê em cada mancha
VE = {r["id"]: r["o_que_se_ve"] for r in csv.DictReader(open(os.path.join(DADOS, "leitura_visual.csv"), encoding="utf-8-sig"), delimiter=";")}
CONSTR = sum(v == "construção confirmada" for v in VE.values())
SOLO = [int(i) for i, v in VE.items() if v == "solo exposto ou pátio, sem construção clara"]
SECA = [int(i) for i, v in VE.items() if v == "vegetação seca, morta ou roçada"]
SINT = sum(v == "gramado trocado por grama sintética" for v in VE.values())
assert CONSTR + len(SOLO) + len(SECA) + SINT == R["manchas"]
# totais apenas das construções confirmadas (grupos 1 e 2)
VAL = [m for m in M if m["grupo"] != "3"]
NV, HV = R["validas"]["manchas"], R["validas"]["ha"]
assert NV == CONSTR
# "fora" é quem não toca nenhuma unidade; manchas parcialmente dentro não entram
fora_uc = sum(float(m["uc_integral_pct"]) == 0 for m in VAL)
desde_2021 = sum(int(m["ano_queda"]) <= 2021 for m in VAL)
G = {g: [m for m in M if int(m["grupo"]) == g] for g in (1, 2, 3)}
G[1].sort(key=lambda m: int(m["id"]))
NG = {g: len(G[g]) for g in G}
HA = {g: R["grupos"][str(g)]["ha"] for g in G}
var_n = [v["manchas"] for v in R["variacoes"].values()]
g1_uc = sum(float(m["uc_integral_pct"]) > 0 for m in G[1])
m9 = next(m for m in M if m["id"] == "9")
assert m9["grupo"] == "1", "revisar o exemplo de leitura"


def motivo(m):
    if m["voltando"] == "sim":
        return "o índice já volta a subir"
    return "some com corte mais exigente"


# ---- piloto de inventário em um bairro (dados do passo 5) ----
PDIR = os.path.join(EST, "piloto")
PIL = list(csv.DictReader(open(os.path.join(PDIR, "piloto_sao_domingos.csv"), encoding="utf-8-sig"), delimiter=";"))
PR5 = json.load(open(os.path.join(PDIR, "resumo_piloto.json"), encoding="utf-8"))
novas = [i for i in PIL if i["situacao"] == "nova"]
pequenas = sum(int(i["area_m2"]) < 2500 for i in novas)
na_mancha = sum(i["mancha_do_estudo"] != "nenhuma" for i in novas)
maior = max(novas, key=lambda i: int(i["area_m2"]))
leves = sum(i["situacao"] == "estrutura leve" for i in PIL)
obras = sum(i["situacao"] == "obra sem telhado" for i in PIL)
duvidas = sum(i["situacao"] == "dúvida" for i in PIL)
desenhados = sum(i["contorno"] != "Overture" for i in PIL)
area_novas = round(sum(int(i["area_m2"]) for i in novas), -2)


def inteiro(v):
    return br(v, 0)


T_PIL = 'E se contar <em>toda construção?</em>'
PIL_1 = (f'O estudo acima só procura onde sumiu vegetação, em manchas de pelo menos 0,25 ha. Para ver o que falta para um inventário de construções, '
         f'fiz um teste em um bairro inteiro, São Domingos, com {inteiro(PR5["area_ha"])} ha: a IA comparou a foto aérea de 2019 da Prefeitura com uma imagem recente em alta resolução, e eu conferi as {len(PIL)} marcações.')
PIL_2 = (f'<b>{len(novas)} construções novas</b>, com cerca de {inteiro(area_novas)} m² de telhado. Também apareceram {leves} estrutura leve, '
         f'{obras} obras sem telhado e {duvidas} casos de dúvida.')
PIL_F1 = 'A foto aérea de 2019, com o que mudou desde então marcado.'
PIL_F2 = 'Os mesmos contornos no Sentinel-2 de 2026. Com 10 m por pixel, a maioria quase não aparece.'
T_MOSTRA = 'O que o teste mostra'
PIL_M1 = (f'Das {len(novas)} construções novas, {pequenas} são menores que 0,25 ha, o mínimo do estudo principal, e só {na_mancha} tocam uma de suas manchas. '
          f'A maior, com cerca de {inteiro(round(int(maior["area_m2"]), -2))} m², foi erguida sobretudo onde já havia pouca vegetação.')
PIL_M2 = (f'Comparar contornos de mapas não basta. Dos contornos atuais saíram {PR5["candidatas"]} candidatas a construção nova, e só '
          f'{PR5["candidatas_em_construcao_nova"]} caíram mesmo em construção nova.')
PIL_M3 = (f'A base de contornos atuais usada tem menos prédios no bairro ({inteiro(PR5["predios_overture"])}) do que a da Prefeitura em 2019 '
          f'({inteiro(PR5["predios_2019_sigeo"])}). Sozinha, ela não serve para dizer o que existe hoje.')
PIL_M4 = 'Foi preciso olhar o bairro inteiro: parte do que mudou não estava em nenhum contorno.'
T_LIM = 'Até onde vale'
PIL_L1 = 'É um teste em um bairro só. Os números não valem para a cidade.'
PIL_L2 = 'Não entraram ampliações, andares a mais nem construções com menos de uns 50 m².'
PIL_L3 = f'{desenhados} contornos foram desenhados à mão sobre a imagem e são aproximados.'
PIL_L4 = 'Conferi depois de ver a leitura da IA, então não foi uma conferência às cegas.'
PIL_L5 = 'A imagem recente usada na comparação é da Esri World Imagery e não é reproduzida aqui. Construção nova não indica irregularidade.'
SOBRE = {"nova": "Construção nova", "estrutura leve": "Estrutura leve", "obra sem telhado": "Obra sem telhado", "dúvida": "Dúvida"}
T_TAB = f'As {len(PIL)} marcações'
tr = "".join(f'<tr><td>{i["item"]}</td><td>{SOBRE[i["situacao"]]}</td><td>{i["descricao"]}</td><td>{inteiro(i["area_m2"])} m²</td>'
             f'<td><a href="https://www.google.com/maps?q={i["latitude"]},{i["longitude"]}&amp;t=k" target="_blank" rel="noopener">mapa</a></td></tr>' for i in PIL)
TAB_PIL = (f'<details class="grupo"><summary>{T_TAB}</summary><div class="rolar"><table><thead><tr><th>Item</th><th>Leitura</th><th>O que é</th>'
           f'<th>Área aprox.</th><th>Local</th></tr></thead><tbody>{tr}</tbody></table></div></details>')
PIL_FONTES = ('Foto aérea: <a href="https://geo.niteroi.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2019_mapservice/MapServer">Mosaico 2019 do SIGeo Niterói</a>, '
              '<a href="https://www.sigeo.niteroi.rj.gov.br/pages/dados-abertos">uso livre com citação da fonte</a>. Contornos: '
              '<a href="https://docs.overturemaps.org/attribution/">© OpenStreetMap contributors, Overture Maps Foundation</a> (ODbL), com Google Open Buildings (CC BY 4.0) e Microsoft. '
              'Limite do bairro: IBGE, Censo 2022. Copernicus Sentinel, dados modificados. Consulta em 02/01/2027.')
PIL_ZIP = f'{REL}/piloto/AmandaRodrigues_SR_Piloto_SaoDomingos.zip{V}'
PIL_CSV = f'{REL}/piloto/piloto_sao_domingos.csv{V}'
SECAO_PILOTO = f"""<section class="band" id="piloto" style="padding-top:0"><div class="in"><div class="card">
<h2>{T_PIL}</h2>
<p>{PIL_1}</p>
<p>{PIL_2}</p>
<style>.pil figure{{margin:0}}.pil img{{width:100%;display:block;border-radius:12px;border:1px solid #d5e0ec}}.pil figcaption{{margin-top:6px}}</style>
<div class="two pil">
<figure><a href="{REL}/piloto/web/piloto_2019.jpg{V}" data-zoom><img src="{REL}/piloto/web/piloto_2019.jpg{V}" loading="lazy" alt="Mapa de São Domingos com as marcações sobre a foto aérea de 2019"></a><figcaption class="mut sm">{PIL_F1}</figcaption></figure>
<figure><a href="{REL}/piloto/web/piloto_2026.jpg{V}" data-zoom><img src="{REL}/piloto/web/piloto_2026.jpg{V}" loading="lazy" alt="Mapa de São Domingos com as marcações sobre o Sentinel-2 de 2026"></a><figcaption class="mut sm">{PIL_F2}</figcaption></figure>
</div>
<div class="two"><div><h3>{T_MOSTRA}</h3><ul><li>{PIL_M1}</li><li>{PIL_M2}</li><li>{PIL_M3}</li><li>{PIL_M4}</li></ul></div>
<div><h3>{T_LIM}</h3><ul><li>{PIL_L1}</li><li>{PIL_L2}</li><li>{PIL_L3}</li><li>{PIL_L4}</li><li>{PIL_L5}</li></ul></div></div>
{TAB_PIL}
<div class="dl" style="margin-top:12px"><a href="{PIL_ZIP}">Projeto QGIS do piloto<small>ZIP com foto de 2019 e camadas</small></a><a href="{PIL_CSV}">Marcações do piloto<small>CSV</small></a></div>
<p class="mut sm">{PIL_FONTES}</p>
</div></div></section>
"""

# ---- terrenos que o método deixou passar (dados do passo 6) ----
FDIR = os.path.join(EST, "fora_do_mapa")
FR = json.load(open(os.path.join(FDIR, "resumo_fora_do_mapa.json"), encoding="utf-8"))
FM = list(csv.DictReader(open(os.path.join(FDIR, "fora_do_mapa.csv"), encoding="utf-8-sig"), delimiter=";"))
FC = [i for i in FM if i["conferencia"] in ("sim", "em parte")]
assert len(FC) == FR["construcao"] and len(FM) == FR["novas"] and FR["construcao"] + FR["ja_existia"] == FR["vistas_ia"]
FORA_NUM = [i["num"] for i in FM if i["conferencia"] == "já existia em 2019"]
T_FORA = 'O que o método <em>deixou passar</em>'
FO_1 = (f'Conferindo um terreno em Camboinhas, vi que a área que virou construção era bem maior que o contorno marcado. '
        f'Ele tem cerca de {br(FR["exemplo_ha"], 2)} ha, e o cálculo só tinha pego dois pedaços, de {br(FR["exemplo_pedacos_ha"][0], 2)} e '
        f'{br(FR["exemplo_pedacos_ha"][1], 2)} ha, pequenos demais para entrar.')
FO_2 = ('O motivo está no “antes”, que é a mediana de 2019, 2020 e 2021. Quando o terreno é limpo já em 2020 ou 2021, '
        'essa mediana abaixa e a queda parece menor do que foi.')
FO_RES = (f'em {FR["construcao"]} há construção nova' if FR["ja_existia"] else 'em todas há construção nova') + f', somando {br(FR["construcao_ha"])} ha.'
FO_3 = (f'Refiz o cálculo na cidade toda comparando só com 2019, e também com 2019 e 2020. Apareceram {FR["novas"]} manchas fora das originais, '
        f'e a IA viu construção ou obra em {FR["vistas_ia"]}. Conferi essas {FR["vistas_ia"]}: <b>{FO_RES}</b>'
        + (f' Nas outras {FR["ja_existia"]}, o que aparece já existia em 2019.' if FR["ja_existia"] else ''))
FO_4 = f'Elas aparecem à parte: as {NV} construções e os {br(HV)} ha do estudo não mudaram.'
FO_F = f'Em laranja, as {NV} construções do estudo. Em rosa, os {FR["construcao"]} terrenos que ficaram de fora.'
T_FLIM = 'Até onde vale'
FO_L1 = ('A primeira leitura foi da IA e depois conferi cada um. '
         + (f'Em {FR["revistos"]} eu tinha marcado que já existia em 2019 e mudei depois de olhar de novo com a IA. ' if FR["revistos"] else '')
         + 'Não foi uma conferência às cegas.')
FO_L6 = (f'A área é a da mancha onde o verde sumiu, não o tamanho da obra. Em {FR["em_parte"]} dos {FR["construcao"]}, só parte do contorno foi construída, e há obra que passa do contorno.')
FO_L2 = 'Também não é a lista completa. Áreas menores que 0,25 ha, ou já sem vegetação em 2019, continuam fora.'
FO_L3 = f'Em {FR["queda_cedo"]} dos {FR["construcao"]}, o índice já estava abaixo de 0,50 em 2020 ou 2021.'
FO_L4 = (f'Trocar o “antes” só por 2019 não resolve: {FR["publicadas_que_somem_com_2019"]} das {NV} construções do estudo deixariam de aparecer.')
FO_L5 = 'Construção nova não indica irregularidade. A imagem recente usada na leitura é da Esri World Imagery e não é reproduzida aqui.'
T_FTAB = f'Os {FR["construcao"]} terrenos'
trf = "".join(f'<tr><td>{i["num"]}</td><td>{i["bairro"]}</td><td>{br(i["area_ha"].replace(",", "."), 2)} ha</td><td>{i["o_que_se_ve"]}</td><td>{"Sim" if i["conferencia"] == "sim" else "Só em parte"}</td>'
              f'<td><a href="https://www.google.com/maps?q={i["latitude"]},{i["longitude"]}&amp;t=k" target="_blank" rel="noopener">mapa</a></td></tr>' for i in FC)
FO_SAIU = f'{" e ".join(FORA_NUM)} saíram da tabela porque já existiam em 2019. Continuam no CSV.' if FORA_NUM else ''
FO_NOTA = f'<p class="mut sm">{FO_SAIU}</p>' if FO_SAIU else ''
FO_FONTES = ('Detecção: Copernicus Sentinel, dados modificados. Foto de 2019: SIGeo Niterói. Limite e bairros: IBGE, Censo 2022. '
             'Lagoas: Overture Maps, © OpenStreetMap contributors. Consulta em 02/01/2027.')
FO_ZIP = f'{REL}/fora_do_mapa/AmandaRodrigues_SR_ForaDoMapa.zip{V}'
FO_CSV = f'{REL}/fora_do_mapa/fora_do_mapa.csv{V}'
FO_MAPA = f'{REL}/fora_do_mapa/web/mapa.jpg{V}'
SECAO_FORA = f"""<section class="band" id="fora" style="padding-top:0"><div class="in"><div class="card">
<h2>{T_FORA}</h2>
<p>{FO_1}</p>
<p>{FO_2}</p>
<p>{FO_3}</p>
<p>{FO_4}</p>
<figure style="margin:14px auto 0;max-width:820px"><a href="{FO_MAPA}" data-zoom><img src="{FO_MAPA}" loading="lazy" style="display:block;width:100%;border-radius:12px;border:1px solid #d5e0ec" alt="Mapa de Niterói com as construções do estudo e os terrenos que ficaram de fora"></a><figcaption class="mut sm" style="margin-top:6px">{FO_F}</figcaption></figure>
<h3>{T_FLIM}</h3><ul><li>{FO_L1}</li><li>{FO_L6}</li><li>{FO_L2}</li><li>{FO_L3}</li><li>{FO_L4}</li><li>{FO_L5}</li></ul>
<details class="grupo"><summary>{T_FTAB}</summary><div class="rolar"><table><thead><tr><th>Nº</th><th>Bairro</th><th>Área</th><th>O que se vê</th><th>Construção no contorno</th><th>Local</th></tr></thead><tbody>{trf}</tbody></table></div>{FO_NOTA}</details>
<div class="dl" style="margin-top:12px"><a href="{FO_ZIP}" download>Projeto QGIS dos terrenos<small>ZIP com mapa e camadas</small></a><a href="{FO_CSV}" download>Lista das {FR["novas"]} manchas<small>CSV, com o índice de cada ano</small></a></div>
<p class="mut sm">{FO_FONTES}</p>
</div></div></section>
"""

head = open(os.path.join(REPO, "estudo-emergencia.html"), encoding="utf-8").read()
goat = head[head.index("<script data-goatcounter"):head.index("</body>")]
icone = head[head.index('<link rel="icon"'):head.index('<link rel="apple-touch-icon"')]
csp = head[head.index('<meta http-equiv="Content-Security-Policy"'):head.index('<meta name="viewport"')]
TIT = "Onde houve construção sobre vegetação em Niterói? Um estudo com imagens de satélite"
DESC = (f"Imagens Sentinel-2 de 2019 a 2026 e conferência em alta resolução apontam {NV} construções confirmadas "
        f"(incluindo obras públicas) sobre áreas com vegetação em Niterói. Estudo acadêmico com pranchas no QGIS.")

NAT, OBR = R["nativa"], R["obras"]


def lista(ids):
    t = [str(i) for i in ids]
    return t[0] if len(t) == 1 else ", ".join(t[:-1]) + " e " + t[-1]


def rotulo_nativa(m):
    return f"Vegetação nativa: {m['nativa_mapbiomas2019_pct']}% no MapBiomas 2019, {m['nativa_inea_pct']}% no INEA"


def em_obra(m):
    return bool(m["obra_publica"]) and int(m["obra_publica_pct"]) >= 50


def rotulo_obra(m):
    if not m["obra_publica"]:
        return ""
    inicio = "Dentro da área de obra pública" if int(m["obra_publica_pct"]) >= 50 else "Em parte na área de obra pública"
    return f"{inicio}: {m['obra_publica']}"


def observacao(m):
    obs = OBS[m["id"]][0]
    return obs + (f" · {rotulo_obra(m)}" if m["obra_publica"] else "") + f" ({motivo(m)})"


# textos explicativos (o inglês está em sensoriamento_4_traducao.py)
CAMPOS = round(HV / 0.714)  # campo de 105 x 68 m
LEAD = f'Quis descobrir onde, em Niterói, havia vegetação e hoje há construção. Comparei imagens de satélite de 2019 a 2026 e depois cada lugar foi conferido em alta resolução com apoio de IA.'
K1 = f'lugares com construção ou obra. O satélite apontou {R["manchas"]}, e os outros {NG[3]} ficaram de fora'
K2 = f'é a área somada, perto de {CAMPOS} campos de futebol'
K3 = f'são os casos mais firmes, somando {br(HA[1])} ha'
K4 = f'continuam aparecendo mesmo quando mudo as regras do cálculo'
T_UM = f'Entenda em <em>um minuto</em>'
H_NDVI = f'Como o satélite enxerga vegetação?'
P_NDVI = f'Para cada quadrado de 10 metros calculei o NDVI, um índice de vegetação. Planta viva reflete muito infravermelho e absorve o vermelho. Por isso mata densa fica perto de 0,8, e telhado, asfalto ou terra ficam bem abaixo. Quando o número cai muito e não volta, algo mudou no chão.'
H_PASSOS = f'Como cheguei aos {NV}'
L1 = f'Juntei imagens de inverno de cada ano, de 2019 a 2026, em {cenas_n} datas com pouca nuvem.'
L2 = f'Marquei onde havia vegetação em 2019 a 2021 e o índice caiu e seguiu baixo em 2025 e 2026. Saíram {R["manchas"]} manchas.'
L3 = f'Cada mancha foi conferida em alta resolução com apoio de IA, comparando a foto aérea de 2019 da Prefeitura com uma imagem recente da Esri.'
L4 = f'Entram as {NV} em que dá para ver construção ou obra.'
H_NAO = f'O que o número não diz'
N1 = f'Não é o total de obras de Niterói. Obra menor que 0,25 ha (cerca de um terço de um campo de futebol), em terreno que já não tinha vegetação ou escondida sob as árvores fica de fora. Também escaparam <a href="#fora">terrenos limpos logo no começo do período</a>.'
N5 = 'A área somada é a das manchas onde o verde sumiu, e não a área construída. A obra pode ocupar só parte da mancha ou passar dela.'
N2 = f'Não diz se a obra é regular nem quem fez. Licença não foi avaliada, e há obra pública e particular.'
N3 = f'Terreno só limpo ou escavado ficou fora. Decidir o que é construção foi uma leitura visual, com casos de fronteira, como pátio pavimentado.'
N4 = f'A imagem recente usada na conferência é de setembro de 2025 ou janeiro de 2026.'
H_MAPA = f'Como ler o mapa'
P_MAPA = f'Arraste a barra para comparar com 2019. Os botões trocam o que aparece do outro lado: a imagem de 2026, as construções marcadas ou a diferença do índice, em que vermelho é queda e verde é ganho.'
DENUNCIA = f'<b>Isto não é denúncia.</b> As imagens mostram que houve construção ou obra, não se havia licença. Pode ser obra pública ou empreendimento licenciado. Aparecer em área de proteção no mapa também não significa irregularidade, e nada aqui aponta responsável.'
G1_INTRO = f'São os casos mais firmes: o índice não voltou a subir e a mancha continua aparecendo mesmo com regras mais rígidas.'
FOTOS = f'As fotos dos cartões são do satélite Sentinel-2, com 10 metros por ponto, por isso parecem borradas. A frase em negrito descreve o que se vê na imagem de alta resolução. O link de cada cartão abre o local no Google Maps.'
EXEMPLO = f'<b>Um exemplo de leitura:</b> mancha 9, em Camboinhas. O índice foi de {br(m9["ndvi_2023"], 2)} em 2023 para {br(m9["ndvi_2026"], 2)} em 2026. Na imagem de alta resolução, o terreno com vegetação virou um condomínio em construção.'
G2_INTRO = f'São as demais construções. Nelas o índice já voltou a subir em parte da área, ou a mancha some quando as regras ficam mais rígidas.'
FORA = f'Outras {NG[3]} manchas ficaram fora dos mapas e totais: {len(SOLO)} de terra exposta ou pátio sem edificação clara, {len(SECA)} de vegetação seca, morta ou roçada e {SINT} gramado que virou grama sintética. Todas estão no CSV.'
CORTE = f'Quanto o índice precisa cair para contar é uma escolha, e ela pesa no resultado. Esta é a área que caiu e seguiu baixa, antes de descartar as manchas pequenas:'
NATIVA = f'Vegetação nativa é a própria da região, como a Mata Atlântica, e não gramado ou jardim. Cruzei as manchas com dois mapas. Nos dois, {len(NAT["ambos"])} das {NV} construções tinham metade ou mais da área sobre vegetação nativa: {lista(NAT["ambos"])}.'

# uso de IA
T_IA = 'Onde entrou a <em>IA</em>'
H_FEZ = 'O que a IA fez neste estudo'
F1 = 'Ajudou a escrever os scripts que baixam as imagens, calculam o índice e montam os mapas.'
F2 = 'Comparou, mancha por mancha, a foto de 2019 com a imagem recente e descreveu o que aparece.'
F3 = 'Ajudou a redigir os textos desta página.'
ERRA = 'A IA também erra. Numa segunda revisão, três manchas com construção visível estavam fora (6, 26 e 46) e uma só com escavação estava dentro (41). As quatro foram corrigidas. Por isso a leitura dela precisa de conferência de uma pessoa, e de visita a campo quando a decisão importar.'
H_MON = 'Como a IA poderia ajudar a monitorar'
P_MON = 'Isto é uma proposta, ainda não está funcionando.'
M1 = 'Todo ano, depois do inverno, o script baixa as imagens novas e refaz o cálculo.'
M2 = 'As manchas novas são separadas das que já estão na lista.'
M3 = 'A IA faz a primeira triagem em alta resolução: construção, vegetação seca, terra exposta ou dúvida.'
M4 = 'Uma pessoa confere, principalmente as dúvidas, antes de qualquer número mudar.'
M5 = 'A página e os mapas são atualizados, com a data de cada imagem.'
LIM = 'Limites: a imagem de alta resolução gratuita não é atualizada em data fixa, e 61 exemplos são pouco para treinar um modelo próprio de reconhecimento. O monitoramento serve para saber onde olhar, não para acusar ninguém.'
TAG_IA = 'IA'


linhas = []
for m in G[1]:
    i = int(m["id"])
    uc = "Sim" if float(m["uc_integral_pct"]) > 50 else ("Em parte" if float(m["uc_integral_pct"]) > 0 else "Não")
    volta = '<p class="aviso sm">O índice já volta a subir.</p>' if m["voltando"] == "sim" else ""
    selo_obra = f'<p class="{"obra" if em_obra(m) else "selo"} sm">{rotulo_obra(m)}</p>' if m["obra_publica"] else ""
    linhas.append(f"""<article class="card mc{' emobra' if em_obra(m) else ''}">
<div class="mh"><span class="num">{i}</span><div><b>{m['bairro']}</b><small>{br(m['area_ha'], 2)} ha</small></div></div>
<div class="par">
<a href="{REL}/web/mancha{i:02d}_2019.jpg{V}" data-zoom><img src="{REL}/web/mancha{i:02d}_2019.jpg{V}" loading="lazy" alt="Mancha {i} no inverno de 2019"><span>2019</span></a>
<a href="{REL}/web/mancha{i:02d}_2026.jpg{V}" data-zoom><img src="{REL}/web/mancha{i:02d}_2026.jpg{V}" loading="lazy" alt="Mancha {i} no inverno de 2026"><span>2026</span></a>
</div>
<p class="obs">{OBS[str(i)][0]}</p>{volta}
<p class="selo sm">{rotulo_nativa(m)}</p>{selo_obra}
<p class="mut sm">NDVI {br(m['ndvi_antes'], 2)} → {br(m['ndvi_depois'], 2)}<br>Queda visível no índice desde {m['ano_queda']}<br>Em UC de proteção integral: {uc}<br>Curso d'água mais próximo: {br(m['dist_curso_m'], 0)} m</p>
<a class="mapa" href="https://www.google.com/maps?q={m['latitude']},{m['longitude']}&amp;t=k" target="_blank" rel="noopener">Ver o local no mapa →</a>
</article>""")


def tabela(g, titulo):
    tr = "".join(f'<tr{" class=emobra" if em_obra(m) else ""}><td>{m["id"]}</td><td>{m["bairro"]}</td><td>{br(m["area_ha"], 2)} ha</td><td>{m["nativa_mapbiomas2019_pct"]}%</td><td>{m["nativa_inea_pct"]}%</td><td>{observacao(m)}</td>'
                 f'<td><a href="https://www.google.com/maps?q={m["latitude"]},{m["longitude"]}&amp;t=k" target="_blank" rel="noopener">mapa</a></td></tr>'
                 for m in G[g])
    return (f'<details class="card grupo"><summary>{titulo}</summary><div class="rolar"><table><thead><tr><th>Nº</th><th>Bairro</th>'
            f'<th>Área</th><th>Nativa 2019 (MapBiomas)</th><th>Nativa (INEA)</th><th>O que se vê (e nota do satélite)</th><th>Local</th></tr></thead><tbody>{tr}</tbody></table></div></details>')


TIT2 = f"Outras construções confirmadas: {NG[2]} manchas, {br(HA[2])} ha"
tabelas = tabela(2, TIT2)

nat_g1_lbl = f"mancha {lista(NAT['ambos_grupo1'])}" if len(NAT["ambos_grupo1"]) == 1 else f"manchas {lista(NAT['ambos_grupo1'])}"

barras_max = max(h for _, _, h in R["por_bairro_validas"][:8])
barras = "".join(f'<div class="r"><b>{b}</b><div class="v"><u style="width:{h / barras_max * 78:.1f}%"></u>{br(h)} ha · {n}</div></div>'
                 for b, n, h in R["por_bairro_validas"][:8])
PR = [("01_OndeMudou", "Prancha 01", "Onde houve construção"), ("02_DiferencaNDVI", "Prancha 02", "Quanto mudou"),
      ("03_AntesDepois", "Prancha 03", "Antes e depois do grupo 1")]
pranchas = "".join(f'<a href="{REL}/AmandaRodrigues_SR_Prancha{a}.pdf{V}" target="_blank" rel="noopener">'
                   f'<img src="{REL}/AmandaRodrigues_SR_Prancha{a}.jpg{V}" loading="lazy" alt="{b}: {c}"><span>{b} · {c}</span></a>'
                   for a, b, c in PR)
downloads = "".join(f'<a href="{REL}/AmandaRodrigues_SR_Prancha{a}.pdf{V}" target="_blank" rel="noopener">{b}<small>{c}, PDF A3</small></a>'
                    for a, b, c in PR)
s = R["sensibilidade_ha"]
FONTES = [
    ("Sentinel-2 L2A (Copernicus, via Earth Search)", "https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a"),
    ("ESA WorldCover 2021", "https://zenodo.org/records/7254221"),
    ("Malhas territoriais (IBGE)", "https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/"),
    ("SIGeo (Prefeitura de Niterói)", "https://www.sigeo.niteroi.rj.gov.br/"),
    ("Parque Estadual da Serra da Tiririca (INEA)", "http://www.inea.rj.gov.br/biodiversidade-territorio/conheca-as-unidades-de-conservacao/parque-estadual-da-serra-da-tiririca/"),
    ("Mapa 6 (Prefeitura de Niterói)", "https://urbanismo.niteroi.rj.gov.br/anexos/Plano%20Diretor/10.%20Plano%20Diretor%2092/15.%20PLANO%20DIRETOR%202019/01.%20Mapas/Mapa%206%20-%20Bacias%20Hidrogr%c3%a1ficas.pdf"),
    ("Overture Maps", "https://overturemaps.org"),
    ("Mosaico 2019 (SIGeo Niterói)", "https://geo.niteroi.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2019_mapservice/MapServer"),
    ("Esri World Imagery", "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer"),
    ("MapBiomas Coleção 11, cobertura 30 m (CC BY 4.0)", "https://brasil.mapbiomas.org/en/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/"),
    ("Uso do solo 1:25.000 (INEA)", "https://geoportal.inea.rj.gov.br/server/rest/services/Hosted/GPL_USO_COB_SICAR_ERJ_25_gdb/FeatureServer"),
    ("Parque Orla de Piratininga (Prefeitura de Niterói)", "https://prosustentavel.niteroi.rj.gov.br/wp-content/uploads/2024/10/PARQUE-ORLA-PIRATININGA-ALFREDO-SIRKIS-%E2%80%93-IMPLANTACAO-DE-INFRAESTRUTURA-SUSTENTAVEL-PARA-RECUPERACAO-SOCIOAMBIENTAL-DE-UM-SISTEMA-LAGUNAR-URBANO.pdf"),
]
links = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in FONTES)

html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="referrer" content="strict-origin-when-cross-origin">
{csp}<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TIT} · Amanda M. P. Rodrigues</title>
<meta name="description" content="{DESC}">
<meta property="og:title" content="{TIT}">
<meta property="og:description" content="{DESC}">
<meta property="og:type" content="website">
<meta property="og:url" content="https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-sensoriamento.html">
<meta property="og:image" content="https://amandamarcelieng-lang.github.io/portfolio-geo/{REL}/AmandaRodrigues_SR_Prancha01_OndeMudou.jpg">
<meta property="og:locale" content="pt_BR">
<link rel="canonical" href="https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-sensoriamento.html">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
{icone}<link rel="apple-touch-icon" href="img/icon-180.png">
<style>
:root{{color-scheme:light;--ink:#15202b;--mut:#4a5868;--blue:#0a84ff;--deep:#0060c7;--red:#b3261e}}
*{{box-sizing:border-box;min-width:0}}
img{{max-width:100%}}[hidden]{{display:none!important}}body{{margin:0;color:var(--ink);font:16px/1.6 "Plus Jakarta Sans",-apple-system,system-ui,sans-serif;overflow-x:clip;background:#eceff4 radial-gradient(60vw 620px at 100% 0,#bdeed6,transparent 75%) no-repeat}}
body::before{{content:"";position:absolute;inset:0 auto auto 0;width:55vw;height:1200px;background:radial-gradient(closest-side at 0 50%,#b7d6fb,transparent);z-index:-1;pointer-events:none}}
.band{{padding-block:clamp(22px,3.4vw,44px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}}
.in{{max-width:1120px;margin:auto}}
.nav,.card{{background:rgba(255,255,255,.74);border:1px solid #fff;box-shadow:0 14px 34px -18px rgba(20,50,90,.32)}}
.nav{{display:flex;justify-content:space-between;align-items:center;gap:12px;border-radius:24px;padding:10px 12px 10px 20px;font-weight:700;margin-bottom:clamp(24px,4vw,44px)}}
.dot{{display:inline-block;width:22px;height:22px;border-radius:50%;background:linear-gradient(135deg,#12a37a,#3b82f6);vertical-align:-5px;margin-right:10px}}
.nav a.logo{{color:inherit;text-decoration:none}}
.card{{border-radius:26px;padding:clamp(16px,2.4vw,28px)}}
.chip{{display:inline-block;background:rgba(255,255,255,.85);border-radius:999px;padding:6px 16px;font-size:13.5px;font-weight:600}}
.tags{{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}}.tags span{{background:rgba(255,255,255,.85);border:1px solid rgba(60,60,67,.12);border-radius:12px;padding:6px 14px;font-size:14px;font-weight:600;color:var(--mut)}}
h1{{font-size:clamp(34px,6vw,58px);font-weight:800;line-height:1.06;letter-spacing:-.035em;margin:16px 0 14px;max-width:18ch}}
h2{{font-size:clamp(25px,3.4vw,36px);font-weight:800;line-height:1.12;letter-spacing:-.03em;margin:0 0 8px}}
em{{font:italic 400 1.12em/1 "Instrument Serif",Georgia,serif;letter-spacing:-.02em;background:linear-gradient(90deg,#0a84ff,#12a37a);-webkit-background-clip:text;background-clip:text;color:transparent;padding-right:.08em}}
p{{margin:8px 0;max-width:66ch}}.mut{{color:var(--mut)}}.sm{{font-size:14px}}
a{{color:var(--deep)}}:focus-visible{{outline:3px solid var(--blue);outline-offset:2px}}
.btn{{background:#0071e3;color:#fff;text-decoration:none;border-radius:999px;padding:11px 20px;font-size:14px;white-space:nowrap}}
.seg{{display:flex;flex-wrap:nowrap;background:rgba(118,118,128,.13);border-radius:999px;padding:4px;gap:2px;margin-bottom:14px}}
.seg button{{flex:1;min-height:44px;border:0;border-radius:999px;padding:0 6px;font:600 14px "Plus Jakarta Sans",system-ui,sans-serif;color:#2c3642;background:transparent;cursor:pointer;white-space:nowrap}}
.seg button[aria-pressed=true]{{background:#0a84ff;color:#fff;box-shadow:0 3px 10px rgba(10,132,255,.3)}}
.viewer{{position:relative;border-radius:20px;overflow:hidden;background:#dcebf5;aspect-ratio:274/240;user-select:none}}
.viewer img{{position:absolute;inset:0;width:100%;height:100%;display:block;pointer-events:none}}
#over{{clip-path:inset(0 0 0 50%)}}
.linha{{position:absolute;top:0;bottom:0;left:50%;width:2px;background:#fff;box-shadow:0 0 10px rgba(0,0,0,.45);pointer-events:none}}
.bola{{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);width:40px;height:40px;border-radius:50%;background:rgba(255,255,255,.94);font-weight:800;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 16px rgba(0,0,0,.28);pointer-events:none}}
.hud{{position:absolute;bottom:10px;padding:5px 11px;border-radius:999px;font-size:12px;font-weight:700;color:#fff;background:rgba(15,23,42,.66);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);pointer-events:none;max-width:46%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
#arraste{{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:ew-resize;margin:0}}
.leg{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px;margin-top:12px}}.leg i{{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:6px;vertical-align:-2px;border:1px solid rgba(0,0,0,.18)}}
.ks{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}}@media (max-width:980px){{.ks{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media (max-width:480px){{.ks{{grid-template-columns:minmax(0,1fr)}}}}.k b{{display:block;font-size:clamp(34px,4.6vw,46px);font-weight:800;letter-spacing:-.04em;line-height:1.15}}.k.hot b{{color:var(--red)}}
.comeco{{max-width:none;margin-top:14px;border-left:5px solid var(--red)}}
.lista{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:16px;margin-top:16px}}
.mc{{padding:16px}}.mh{{display:flex;gap:12px;align-items:center;margin-bottom:10px}}.mh b{{display:block;line-height:1.2}}.mh small{{color:var(--mut);font-size:13.5px}}
.num{{flex:none;width:34px;height:34px;border-radius:50%;background:#fff;border:2px solid #8e1b12;display:flex;align-items:center;justify-content:center;font-weight:800}}
.par{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.par a{{position:relative;display:block;border-radius:12px;overflow:hidden}}.par img{{display:block;width:100%;height:auto;aspect-ratio:76/51;object-fit:cover}}.par span{{position:absolute;left:6px;bottom:6px;font-size:11.5px;font-weight:700;color:#fff;background:rgba(15,23,42,.66);border-radius:999px;padding:1px 8px}}
.obs{{font-weight:700;font-size:14.5px;margin:10px 0 4px}}.aviso{{margin:0 0 4px;color:#8a4b00;font-weight:600}}.selo{{margin:0 0 4px;color:#1f6f45;font-weight:600}}.obra{{margin:0 0 4px;color:#6c2e8f;font-weight:700}}.mc.emobra{{border:2px solid #8e44ad}}.mc.emobra .num{{border-color:#8e44ad;background:#ead5f5}}tr.emobra td{{background:#f1e4f8}}.grupo{{margin-top:14px}}.grupo summary{{cursor:pointer;font-weight:800;font-size:17px;min-height:32px}}.rolar{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:14px;margin-top:10px}}th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid #dde5ee;vertical-align:top}}.mapa{{font-size:14px;font-weight:700;text-decoration:none}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:18px}}
.r{{display:grid;grid-template-columns:minmax(0,8.6em) minmax(0,1fr);gap:12px;align-items:center;padding:6px 0;font-size:15px}}.v{{display:flex;align-items:center;gap:8px;font-size:14px}}.v u{{display:block;height:9px;border-radius:5px;background:var(--red)}}
.prs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:18px;margin:16px 0 0}}.prs img{{display:block;width:100%;height:auto;border-radius:14px;border:1px solid #d9e1ea}}.prs a{{text-decoration:none;font-weight:600;font-size:15px}}.prs span{{display:block;margin-top:8px}}
.dl{{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}}.dl a{{background:#fff;border:1px solid #d5e0ec;border-radius:16px;padding:10px 16px;text-decoration:none;font-weight:700;font-size:15px}}.dl small{{display:block;color:var(--mut);font-weight:500;font-size:13.5px}}
h3{{font-size:17px;font-weight:800;line-height:1.3;margin:16px 0 4px}}ol{{padding-left:20px;margin:8px 0}}ul{{padding-left:20px;margin:10px 0}}li{{margin:9px 0;max-width:72ch}}
dialog{{border:0;padding:0;background:transparent;max-width:96vw;max-height:94vh}}dialog::backdrop{{background:rgba(10,16,26,.82);backdrop-filter:blur(8px)}}
dialog img{{display:block;max-width:96vw;max-height:88vh;border-radius:16px;width:min(96vw,900px);object-fit:contain}}
dialog button{{position:fixed;top:14px;right:14px;min-width:44px;min-height:44px;border:1px solid rgba(255,255,255,.3);border-radius:999px;background:rgba(255,255,255,.16);color:#fff;font-size:20px;cursor:pointer}}

@media (max-width:560px){{
  .nav{{padding:8px 10px 8px 14px;gap:8px;border-radius:18px;margin-bottom:18px}}
  .nav a.logo{{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
  .dot{{width:18px;height:18px;vertical-align:-4px;margin-right:7px}}
  .btn{{padding:8px 14px;font-size:13px}}
  .seg button{{min-height:40px;font-size:13px;padding:0 4px}}
  .hud{{font-size:11px;padding:4px 9px}}
  .tags{{gap:6px}}.tags span{{font-size:12.5px;padding:5px 10px}}
  .card{{padding:14px;border-radius:20px}}
  .ks{{gap:10px}}.k b{{font-size:32px}}
  table{{font-size:12.5px}}th,td{{padding:6px 4px}}
  .r{{grid-template-columns:minmax(0,7.2em) minmax(0,1fr);gap:8px;font-size:14px}}
}}
</style>
</head>
<body>
<header class="band" style="padding-bottom:10px"><div class="in">
<div class="nav"><a class="logo" href="index.html"><span class="dot"></span>Amanda M. P. Rodrigues</a><a class="btn" href="index.html#destaques">← Início</a></div>
<span class="chip">Estudo de caso · Sensoriamento remoto · Geoprocessamento</span>
<h1>Onde houve <em>construção sobre vegetação</em> em Niterói?</h1>
<p class="mut">{LEAD}</p>
<div class="tags" role="list" aria-label="Ferramentas e dados"><span role="listitem">Sentinel-2, 10 m</span><span role="listitem">NDVI</span><span role="listitem">Python</span><span role="listitem">GDAL</span><span role="listitem">QGIS 3.44</span><span role="listitem">Censo 2022</span><span role="listitem">SIGeo Niterói</span><span role="listitem">{TAG_IA}</span></div>
</div></header>
<section class="band" style="padding-block:6px"><div class="in ks">
<div class="card k"><b>{NV}</b><span>{K1}</span></div>
<div class="card k"><b>{br(HV)} ha</b><span>{K2}</span></div>
<div class="card k hot"><b>{NG[1]}</b><span>{K3}</span></div>
<div class="card k"><b>{R['em_todas_variacoes']} de {NV}</b><span>{K4}</span></div>
</div></section>
<section class="band" style="padding-block:18px 0"><div class="in"><div class="card">
<h2>{T_UM}</h2>
<div class="two">
<div><h3>{H_NDVI}</h3><p>{P_NDVI}</p><h3>{H_PASSOS}</h3><ol><li>{L1}</li><li>{L2}</li><li>{L3}</li><li>{L4}</li></ol></div>
<div><h3>{H_NAO}</h3><ul><li>{N1}</li><li>{N5}</li><li>{N2}</li><li>{N3}</li><li>{N4}</li></ul><h3>{H_MAPA}</h3><p>{P_MAPA}</p></div>
</div></div></div></section>
<section class="band"><div class="in"><div class="card">
<div class="seg" role="group" aria-label="O que comparar com 2019">
<button type="button" data-k="depois_2026" aria-pressed="true">Imagem 2026</button>
<button type="button" data-k="manchas" aria-pressed="false">Construções</button>
<button type="button" data-k="diferenca" aria-pressed="false">Diferença</button>
</div>
<div class="viewer">
<img id="base" src="{REL}/web/antes_2019.jpg{V}" alt="Niterói vista pelo Sentinel-2 no inverno de 2019">
<img id="over" src="{REL}/web/depois_2026.jpg{V}" alt="Camada comparada com a imagem de 2019">
<div class="linha" id="linha"></div><div class="bola" id="bola">↔</div>
<div class="hud" style="left:10px">Inverno de 2019</div><div class="hud" style="right:10px" id="hud">Inverno de 2026</div>
<input id="arraste" type="range" min="0" max="100" value="50" aria-label="Arraste para comparar">
</div>
<div class="leg" data-leg="depois_2026"><span><i style="background:#ffd60a"></i>Contorno das construções confirmadas</span></div>
<div class="leg" data-leg="manchas" hidden><span><i style="background:#8e44ad"></i>Em área de obra pública (numeradas)</span><span><i style="background:#c0392b"></i>Construção confirmada, sinal mais forte (numeradas)</span><span><i style="background:#f2a33c"></i>Outras construções confirmadas</span><span><i style="background:#bfe0c4"></i>Proteção integral</span><span><i style="background:#4f8fc4"></i>Cursos d'água</span></div>
<div class="leg" data-leg="diferenca" hidden><span><i style="background:#b3261e"></i>Queda de 0,20 ou mais</span><span><i style="background:#f0a37c"></i>Queda de 0,10 a 0,20</span><span><i style="background:#f3f2ec"></i>Pouca mudança</span><span><i style="background:#5a9e6f"></i>Ganho de mais de 0,10</span></div>
</div></div></section>
<section class="band" style="padding-top:0"><div class="in">
<h2>Construções com <em>sinal mais forte</em></h2>
<p class="card comeco">{DENUNCIA}</p>
<p class="mut">{G1_INTRO}</p>
<p class="mut sm">{FOTOS}</p>
<p class="mut sm">Das {NG[1]}, {g1_uc} tocam uma unidade de proteção integral no mapa, o que não significa irregularidade.</p>
<p class="card comeco">{EXEMPLO}</p>
<div class="lista">{''.join(linhas)}</div>
<h2 style="margin-top:34px">Outras <em>construções confirmadas</em></h2>
<p class="mut">{G2_INTRO}</p>
{tabelas}
<p class="mut sm" style="margin-top:12px">{FORA}</p>
</div></section>
<section class="band" style="padding-top:0"><div class="in two">
<div class="card"><h2>Era <em>vegetação nativa?</em></h2>
<p>{NATIVA}</p>
<ul><li>MapBiomas, mapa de 2019: <b>{NAT['mapbiomas_2019']} manchas</b></li><li>INEA, 1:25.000: <b>{NAT['inea']} manchas</b></li><li>nos dois e no grupo de sinal mais forte: <b>{nat_g1_lbl}</b></li></ul>
<p class="mut sm">O MapBiomas mostra 2019, o começo do período, mas tem pixel de 30 m, grande para manchas pequenas: {br(NAT['ha']['urbana_2019'], 1)} dos {br(NAT['ha']['total'], 1)} ha caem em área urbana. O mapa do INEA é mais detalhado e não informa o ano. Onde os dois discordam, não dá para afirmar.</p></div>
<div class="card"><h2>Há <em>obra pública?</em></h2>
<p class="obra">Aparecem em roxo as construções com metade ou mais da área dentro do contorno de uma obra pública.</p>
<ul>
<li><b>Pista de atletismo da UFF</b>, no Gragoatá, com recuperação anunciada pela Prefeitura em 2022: mancha {lista(OBR[0]['dentro'])}. <a href="{OBR[0]['fonte']}" target="_blank" rel="noopener">Notícia da pista</a></li>
<li><b>Parque Orla de Piratininga</b>, inaugurado em 2024: manchas {lista(OBR[1]['dentro'])}. Com menos da metade dentro, na cor do grupo: {lista(OBR[1]['em_parte'])}. <a href="{OBR[1]['fonte']}" target="_blank" rel="noopener">Notícia do parque</a></li>
<li><b>Parque Poliesportivo da Concha Acústica</b>, com obras em andamento em 2025: mancha {lista(OBR[2]['dentro'])}. <a href="{OBR[2]['fonte']}" target="_blank" rel="noopener">Notícia do parque esportivo</a></li>
<li><b>Terminal do Caramujo</b>, obra iniciada em 2024: mancha {lista(OBR[3]['em_parte'])}, com menos da metade dentro, na cor do grupo. <a href="{OBR[3]['fonte']}" target="_blank" rel="noopener">Notícia do terminal</a></li>
</ul>
<p class="mut sm">Estar dentro da área não prova que a obra causou a mudança. Os contornos são do OpenStreetMap, um mapa colaborativo; o da pista, que não está lá, foi traçado sobre a imagem Esri World Imagery. Não achar uma obra não quer dizer que as outras manchas não sejam de obra pública.</p></div>
</div></section>
<section class="band" style="padding-top:0"><div class="in two">
<div class="card"><h2>Bairros com <em>mais área</em></h2><p class="mut sm">Hectares e número de construções confirmadas. Bairros do Censo 2022.</p>{barras}</div>
<div class="card"><h2>O resultado <em>muda</em> com o corte</h2><p class="mut sm">{CORTE}</p>
<ul><li>queda de 0,15 ou mais: <b>{br(s['-0.15'])} ha</b></li><li>queda de 0,20 ou mais (a usada aqui): <b>{br(s['-0.2'])} ha</b></li><li>queda de 0,25 ou mais: <b>{br(s['-0.25'])} ha</b></li></ul>
<p class="mut sm">A Prancha 02 e a camada Diferença mostram {br(R['dif_ha']['queda_020'], 0)} ha com queda de 0,20 ou mais porque contam todo pixel de terra, sem esses dois filtros.</p>
<p class="mut sm">Mudar o corte, o período ou a vegetação mínima leva o total bruto detectado pelo satélite de {min(var_n)} a {max(var_n)} manchas. Das {NV} construções confirmadas, {R['em_todas_variacoes']} aparecem em todas as variações.</p>
<p class="mut sm">Por isso este é um exercício de leitura de mudança, não uma medida de quanto Niterói desmatou.</p></div>
</div></section>
{SECAO_FORA}{SECAO_PILOTO}<section class="band" style="padding-top:0"><div class="in"><div class="card"><h2>O estudo <em>em prancha</em></h2><p class="mut">Mapas em A3 feitos no QGIS. Toque para abrir o PDF.</p><div class="prs">{pranchas}</div></div></div></section>
<section class="band" id="arquivos" style="padding-top:0"><div class="in"><div class="card"><h2>Arquivos</h2><div class="dl">{downloads}<a href="{REL}/qgis/dados/manchas.csv{V}" download>Lista das manchas<small>Todas as {R['manchas']} (com filtro de construção), CSV</small></a><a href="{REL}/AmandaRodrigues_SR_ProjetoQGIS.zip{V}" download>Projeto QGIS<small>Camadas e pranchas (.zip)</small></a></div></div></div></section>
<section class="band" style="padding-top:0"><div class="in"><div class="card"><h2>{T_IA}</h2>
<div class="two">
<div><h3>{H_FEZ}</h3><ul><li>{F1}</li><li>{F2}</li><li>{F3}</li></ul><p>{ERRA}</p></div>
<div><h3>{H_MON}</h3><p><b>{P_MON}</b></p><ol><li>{M1}</li><li>{M2}</li><li>{M3}</li><li>{M4}</li><li>{M5}</li></ol><p class="mut sm">{LIM}</p></div>
</div></div></div></section>
<section class="band" style="padding-top:0"><div class="in"><div class="card"><h2>Como foi feito e <em>até onde vale</em></h2>
<ul>
<li><b>Imagens.</b> Sentinel-2 L2A, de junho a setembro, {cenas_n} datas com pouca nuvem entre 2019 e 2026. De cada inverno entra a mediana dos pixels sem nuvem.</li>
<li><b>Antes e depois.</b> Antes é a mediana de 2019 a 2021. Depois é a de 2024 a 2026. Assim uma única data ruim não decide o resultado. Em {desde_2021} das construções confirmadas a queda já aparece em 2021, ainda dentro do período anterior. Isso tem um custo: quando o terreno é limpo cedo, a mediana dos três anos abaixa e a mudança pode escapar, como mostra <a href="#fora">o que o método deixou passar</a>.</li>
<li><b>O que entra.</b> Pixel com NDVI de 0,50 ou mais no antes, queda de 0,20 ou mais, e ainda pelo menos 0,15 abaixo em 2025 e em 2026. Manchas menores que 0,25 ha ficam de fora.</li>
<li><b>Filtro de construções confirmadas.</b> Todas as {R['manchas']} manchas detectadas pelo satélite foram conferidas em alta resolução: a ortofoto de 2019 da Prefeitura (antes) e a Esri World Imagery de 20/09/2025 ou 28/01/2026 (depois). Apenas as {CONSTR} em que há construção ou obra claramente visível (incluindo obras públicas) entram nos mapas e totais. As outras {NG[3]} ({len(SOLO)} de solo exposto ou pátio sem edificação clara, {len(SECA)} de vegetação seca, morta ou roçada e {SINT} troca de gramado por grama sintética) ficam fora, mas seguem registradas no CSV. A conferência foi feita com apoio de IA sobre as imagens em alta resolução; não substitui visita a campo nem mede o que o método deixou de detectar.</li>
<li><b>Dois grupos no mapa.</b> O grupo 1 reúne as construções cujo índice não voltou a subir e que seguem aparecendo com um corte mais exigente; o 2, as demais construções confirmadas. "Corte mais exigente" quer dizer aparecer também com queda de 0,25, com NDVI anterior de 0,60 e sem o ano de 2021 no período anterior. Das {NV} construções confirmadas, {fora_uc} ficam inteiramente fora da proteção integral.</li>
<li><b>Vegetação nativa e obras.</b> A área de cada mancha foi cruzada com o MapBiomas de 2019 (30 m), com o mapa de uso do solo do INEA e com os contornos de quatro obras públicas. Esses cruzamentos não mudam os grupos.</li>
<li><b>O que não entra.</b> Legalidade e licença não foram avaliadas, e não houve visita a campo. Relevo e sombra de inverno podem criar falso alarme na detecção inicial.</li>
<li><b>Referências.</b> Limite, vizinhos e bairros do IBGE (Censo 2022). Unidades de conservação do SIGeo Niterói e do INEA. Cursos d'água do Mapa 6 da Prefeitura (2019); a distância é em planta e não indica impacto. Água mascarada com ESA WorldCover 2021 e lagoas do Overture Maps, © OpenStreetMap contributors. Imagens: Copernicus Sentinel, dados modificados, via Earth Search na AWS. Conferência: Mosaico 2019 do SIGeo Niterói e Esri World Imagery (Esri, Vantor). Consulta em 01–02/01/2027.</li>
<li><b>Links das fontes.</b> {links}.</li>
</ul>
<p class="mut sm">Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia</p>
<p class="mut sm">Exercício acadêmico, sem responsabilidade técnica. A lista mostra onde as imagens indicam construções e não acusa ninguém.</p>
</div></div></section>
<dialog id="zoom" aria-label="Imagem ampliada"><button type="button" aria-label="Fechar">✕</button><img alt=""></dialog>
<script src="idioma/estudo-sensoriamento.js{V}"></script>
<script src="idioma.js?v=7"></script>
<script>
{{
const $=i=>document.getElementById(i),BASE="{REL}/web/",V="{V}";
const NOMES={{depois_2026:"Inverno de 2026",manchas:"Construções confirmadas",diferenca:"Diferença de NDVI"}};
document.querySelectorAll('.seg button').forEach(b=>b.addEventListener('click',()=>{{
  const k=b.dataset.k;$('over').src=BASE+k+'.jpg'+V;$('hud').textContent=NOMES[k];
  document.querySelectorAll('.seg button').forEach(o=>o.setAttribute('aria-pressed',String(o===b)));
  document.querySelectorAll('[data-leg]').forEach(l=>l.hidden=l.dataset.leg!==k);
}}));
$('arraste').addEventListener('input',e=>{{const v=e.target.value;$('over').style.clipPath=`inset(0 0 0 ${{v}}%)`;$('linha').style.left=$('bola').style.left=v+'%'}});
const z=$('zoom'),zi=z.querySelector('img');
document.querySelectorAll('[data-zoom]').forEach(a=>a.addEventListener('click',e=>{{e.preventDefault();zi.src=a.href;zi.alt=a.querySelector('img').alt;z.showModal()}}));
z.addEventListener('click',e=>{{if(e.target!==zi)z.close()}});
// no celular o botão de idioma fica abaixo do topo, em vez de flutuar sobre os mapas
const idi=document.querySelector('[aria-label="Idioma / Language"]'),estreito=matchMedia('(max-width:720px)');
const ajusta=()=>{{if(!idi)return;if(estreito.matches){{idi.style.cssText+=';position:static;display:flex;width:max-content;margin:-8px 0 14px auto;box-shadow:none';document.querySelector('.nav').after(idi)}}else{{idi.style.display='inline-flex';idi.style.width=''}}}};
ajusta();estreito.addEventListener('change',ajusta);
}}
</script>
{goat}</body>
</html>
"""
with open(os.path.join(REPO, "estudo-sensoriamento.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
exec(open(os.path.join(os.path.dirname(__file__), "sensoriamento_4_traducao.py"), encoding="utf-8").read())
print("pagina e zip prontos", os.path.getsize(ZIP) // 1e6, "MB")
