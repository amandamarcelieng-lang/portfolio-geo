# Passo 3: projeto QGIS e pranchas A3, no mesmo padrão das pranchas do estudo de emergência.
# O layout de referência é lido do próprio projeto da emergência e os textos/camadas são trocados.
import glob, json, os, re, tempfile, zipfile
from osgeo import ogr, osr, gdal
from qgis.core import *
from qgis.PyQt.QtCore import QRectF, QSize, Qt
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtXml import QDomDocument

app = QgsApplication([], False)
app.initQgis()
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EST = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi")
QDIR = os.path.join(EST, "qgis")
DADOS = os.path.join(QDIR, "dados")
WEB = os.path.join(EST, "web")
os.makedirs(WEB, exist_ok=True)
R = json.load(open(os.path.join(DADOS, "resumo.json"), encoding="utf-8"))
REF = os.path.join(DADOS, "referencia.gpkg")
MAN = os.path.join(DADOS, "manchas.gpkg")
NOME = "AmandaRodrigues_SR_Prancha%s.pdf"


def br(v, casas=1):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---- pontos numerados: grupo 1 (mudança mais evidente) e manchas em obra pública ----
ds = ogr.Open(MAN, 1)
for velha in ("top10", "numeros"):
    if ds.GetLayerByName(velha):
        ds.DeleteLayer(velha)
sr = ds.GetLayerByName("manchas").GetSpatialRef()
pt = ds.CreateLayer("numeros", sr, ogr.wkbPoint)
pt.CreateField(ogr.FieldDefn("id", ogr.OFTInteger))
pt.CreateField(ogr.FieldDefn("obra", ogr.OFTInteger))
G1 = []
for f in ds.GetLayerByName("manchas"):
    if f["grupo"] == 1:
        G1.append((f.items(), f.GetGeometryRef().GetEnvelope()))
    em_obra = (f["obra_publica_pct"] or 0) >= 50
    if f["grupo"] == 1 or em_obra:
        n = ogr.Feature(pt.GetLayerDefn())
        n["id"] = f["id"]
        n["obra"] = 1 if em_obra else 0
        n.SetGeometry(f.GetGeometryRef().PointOnSurface())
        pt.CreateFeature(n)
# afasta os números que ficariam um em cima do outro no mapa (menos de 400 m = 5 mm na escala)
pts = [f for f in pt]
for _ in range(20):
    for a in pts:
        for b in pts:
            ga, gb = a.GetGeometryRef(), b.GetGeometryRef()
            dx, dy = gb.GetX() - ga.GetX(), gb.GetY() - ga.GetY()
            d = (dx * dx + dy * dy) ** 0.5
            if a.GetFID() < b.GetFID() and d < 400:
                ux, uy = (dx / d, dy / d) if d else (1.0, 0.0)
                k = (400 - d) / 2 + 1
                for f, sinal in ((a, -1), (b, 1)):
                    g = f.GetGeometryRef().Clone()
                    g.SetPoint_2D(0, g.GetX() + sinal * ux * k, g.GetY() + sinal * uy * k)
                    f.SetGeometry(g)
for f in pts:
    pt.SetFeature(f)
ds = None
# da maior para a menor (o número já é a posição por área)
G1.sort(key=lambda t: t[0]["id"])
GRUPOS = ((1, "Construção confirmada (sinal mais forte)", "#c0392b", "#8e1b12"),
          (2, "Construção confirmada (demais)", "#f2a33c", "#9a5b0a"))
# manchas com metade ou mais da área dentro de obra pública têm cor própria no mapa; o grupo delas não muda
OBRA_COR, OBRA_BORDA = "#8e44ad", "#5b2c6f"

# ---- estilo de referência (projeto da emergência) ----
tmp = tempfile.mkdtemp()
zipfile.ZipFile(os.path.join(REPO, "estudos", "emergencia-niteroi",
                             "AmandaRodrigues_Emergencia_ProjetoQGIS.zip")).extractall(tmp)
