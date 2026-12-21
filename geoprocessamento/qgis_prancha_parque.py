"""Prancha das rotas A, B e C com o Parque Estadual da Serra da Tiririca, no mesmo padrão da prancha das rotas.
Uso (Python do QGIS): python-qgis-ltr.bat qgis_prancha_parque.py   (precisa de internet)"""
import os, pathlib, shutil, urllib.request
from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QImage

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
QG = EST / "qgis-parque"
QG.mkdir(exist_ok=True)
DADOS = AQUI / "dados"
# copia as fontes para a pasta do projeto, para o .qgz abrir sozinho
for fonte in [EST / "arcgis" / "coletor_itaipu.gpkg", DADOS / "alternativa_C.geojson", DADOS / "limite_niteroi.geojson",
              *(DADOS / "sigeo" / f"{x}.geojson" for x in ("rede_existente", "fmp_lagunas", "ete"))]:
    shutil.copy(fonte, QG / fonte.name)
GPKG = str(QG / "coletor_itaipu.gpkg")
app = QgsApplication([], True)
app.initQgis()
P = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:31983")
P.setCrs(crs)
P.writeEntryBool("Paths", "/Absolute", False)
TINTA, SUAVE, VERDE, ROSA, AZUL = "#14202b", "#5b6b7a", "#0a7d4f", "#e0245e", "#1d4ed8"


def ler(nome, titulo):
    l = QgsVectorLayer(f"{GPKG}|layername={nome}", titulo, "ogr")
    assert l.isValid(), nome
    return l


def uniao(l):
    return QgsGeometry.unaryUnion([f.geometry() for f in l.getFeatures()])


def nova(arquivo, titulo, tipo, feicoes):
    mem = QgsVectorLayer(f"{tipo}?crs=EPSG:31983&field=nome:string", arquivo, "memory")
    for g, t in feicoes:
        f = QgsFeature(mem.fields()); f.setGeometry(g); f["nome"] = t
        mem.dataProvider().addFeature(f)
    o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"
    r = QgsVectorFileWriter.writeAsVectorFormatV3(mem, str(QG / f"{arquivo}.gpkg"), P.transformContext(), o)
    assert r[0] == QgsVectorFileWriter.NoError, r
    return QgsVectorLayer(str(QG / f"{arquivo}.gpkg"), titulo, "ogr")


def traco(l, cor, w, pontilhado=None):
    p = {"line_color": cor, "line_width": str(w), "capstyle": "round", "joinstyle": "round"}
    if pontilhado:
        p.update({"use_custom_dash": "1", "customdash": pontilhado, "capstyle": "flat"})
    l.renderer().setSymbol(QgsLineSymbol.createSimple(p))


def area(l, cor):
    l.renderer().setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_style": "no"}))


def formato(tam, cor=TINTA, neg=False):
    f = QFont("Segoe UI"); f.setBold(neg)
    t = QgsTextFormat(); t.setFont(f); t.setSize(tam); t.setColor(QColor(cor))
    return t


def rotular(l, tam, cor=TINTA):
    s = QgsPalLayerSettings(); s.fieldName = "nome"; s.autoWrapLength = 0; s.wrapChar = "|"
    t = formato(tam, cor, True)
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(1.2); b.setColor(QColor("white")); t.setBuffer(b)
    s.setFormat(t); s.placement = Qgis.LabelPlacement.OverPoint; s.displayAll = True
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


ruas, lagoa = ler("vias", "Ruas"), ler("lagoa", "Lagoa")
faixa, rios = ler("app_30m", "Faixa de 30 m (APP, premissa)"), ler("cursos_dagua", "Curso d'água")
a, b = ler("alternativa_A", "A: menor caminho"), ler("alternativa_B", "B: reduz o trecho em APP")
c = QgsVectorLayer(str(QG / "alternativa_C.geojson"), "C: multicritério (AHP)", "ogr")
assert c.isValid()
c.setCrs(crs)
ga, gb = uniao(a).mergeLines(), uniao(b).mergeLines()

traco(ruas, "#dde3ea", .14); traco(rios, "#7cc0ff", .3); area(lagoa, "#cfe6fb"); area(faixa, "52,199,89,45")
# onde as rotas coincidem: B larga por baixo, C no meio, A tracejada por cima
traco(b, VERDE, 2.2); traco(c, AZUL, 1.1); traco(a, ROSA, .5, "2.4;1.6")

inicio, fim = gb.interpolate(0).asPoint(), gb.interpolate(gb.length()).asPoint()
if inicio.y() < fim.y():
    inicio, fim = fim, inicio
pontos = nova("pontos_v2", "Início e fim das rotas (assumidos)", "Point",
              [(QgsGeometry.fromPointXY(inicio), ""), (QgsGeometry.fromPointXY(fim), "")])
pontos.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#ffffff", "outline_color": TINTA,
                                                          "outline_width": "0.8", "size": "3.4"}))
