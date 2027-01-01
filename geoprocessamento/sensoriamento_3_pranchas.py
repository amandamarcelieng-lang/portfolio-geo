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


# ---- pontos numerados das 10 maiores ----
ds = ogr.Open(MAN, 1)
if ds.GetLayerByName("top10"):
    ds.DeleteLayer("top10")
sr = ds.GetLayerByName("manchas").GetSpatialRef()
pt = ds.CreateLayer("top10", sr, ogr.wkbPoint)
pt.CreateField(ogr.FieldDefn("id", ogr.OFTInteger))
TOP = []
for f in ds.GetLayerByName("manchas"):
    if f["id"] <= 10:
        TOP.append((f.items(), f.GetGeometryRef().GetEnvelope()))
        n = ogr.Feature(pt.GetLayerDefn())
        n["id"] = f["id"]
        n.SetGeometry(f.GetGeometryRef().PointOnSurface())
        pt.CreateFeature(n)
ds = None
TOP.sort(key=lambda t: t[0]["id"])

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
manchas = preench(vetor(MAN, "manchas", "Queda persistente de vegetação"), "#c0392b", "#8e1b12", 0.25)
manchas_c = preench(vetor(MAN, "manchas", "Contorno das manchas"), "0,0,0,0", "#ffd60a", 0.35)
top = vetor(MAN, "top10", "10 maiores (número = posição)")
top.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "size": "4.6", "color": "#ffffff", "outline_color": "#8e1b12", "outline_width": "0.5"})))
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
          "(unidades de conservação); Prefeitura de Niterói, Mapa 6, 2019 (cursos d'água); Overture Maps, © OpenStreetMap contributors (lagoas). Consulta em 01/01/2027.")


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
    texto(lay, 303, 251, "ÁREAS A VISTORIAR EM NITERÓI")
    texto(lay, 303, 258, f"Prancha {num}/03 · A3 · Escala 1:75.000 · Janeiro/2027\n"
                         "Projeção UTM, fuso 23S · Datum SIRGAS 2000 (EPSG:31983)\n"
                         "Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia")
    texto(lay, 303, 273, "EXERCÍCIO ACADÊMICO. Sem responsabilidade técnica, sem ART/TRT.\n"
                         "Queda de NDVI não prova supressão: exige vistoria.")
    rod = em(lay, QgsLayoutItemLabel, 18, 273)
    rod.setText(FONTES)
    rod.attemptResize(QgsLayoutSize(274, 11))
    return lay


NOTAS = ("Antes: mediana do NDVI nos invernos de 2019 a 2021. Depois: 2024 a 2026.\n"
         "Mancha: NDVI antes de 0,50 ou mais, queda de 0,20 ou mais, ainda baixo em 2025 e em 2026, "
         "com pelo menos 0,25 ha. Pixel de 10 m.")
p1 = montar("01", "Prancha 01 - Onde vistoriar", "ONDE VISTORIAR  ·  VEGETAÇÃO QUE CAIU E NÃO VOLTOU (2019–2026)",
            [top, manchas] + uc_linha + [cursos, lagoas, bairros, contorno] + uc + [limite, vizinhos],
            [(top, "10 maiores (número = posição)"), (manchas, "Queda persistente de vegetação"),
             (uc[0], "Unidade de proteção integral"), (bairros, "Bairros (Censo 2022)"), (cursos, "Cursos d'água"), (lagoas, "Lagoas"),
             (vizinhos, "Municípios vizinhos (IBGE)")],
            [("Área com vegetação em 2019–2021", br(R["vegetada_antes_ha"], 0) + " ha"),
             ("Manchas com queda persistente", str(R["manchas"])),
             ("Área somada das manchas", br(R["manchas_ha"]) + " ha"),
             ("As 10 maiores somam", br(R["top10_ha"]) + " ha")], NOTAS)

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
manter[2].setText("ANTES E DEPOIS  ·  AS 10 MAIORES MANCHAS  ·  INVERNOS DE 2019 E 2026")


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
LW, LH = 76.0, 51.0
for i, (p, env) in enumerate(TOP):
    col, grupo = i % 5, i // 5
    x, y0 = 12 + col * 80.0, 25 + grupo * 121.0
    rotulo(p3, f"{p['id']} · {p['bairro']} · {br(p['area_ha'], 2)} ha", x, y0, LW, 5, 7.5, True)
    cx, cy = (env[0] + env[1]) / 2, (env[2] + env[3]) / 2
    larg = max(450.0, 1.8 * (env[1] - env[0]), 1.8 * (env[3] - env[2]) * LW / LH)
    alt = larg * LH / LW
    for k, (ano, rgb) in enumerate((("2019", rgb19), ("2026", rgb26))):
        y = y0 + 6 + k * (LH + 6.5)
        m = QgsLayoutItemMap(p3)
        p3.addLayoutItem(m)
        m.attemptMove(QgsLayoutPoint(x, y))
        m.attemptResize(QgsLayoutSize(LW, LH))
        m.setLayers([manchas_c, rgb, limite, vizinhos])
        m.setKeepLayerSet(True)
        m.setBackgroundColor(QColor("#dcebf5"))
        m.setFrameEnabled(True)
        m.setExtent(QgsRectangle(cx - larg / 2, cy - alt / 2, cx + larg / 2, cy + alt / 2))
        rotulo(p3, ano, x + 1.5, y + LH + 0.4, 30, 4.5, 7, False, "#4a5868")
        CHIPS[(p["id"], ano)] = QRectF(x, y, LW, LH)
rotulo(p3, "Contorno amarelo: mancha detectada. Mesmo realce de cor nas duas datas (mediana das cenas sem nuvem de cada inverno).\n"
           "Exercício acadêmico, sem ART/TRT. A imagem de 10 m mostra que algo mudou, não a causa. "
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
for num, nome, lay in (("01", "OndeVistoriar", p1), ("02", "DiferencaNDVI", p2), ("03", "AntesDepois", p3)):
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
ex = QgsLayoutExporter(p3)
for (i, ano), r in CHIPS.items():
    img = ex.renderRegionToImage(r, QSize(), 180)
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