ref = QgsProject()
ref.read(glob.glob(os.path.join(tmp, "**", "*.qgz"), recursive=True)[0])


def modelo(trecho, comeco=False):
    for l in ref.mapLayers().values():
        if (l.name().startswith(trecho) if comeco else trecho in l.name()):
            return l
    raise KeyError(trecho)


qpt = os.path.join(tmp, "modelo.qpt")
ref.layoutManager().layouts()[0].saveAsTemplate(qpt, QgsReadWriteContext())

prj = QgsProject.instance()
prj.setCrs(QgsCoordinateReferenceSystem("EPSG:31983"))
prj.setFilePathStorage(Qgis.FilePathType.Relative)
prj.setFileName(os.path.join(QDIR, "sensoriamento_remoto_niteroi.qgz"))


def vetor(arq, camada, nome, estilo_de=None):
    l = QgsVectorLayer(f"{arq}|layername={camada}", nome, "ogr")
    assert l.isValid(), camada
    if estilo_de is not None:
        l.setRenderer(estilo_de.renderer().clone())
        if estilo_de.labelsEnabled():
            l.setLabeling(estilo_de.labeling().clone())
            l.setLabelsEnabled(True)
    prj.addMapLayer(l)
    return l


def preench(l, fill, borda="#000000", larg=0.2, estilo="solid"):
    l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"color": fill, "outline_color": borda, "outline_width": str(larg), "style": estilo,
         "outline_style": "no" if larg == 0 else "solid"})))
    return l


limite = vetor(REF, "limite", "Limite municipal de Niterói (IBGE, 2022)", modelo("Limite municipal"))
vizinhos = vetor(REF, "vizinhos", "Municípios vizinhos (IBGE)", modelo("Municípios vizinhos (IBGE)", True))
lagoas = vetor(REF, "lagoas", "Lagoas", modelo("Lagoas"))
loc_nit = vetor(REF, "limite", "Localização: Niterói", modelo("Localização: Niterói"))
# localização: Niterói dentro do estado (malha municipal do IBGE)
RJ = os.path.join(DADOS, "localizacao.gpkg")
if os.path.exists(RJ):
    os.remove(RJ)
gdal.VectorTranslate(RJ, os.path.join(REPO, "geoprocessamento", "dados", "rj_municipios_ibge.geojson"), format="GPKG",
                     layerName="rj", srcSRS="EPSG:4674", dstSRS="EPSG:31983", reproject=True, geometryType="PROMOTE_TO_MULTI")
loc_rj = preench(vetor(RJ, "rj", "Localização: municípios do RJ (IBGE)"), "#d5d9de", "#ffffff", 0.1)
alvo = QgsVectorLayer("Point?crs=EPSG:31983", "Localização: posição de Niterói", "memory")
marca = QgsFeature()
marca.setGeometry(next(loc_nit.getFeatures()).geometry().pointOnSurface())
alvo.dataProvider().addFeature(marca)
alvo.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "size": "7", "color": "0,0,0,0", "outline_color": "#b3261e", "outline_width": "0.5"})))
prj.addMapLayer(alvo)
contorno = preench(vetor(REF, "limite", "Contorno de Niterói"), "0,0,0,0", "#3a4653", 0.25)
bairros = preench(vetor(REF, "bairros", "Bairros (Censo 2022)"), "0,0,0,0", "#b9c0c8", 0.15)
uc = [preench(vetor(REF, c, n), "#bfe0c4", "#4f8a63", 0.2) for c, n in
      (("uc_integral", "UC de proteção integral"), ("parnit", "PARNIT"), ("peset", "PESET"))]
uc_linha = [preench(vetor(REF, c, n + " (contorno)"), "0,0,0,0", "#1f6f45", 0.3) for c, n in
            (("uc_integral", "UC de proteção integral"), ("parnit", "PARNIT"), ("peset", "PESET"))]