# onde as rotas se separam mais: o ponto de B mais distante de A
amostras = [gb.interpolate(d).asPoint() for d in range(0, int(gb.length()), 20)]
longe = max(amostras, key=lambda p: ga.distance(QgsGeometry.fromPointXY(p)))
P_ = QgsGeometry.fromPointXY
textos = nova("textos_v2", "Anotações", "Point", [
    (P_(QgsPointXY(inicio.x() + 40, inicio.y() + 130)), "INÍCIO (PV-01)"),
    (P_(QgsPointXY(fim.x() - 330, fim.y() + 40)), "ETE Itaipu"),
    (P_(QgsPointXY(inicio.x() + 1150, inicio.y() + 230)), "Estrada Francisco da Cruz Nunes"),
    (P_(QgsPointXY(longe.x() - 250, longe.y())), "Desvio da|rota B"),
])
textos.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
rotular(textos, 9)

def sigeo(arq, titulo):
    l = QgsVectorLayer(str(QG / f"{arq}.geojson"), titulo, "ogr")
    assert l.isValid(), arq
    l.setCrs(crs)
    return l


rede = sigeo("rede_existente", "Rede de esgoto existente (SIGeo)")
fmp = sigeo("fmp_lagunas", "Faixa marginal de proteção das lagunas (decretos)")
ete = sigeo("ete", "ETE Itaipu (posição oficial)")
ete.setSubsetString("tx_nome = 'ETE Itaipu'")
traco(rede, "#c9b3ee", .22)
fmp.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,150,160,16", "outline_color": "#0096a0", "outline_width": "0.45", "outline_style": "dash"}))
ete.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "square", "color": "#14202b", "outline_color": "#ffffff", "outline_width": "0.5", "size": "3.6"}))

URL = ("https://sinfor.marica.rj.gov.br/server/rest/services/Hosted/Parque_Estadual_Serra_da_Tiririca/"
       "FeatureServer/0/query?where=1%3D1&outFields=name&outSR=4326&f=geojson")
urllib.request.urlretrieve(URL, QG / "peset.geojson")
parque = QgsVectorLayer(str(QG / "peset.geojson"), "Parque Serra da Tiririca (base de Maricá)", "ogr")
assert parque.isValid()
parque.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "120,150,40,60", "outline_color": "#5f7a12", "outline_width": "0.5"}))
tp = QgsCoordinateTransform(parque.crs(), crs, P)
poli = []
for f in parque.getFeatures():
    g_ = QgsGeometry(f.geometry()); g_.transform(tp); poli.append(g_.makeValid())
poli = QgsGeometry.unaryUnion(poli)
linha_c = uniao(c).mergeLines()
cortes = [(nome, uniao(l).intersection(poli)) for nome, l in (("A", a), ("B", b), ("C", c))]
metros = {nome: g_.length() for nome, g_ in cortes}
for _, g_ in cortes:
    g_.convertToMultiType()
dentro = nova("dentro", "Trecho dentro do parque", "MultiLineString", [(g_, "") for _, g_ in cortes if not g_.isEmpty()])
traco(dentro, "#ff3b30", 2.6)
contato = dict(cortes)["C"].centroid()
alvo = nova("contato", "Onde toca o parque", "Point", [(contato, "")])
alvo.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "0,0,0,0", "outline_color": "#ff3b30", "outline_width": "0.9", "size": "8"}))

ordem = [textos, ete, pontos, alvo, dentro, a, c, b, parque, rede, rios, fmp, faixa, ruas, lagoa]
for l in reversed(ordem):
    P.addMapLayer(l)

L = QgsPrintLayout(P); L.initializeDefaults(); L.setName("Rotas A, B e C")
L.pageCollection().page(0).setPageStyleSymbol(QgsFillSymbol.createSimple({"color": "#f2f6fa", "outline_style": "no"}))


def por(i, x, y, w=None, h=None):
    L.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, y))
    if w:
        i.attemptResize(QgsLayoutSize(w, h))
    return i


def cartao(x, y, w, h):
    s = QgsLayoutItemShape(L); s.setShapeType(QgsLayoutItemShape.Rectangle)
    s.setCornerRadius(QgsLayoutMeasurement(3.5))
    s.setSymbol(QgsFillSymbol.createSimple({"color": "#ffffff", "outline_color": "#e3e9f0", "outline_width": "0.3"}))
    por(s, x, y, w, h)


def texto(t, x, y, w, h, tam, cor=TINTA, neg=False):
    i = QgsLayoutItemLabel(L); i.setText(t); i.setTextFormat(formato(tam, cor, neg))
    i.setMarginX(0); i.setMarginY(0)
    por(i, x, y, w, h)


X = 208
m1 = lambda v: f"{v:.1f}".replace(".", ",")
texto("As três rotas e o Parque da Serra da Tiririca", 8, 6, 281, 10, 18, neg=True)
texto("Itaipu, Niterói (RJ) · em vermelho, o traçado que cai dentro do limite usado · triagem com dados públicos", 8, 17, 250, 5, 8.5, SUAVE)
texto("A × B × C × PESET · A4", 250, 9, 40, 5, 7, SUAVE)