cursos = vetor(REF, "cursos", "Cursos d'água (Mapa 6, 2019)")
cursos.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#4f8fc4", "width": "0.25"})))
manchas = vetor(MAN, "manchas", "Construções confirmadas sobre áreas com vegetação")
manchas.setSubsetString('"grupo" IN (1, 2)')
manchas.setRenderer(QgsCategorizedSymbolRenderer("""CASE WHEN coalesce("obra_publica_pct", 0) >= 50 THEN 4 ELSE "grupo" END""", [
    QgsRendererCategory(g, QgsFillSymbol.createSimple({"color": cor, "outline_color": borda, "outline_width": "0.25"}), nome)
    for g, nome, cor, borda in GRUPOS + ((4, "Em área de obra pública (construção)", OBRA_COR, OBRA_BORDA),)]))
manchas_c = preench(vetor(MAN, "manchas", "Contorno das construções"), "0,0,0,0", "#ffd60a", 0.35)
manchas_c.setSubsetString('"grupo" IN (1, 2)')
top = vetor(MAN, "numeros", "Números (grupo 1 e obras públicas)")
top.setRenderer(QgsCategorizedSymbolRenderer("obra", [QgsRendererCategory(v, QgsMarkerSymbol.createSimple(
    {"name": "circle", "size": "4.6", "color": fundo, "outline_color": borda, "outline_width": largura}), str(v))
    for v, fundo, borda, largura in ((0, "#ffffff", "#8e1b12", "0.5"), (1, "#ead5f5", OBRA_COR, "0.8"))]))
pal = QgsPalLayerSettings()
pal.fieldName = "id"
pal.placement = Qgis.LabelPlacement.OverPoint
pal.quadOffset = Qgis.LabelQuadrantPosition.Over
fmt = QgsTextFormat()
fmt.setFont(QFont("Inter", 7, QFont.Bold))
fmt.setSize(7)
fmt.setColor(QColor("#15202a"))
pal.setFormat(fmt)
pal.displayAll = True
top.setLabeling(QgsVectorLayerSimpleLabeling(pal))
top.setLabelsEnabled(True)


# camadas do cruzamento (passo 2c): ficam no projeto, desligadas, e não entram nas pranchas
CTX = os.path.join(DADOS, "contexto.gpkg")
for camada_ctx, nome_ctx, cor in (("vegetacao_nativa_2019", "Vegetação nativa em 2019 (MapBiomas, 30 m)", "#1b7837"),
                                  ("vegetacao_nativa", "Vegetação nativa (INEA, 1:25.000)", "#5a9e6f"),
                                  ("obras_publicas", "Obras públicas (OpenStreetMap; pista da UFF traçada)", "#8e44ad")):
    l = preench(vetor(CTX, camada_ctx, nome_ctx), "0,0,0,0", cor, 0.4)
    prj.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(False)


def raster(arq, nome):
    l = QgsRasterLayer(os.path.join(DADOS, arq), nome)
    assert l.isValid(), arq
    prj.addMapLayer(l)
    return l


rgb19 = raster("rgb_2019.tif", "Sentinel-2 cor verdadeira, inverno de 2019")
rgb26 = raster("rgb_2026.tif", "Sentinel-2 cor verdadeira, inverno de 2026")
for l in (rgb19, rgb26):
    l.setContrastEnhancement(QgsContrastEnhancement.NoEnhancement)
dif = raster("diferenca_ndvi.tif", "Diferença de NDVI (2024–2026 menos 2019–2021)")
fs = QgsColorRampShader(-1, 1)
fs.setColorRampType(QgsColorRampShader.Discrete)
fs.setColorRampItemList([
    QgsColorRampShader.ColorRampItem(-0.20, QColor("#b3261e"), "Queda de 0,20 ou mais"),
    QgsColorRampShader.ColorRampItem(-0.10, QColor("#f0a37c"), "Queda de 0,10 a 0,20"),
    QgsColorRampShader.ColorRampItem(0.10, QColor("#f3f2ec"), "Pouca mudança (até 0,10)"),
    QgsColorRampShader.ColorRampItem(float("inf"), QColor("#5a9e6f"), "Ganho de mais de 0,10")])
sh = QgsRasterShader()
sh.setRasterShaderFunction(fs)
dif.setRenderer(QgsSingleBandPseudoColorRenderer(dif.dataProvider(), 1, sh))


def carregar(nome):
    lay = QgsPrintLayout(prj)
    lay.initializeDefaults()
    doc = QDomDocument()
    doc.setContent(open(qpt, encoding="utf-8").read())
    lay.loadFromTemplate(doc, QgsReadWriteContext(), True)
    lay.setName(nome)
    prj.layoutManager().addLayout(lay)
    return lay


def itens(lay, cls):
    return [i for i in lay.items() if isinstance(i, cls)]


def em(lay, cls, x, y):
    for i in itens(lay, cls):
        p = i.positionWithUnits()
        if abs(p.x() - x) < 1.6 and abs(p.y() - y) < 1.6:
            return i
    raise KeyError((cls.__name__, x, y))


def texto(lay, x, y, t):
    em(lay, QgsLayoutItemLabel, x, y).setText(t)


FONTES = ("Fontes: Copernicus Sentinel-2 L2A, invernos de 2019 a 2026 (Earth Search/AWS; contém dados Copernicus modificados); "
          "ESA WorldCover 10 m, 2021 (água); IBGE, Censo 2022 (limite, vizinhos e bairros) e malha municipal do RJ (localização); SIGeo Niterói e INEA "
          "(unidades de conservação); MapBiomas Coleção 11, 2019 (CC BY 4.0) e INEA, 1:25.000 (vegetação nativa); Prefeitura de Niterói, Mapa 6, 2019 (cursos d'água); Overture Maps, © OpenStreetMap contributors (lagoas); contorno da pista da UFF e conferência das manchas: Esri World Imagery (Esri, Vantor), 2025 e 2026, e SIGeo, Mosaico 2019. Consulta em 01/01/2027.")


def montar(num, nome, titulo, camadas, legenda, linhas, notas):
    lay = carregar(nome)
    texto(lay, 12, 10, titulo)
    mapa = em(lay, QgsLayoutItemMap, 18, 25)
    mapa.setLayers(camadas)
    mapa.setKeepLayerSet(True)
    loc = em(lay, QgsLayoutItemMap, 299, 106)
    loc.setLayers([alvo, loc_nit, loc_rj])
    loc.setKeepLayerSet(True)
    loc.setBackgroundColor(QColor("#ffffff"))
    estado = loc_rj.extent()
    estado.scale(1.06)
    loc.zoomToExtent(estado)
    texto(lay, 361, 107, "Estado do Rio de\nJaneiro, em cinza,\npor município.\n\nNiterói em vermelho,\ndentro do círculo.")
    leg = itens(lay, QgsLayoutItemLegend)[0]
    leg.setAutoUpdateModel(False)
    raiz = leg.model().rootGroup()
    raiz.clear()
    for camada, rotulo in legenda:
        no = raiz.addLayer(camada)
        no.setCustomProperty("legend/title-label", rotulo)
        if camada == dif:
            # sem a linha "Band 1 (Gray)": ficam só as quatro classes
            QgsMapLayerLegendUtils.setLegendNodeOrder(no, [1, 2, 3, 4])
            leg.model().refreshLayerLegend(no)
    leg.updateLegend() if hasattr(leg, "updateLegend") else None
    leg.adjustBoxSize()
    for (y, (rot, val)) in zip((166.5, 172.7, 178.9, 185.1), linhas):
        texto(lay, 299, y, rot)
        texto(lay, 377, y, val)
    texto(lay, 299, 203, notas)
    texto(lay, 303, 251, "VEGETAÇÃO EM NITERÓI · ESTUDO")
    texto(lay, 303, 258, f"Prancha {num}/03 · A3 · Escala 1:75.000 · Janeiro/2027\n"
                         "Projeção UTM, fuso 23S · Datum SIRGAS 2000 (EPSG:31983)\n"
                         "Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia")
    texto(lay, 303, 273, "EXERCÍCIO ACADÊMICO, sem ART/TRT. NÃO É DENÚNCIA.\n"
                         "Queda de NDVI não prova supressão nem irregularidade.")
    rod = em(lay, QgsLayoutItemLabel, 18, 273)
    rod.setText(FONTES)
    rod.attemptResize(QgsLayoutSize(274, 13))
    return lay