cartao(8, 24, 196, 178)
ext = ga.boundingBox(); ext.combineExtentWith(gb.boundingBox()); ext.combineExtentWith(c.extent()); ext.grow(300)
m = QgsLayoutItemMap(L); por(m, 10, 26, 192, 174); m.setCrs(crs); m.zoomToExtent(ext)
m.setLayers(ordem); m.setKeepLayerSet(True); m.setBackgroundColor(QColor("#f7f9fb"))
m.setScale(18000)
norte = QgsLayoutItemPicture(L)
norte.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
por(norte, 189, 33, 9, 12)
texto("N", 192, 28.5, 6, 5, 10, TINTA, True)
g = QgsLayoutItemMapGrid("UTM 23S", m); m.grids().addGrid(g)
g.setStyle(QgsLayoutItemMapGrid.Cross); g.setIntervalX(500); g.setIntervalY(500); g.setCrossLength(2)
g.setLineSymbol(QgsLineSymbol.createSimple({"line_color": "#8593a3", "line_width": "0.15"}))
g.setAnnotationEnabled(True); g.setAnnotationPrecision(0); g.setAnnotationTextFormat(formato(5, SUAVE))
for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Bottom):
    g.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, lado)
g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)
g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Top)
g.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
cartao(159, 188.5, 40, 7)
texto(f"Escala 1:{round(m.scale(), -2):,.0f}".replace(",", ".") + " (A4)", 160, 190, 40, 4, 7, TINTA, True)
e = QgsLayoutItemScaleBar(L); e.setStyle("Single Box"); e.setLinkedMap(m); e.setUnits(QgsUnitTypes.DistanceMeters)
e.setUnitLabel("m"); e.setNumberOfSegments(2); e.setNumberOfSegmentsLeft(0); e.setUnitsPerSegment(250); e.setHeight(1.6)
e.setTextFormat(formato(7)); por(e, 13, 187)

cartao(X, 24, 81, 80)
texto("Detalhe do contato", X + 4, 26.5, 60, 4, 8.5, neg=True)
caixa = contato.boundingBox(); caixa.grow(60)
det = QgsLayoutItemMap(L); por(det, X + 3, 33, 75, 68); det.setCrs(crs); det.zoomToExtent(caixa); det.setScale(1750)
det.setLayers([dentro, a, c, b, parque, rios, faixa, ruas]); det.setKeepLayerSet(True); det.setBackgroundColor(QColor("#f7f9fb"))
det.setFrameEnabled(True); det.setFrameStrokeColor(QColor("#e3e9f0"))
texto(f"Escala 1:{det.scale():,.0f}".replace(",", "."), X + 5, 95, 40, 4, 7, TINTA, True)

cartao(X, 107, 81, 27)
texto("Dentro do limite", X + 4, 109.5, 40, 4, 8.5, neg=True)
for i, (nome, cor) in enumerate((("A", ROSA), ("B", VERDE), ("C", AZUL))):
    texto(f"Rota {nome}", X + 4 + i * 25, 117, 20, 4, 8, cor, True)
    texto(f"{m1(metros[nome])} m", X + 4 + i * 25, 123.5, 22, 6, 12, cor, True)

cartao(X, 137, 81, 43)
texto("Legenda", X + 4, 138.5, 40, 5, 8.5, neg=True)
leg = QgsLayoutItemLegend(L); leg.setAutoUpdateModel(False); r = leg.model().rootGroup(); r.clear()
for l in (dentro, parque, c, b, a, faixa, rios):
    r.addLayer(l)
leg.setTitle(""); leg.setSymbolHeight(2.4); leg.setSymbolWidth(7)
for s_ in (QgsLegendStyle.Symbol, QgsLegendStyle.SymbolLabel):
    st = leg.style(s_); st.setTextFormat(formato(7)); st.setMargin(QgsLegendStyle.Top, .5); leg.setStyle(s_, st)
leg.setBackgroundEnabled(False); por(leg, X + 2, 143)

cartao(X, 183, 81, 19)
texto("Amanda M. Rodrigues", X + 4, 184.5, 40, 4, 8, "#0a84ff", True)
texto("SIRGAS 2000 / UTM 23S · dez/2026 · feito no QGIS\nLimite do parque: servidor de Maricá (não é o oficial do INEA)\n"
      "Exercício de portfólio, sem responsabilidade técnica", X + 4, 189.5, 75, 12, 5.5, SUAVE)

P.layoutManager().addLayout(L)
assert P.write(str(QG / "coletor_parque.qgz"))
x = QgsLayoutExporter(L)
pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
o = QgsLayoutExporter.ImageExportSettings(); o.dpi = 300
png = QG / "prancha.png"
r1 = x.exportToPdf(str(EST / "prancha-parque.pdf"), pdf)
r2 = x.exportToImage(str(png), o)
QImage(str(png)).scaledToWidth(2480, Qt.SmoothTransformation).save(str(AQUI.parent / "img" / "prancha-parque.jpg"), "JPG", 88)
png.unlink()
print("metros", metros, "pdf", r1, "png", r2)
app.exitQgis()