NOTAS = ("Antes: mediana do NDVI nos invernos de 2019 a 2021. Depois: 2024 a 2026.\n"
         "Mancha: NDVI antes de 0,50 ou mais, queda de 0,20 ou mais, ainda baixo em 2025 e em 2026, "
         "com pelo menos 0,25 ha. Pixel de 10 m.")
def grupo_txt(g):
    d = R["grupos"][str(g)]
    return f"{d['manchas']} · {br(d['ha'])} ha"


NOTAS_G = (f"Das {R['manchas']} manchas de queda de NDVI detectadas pelo Sentinel-2, {R['validas']['manchas']} têm construção ou obra confirmada em alta resolução e entram no mapa e nos totais. "
           f"As {R['grupos']['3']['manchas']} sem construção visível (solo exposto, pátio, vegetação seca ou grama sintética) ficam fora.\n"
           "Grupo 1: índice não voltou a subir e resiste a corte mais exigente. Grupo 2: demais construções confirmadas.\n"
           "Não é denúncia: estar em proteção integral no mapa não significa irregularidade.\n"
           f"Roxo: {sum(len(o['dentro']) for o in R['obras'])} construções com metade ou mais da área em obra pública; o grupo delas não muda.\n"
           f"{len(R['nativa']['ambos'])} construções têm metade ou mais da área sobre vegetação nativa no MapBiomas 2019 e no INEA.")
p1 = montar("01", "Prancha 01 - Onde mudou", "ONDE HOUVE CONSTRUÇÃO SOBRE VEGETAÇÃO  ·  2019–2026",
            [top, manchas] + uc_linha + [cursos, lagoas, bairros, contorno] + uc + [limite, vizinhos],
            [(manchas, "Construções (número: grupo 1 ou obra)"),
             (uc[0], "Unidade de proteção integral"), (bairros, "Bairros (Censo 2022)"), (cursos, "Cursos d'água"), (lagoas, "Lagoas"),
             (vizinhos, "Municípios vizinhos (IBGE)")],
            [("1 · Sinal mais forte no satélite", grupo_txt(1)),
             ("2 · Demais construções confirmadas", grupo_txt(2)),
             ("Total de construções confirmadas", f"{R['validas']['manchas']} · {br(R['validas']['ha'])} ha"),
             ("Fora do mapa (sem construção)", grupo_txt(3))], NOTAS_G)

a = gdal.Open(os.path.join(DADOS, "diferenca_ndvi.tif")).ReadAsArray()
v = a[a != -9999]
R["dif_ha"] = {"queda_020": round(float((v <= -0.20).sum()) / 100, 2),
               "queda_010_020": round(float(((v > -0.20) & (v <= -0.10)).sum()) / 100, 2),
               "estavel": round(float(((v > -0.10) & (v <= 0.10)).sum()) / 100, 2),
               "ganho": round(float((v > 0.10).sum()) / 100, 2)}
json.dump(R, open(os.path.join(DADOS, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
p2 = montar("02", "Prancha 02 - Diferença de NDVI", "QUANTO MUDOU  ·  NDVI DE 2024–2026 MENOS O DE 2019–2021",
            uc_linha + [lagoas, contorno, dif, limite, vizinhos],
            [(dif, "Diferença de NDVI"), (uc_linha[0], "Unidade de proteção integral"),
             (lagoas, "Lagoas"), (vizinhos, "Municípios vizinhos (IBGE)")],
            [("Queda de 0,20 ou mais", br(R["dif_ha"]["queda_020"], 0) + " ha"),
             ("Queda de 0,10 a 0,20", br(R["dif_ha"]["queda_010_020"], 0) + " ha"),
             ("Pouca mudança", br(R["dif_ha"]["estavel"], 0) + " ha"),
             ("Ganho de mais de 0,10", br(R["dif_ha"]["ganho"], 0) + " ha")],
            "Todos os pixels de terra firme, sem filtro de tamanho, de persistência nem de vegetação anterior. "
            "Por isso a queda aqui soma muito mais que as manchas da prancha 01. Lagoas ficam de fora.")

# ---- prancha 03: antes e depois das 10 maiores ----
p3 = carregar("Prancha 03 - Antes e depois")
manter = [em(p3, QgsLayoutItemShape, 6, 6), em(p3, QgsLayoutItemShape, 12, 10), em(p3, QgsLayoutItemLabel, 12, 10)]
for it in list(p3.items()):
    if isinstance(it, QgsLayoutItem) and not isinstance(it, QgsLayoutItemPage) and it not in manter:
        p3.removeLayoutItem(it)
for it in manter[1:]:
    it.attemptResize(QgsLayoutSize(396, 11))
manter[2].setText("ANTES E DEPOIS  ·  GRUPO 1: CONSTRUÇÕES COM SINAL MAIS FORTE  ·  2019 E 2026")


def rotulo(lay, t, x, y, w, h, tam=7.5, neg=False, cor="#15202a"):
    it = QgsLayoutItemLabel(lay)
    f = QgsTextFormat()
    f.setFont(QFont("Inter", 8, QFont.Bold if neg else QFont.Normal))
    f.setSize(tam)
    f.setColor(QColor(cor))
    it.setTextFormat(f)
    it.setText(t)
    lay.addLayoutItem(it)
    it.attemptMove(QgsLayoutPoint(x, y))
    it.attemptResize(QgsLayoutSize(w, h))
    return it


CHIPS = {}
assert len(G1) <= 20, "a grade da prancha 03 tem 20 posições"
LW, LH = 47.5, 40.0
for i, (p, env) in enumerate(G1):
    col, lin = i % 4, i // 4
    x0, y0 = 12 + col * 100.0, 25 + lin * 49.0
    uc_txt = f" · UC {br(p['uc_integral_pct'], 0)}%" if p["uc_integral_pct"] else ""
    rotulo(p3, f"{p['id']} · {p['bairro']} · {br(p['area_ha'], 2)} ha{uc_txt}", x0, y0, 97, 4.5, 7.2, True)
    cx, cy = (env[0] + env[1]) / 2, (env[2] + env[3]) / 2
    larg = max(330.0, 1.8 * (env[1] - env[0]), 1.8 * (env[3] - env[2]) * LW / LH)
    alt = larg * LH / LW
    for k, (ano, rgb) in enumerate((("2019", rgb19), ("2026", rgb26))):
        x, y = x0 + k * (LW + 1.5), y0 + 5
        m = QgsLayoutItemMap(p3)
        p3.addLayoutItem(m)
        m.attemptMove(QgsLayoutPoint(x, y))
        m.attemptResize(QgsLayoutSize(LW, LH))
        m.setLayers([manchas_c, rgb, limite, vizinhos])
        m.setKeepLayerSet(True)
        m.setBackgroundColor(QColor("#dcebf5"))
        m.setFrameEnabled(True)
        m.setExtent(QgsRectangle(cx - larg / 2, cy - alt / 2, cx + larg / 2, cy + alt / 2))
        r = rotulo(p3, ano, x + 0.8, y + LH - 4.8, 9, 4, 7, True, "#ffffff")
        r.setBackgroundEnabled(True)
        r.setBackgroundColor(QColor(15, 23, 42, 190))
        CHIPS[(p["id"], ano)] = QRectF(x, y, LW, LH)
rotulo(p3, "Contorno amarelo: mancha detectada. Mesmo realce de cor nas duas datas (mediana das cenas sem nuvem de cada inverno).\n"
           "Não é denúncia: a imagem de 10 m mostra que algo mudou, não a causa, a licença nem o responsável. Sem ART/TRT.\n"
           "Amanda M. P. Rodrigues, estudante de Engenharia · Prancha 03/03 · Janeiro/2027 · Contém dados Copernicus Sentinel modificados.",
       12, 273, 396, 11, 7)

# ---- páginas só com o mapa, para o comparador do site ----
ext = em(p1, QgsLayoutItemMap, 18, 25).extent()
WEBS = {"antes_2019": [manchas_c, contorno, rgb19, limite, vizinhos],
        "depois_2026": [manchas_c, contorno, rgb26, limite, vizinhos],
        "manchas": [top, manchas] + uc_linha + [cursos, lagoas, bairros, contorno] + uc + [limite, vizinhos],
        "diferenca": uc_linha + [lagoas, contorno, dif, limite, vizinhos]}
web_layouts = {}
for nome, camadas in WEBS.items():
    lay = QgsPrintLayout(prj)
    lay.initializeDefaults()
    lay.setName("Web - " + nome)
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(274, 240))
    m = QgsLayoutItemMap(lay)
    lay.addLayoutItem(m)
    m.attemptMove(QgsLayoutPoint(0, 0))
    m.attemptResize(QgsLayoutSize(274, 240))
    m.setLayers(camadas)
    m.setKeepLayerSet(True)
    m.setBackgroundColor(QColor("#dcebf5"))
    m.setExtent(ext)
    prj.layoutManager().addLayout(lay)
    web_layouts[nome] = lay

# ---- exportar ----
for num, nome, lay in (("01", "OndeMudou", p1), ("02", "DiferencaNDVI", p2), ("03", "AntesDepois", p3)):
    ex = QgsLayoutExporter(lay)
    s = QgsLayoutExporter.PdfExportSettings()
    s.dpi = 300
    assert ex.exportToPdf(os.path.join(EST, NOME % (num + "_" + nome)), s) == QgsLayoutExporter.Success
    s = QgsLayoutExporter.ImageExportSettings()
    s.dpi = 85
    assert ex.exportToImage(os.path.join(EST, (NOME % (num + "_" + nome))[:-4] + ".jpg"), s) == QgsLayoutExporter.Success
for nome, lay in web_layouts.items():
    s = QgsLayoutExporter.ImageExportSettings()
    s.dpi = 1400 / 274 * 25.4
    assert QgsLayoutExporter(lay).exportToImage(os.path.join(WEB, nome + ".jpg"), s) == QgsLayoutExporter.Success
for velho in glob.glob(os.path.join(WEB, "mancha[0-9]*.jpg")):
    os.remove(velho)
ex = QgsLayoutExporter(p3)
for (i, ano), r in CHIPS.items():
    img = ex.renderRegionToImage(r, QSize(), 220)
    assert img.save(os.path.join(WEB, f"mancha{i:02d}_{ano}.jpg"), "JPG", 88)

assert prj.write()

# ---- limpar nome de usuário e autoria automática gravados pelo QGIS ----
arq = prj.fileName()
z = zipfile.ZipFile(arq)
partes = {n: z.read(n) for n in z.namelist()}
z.close()
for n in list(partes):
    if n.endswith(".qgs"):
        s = partes[n].decode("utf-8")
        s = re.sub(r'\ssaveUser(Full)?="[^"]*"', "", s)
        s = re.sub(r"<author>[^<]*</author>", "<author>Amanda M. P. Rodrigues</author>", s)
        # as listas de camadas dos layouts guardam o caminho completo: vira relativo
        for raiz in (QDIR.replace("/", "\\"), QDIR.replace("\\", "/")):
            s = s.replace(raiz + "\\", "./").replace(raiz + "/", "./")
        s = re.sub(r"\./dados\\", "./dados/", s)
        print("caminhos absolutos no projeto:", len(re.findall(r"[A-Za-z]:[\\/]+Users", s)))
        partes[n] = s.encode("utf-8")
with zipfile.ZipFile(arq, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in partes.items():
        if not n.endswith(".qgd"):
            z.writestr(n, b)
print("pranchas prontas")
