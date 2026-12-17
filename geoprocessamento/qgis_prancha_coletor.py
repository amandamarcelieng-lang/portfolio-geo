"""Prancha 01/03 do coletor: alternativas de traçado, com dados do SIGeo Niterói.
Uso (Python do QGIS): python-qgis-ltr.bat qgis_prancha_coletor.py"""
import os, pathlib
from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QImage

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
QG = EST / "qgis"
QG.mkdir(exist_ok=True)
GPKG = str(EST / "arcgis" / "coletor_itaipu.gpkg")
app = QgsApplication([], True)
app.initQgis()
P = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:31983")
P.setCrs(crs)
P.writeEntryBool("Paths", "/Absolute", False)
TINTA, SUAVE, VERDE, ROSA, LARANJA = "#14202b", "#5b6b7a", "#0a7d4f", "#e0245e", "#ff9500"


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


ruas, lagoa = ler("vias", "Ruas"), ler("lagoa", "Lagoa e mar")
faixa, rios = ler("app_30m", "Faixa de APP (30 m)"), ler("cursos_dagua", "Curso d'água")
a, b = ler("alternativa_A", "A: menor caminho"), ler("alternativa_B", "B: desvia da APP")
ga, gb, gapp = uniao(a).mergeLines(), uniao(b).mergeLines(), uniao(faixa)
na_app = nova("b_na_app", "Trecho da rota B dentro da APP", "MultiLineString", [(gb.intersection(gapp), "")])

traco(ruas, "#dde3ea", .14); traco(rios, "#7cc0ff", .3); area(lagoa, "#cfe6fb"); area(faixa, "52,199,89,45")
traco(a, ROSA, .8, "2.4;1.6"); traco(b, VERDE, 1.5); traco(na_app, LARANJA, 1.5)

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
    (P_(QgsPointXY(fim.x() + 210, fim.y() - 40)), "ETE Itaipu"),
    (P_(QgsPointXY(inicio.x() + 1150, inicio.y() + 230)), "Estrada Francisco da Cruz Nunes"),
    (P_(QgsPointXY(longe.x() - 290, longe.y())), "Aqui a B sai|do caminho curto|para fugir da APP"),
])
textos.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
rotular(textos, 9)

def sigeo(arq, titulo):
    l = QgsVectorLayer(str(AQUI / "dados" / "sigeo" / f"{arq}.geojson"), titulo, "ogr")
    assert l.isValid(), arq
    l.setCrs(crs)
    return l


rede = sigeo("rede_existente", "Rede de esgoto existente (SIGeo)")
fmp = sigeo("fmp_lagunas", "Faixa oficial da laguna (decreto)")
ete = sigeo("ete", "ETE Itaipu (posição oficial)")
ete.setSubsetString("tx_nome = 'ETE Itaipu'")
traco(rede, "#c9b3ee", .22)
fmp.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,150,160,16", "outline_color": "#0096a0", "outline_width": "0.45", "outline_style": "dash"}))
ete.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "square", "color": "#14202b", "outline_color": "#ffffff", "outline_width": "0.5", "size": "3.6"}))

ordem = [textos, ete, pontos, na_app, a, b, rede, rios, fmp, faixa, ruas, lagoa]
for l in reversed(ordem):
    P.addMapLayer(l)

L = QgsPrintLayout(P); L.initializeDefaults(); L.setName("Prancha 01 - Coletor-tronco")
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


da, db = next(a.getFeatures()), next(b.getFeatures())
mais = db["extensao_m"] - da["extensao_m"]
menos = round(da["em_app_m"]) - round(db["em_app_m"])
n = lambda v: f"{v:,.0f}".replace(",", ".")

texto("Alternativas de traçado do coletor-tronco de esgoto", 8, 6, 281, 10, 18, neg=True)
texto(f"Itaipu, Niterói (RJ) · a rota B anda {n(mais)} m a mais e tira {n(menos)} m de obra da APP · demanda fictícia, dados reais", 8, 17, 250, 5, 8.5, SUAVE)
texto("Prancha 01/03 · A4", 265, 9, 25, 5, 7, SUAVE)

cartao(8, 24, 196, 178)
ext = ga.boundingBox(); ext.combineExtentWith(gb.boundingBox()); ext.grow(300)
m = QgsLayoutItemMap(L); por(m, 10, 26, 192, 174); m.setCrs(crs); m.zoomToExtent(ext)
m.setLayers(ordem); m.setKeepLayerSet(True); m.setBackgroundColor(QColor("#f7f9fb"))
norte = QgsLayoutItemPicture(L)
norte.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
por(norte, 189, 29, 9, 12)
e = QgsLayoutItemScaleBar(L); e.setStyle("Single Box"); e.setLinkedMap(m); e.setUnits(QgsUnitTypes.DistanceMeters)
e.setUnitLabel("m"); e.setNumberOfSegments(2); e.setNumberOfSegmentsLeft(0); e.setUnitsPerSegment(250); e.setHeight(1.6)
e.setTextFormat(formato(7)); por(e, 13, 187)

X = 208
for i, (titulo, va, vb) in enumerate((
        ("Obra dentro da APP", f'{n(da["em_app_m"])} m', f'{n(db["em_app_m"])} m'),
        ("Cursos d'água cruzados", "9", "5"),
        ("Comprimento total", f'{n(da["extensao_m"])} m', f'{n(db["extensao_m"])} m'))):
    y = 24 + i * 29
    cartao(X, y, 81, 26)
    texto(titulo, X + 4, y + 3, 73, 5, 8.5, neg=True)
    texto("A · caminho curto", X + 4, y + 10, 36, 4, 7, ROSA, True)
    texto(va, X + 4, y + 15, 36, 8, 15, ROSA, True)
    texto("B · desvia", X + 44, y + 10, 33, 4, 7, VERDE, True)
    texto(vb, X + 44, y + 15, 33, 8, 15, VERDE, True)

cartao(X, 111, 81, 51)
texto("Legenda", X + 4, 114, 40, 5, 8.5, neg=True)
leg = QgsLayoutItemLegend(L); leg.setAutoUpdateModel(False); r = leg.model().rootGroup(); r.clear()
for l in (b, a, na_app, rede, fmp, faixa, rios, pontos, ete):
    r.addLayer(l)
leg.setTitle(""); leg.setSymbolHeight(2.4); leg.setSymbolWidth(7)
for s_ in (QgsLegendStyle.Symbol, QgsLegendStyle.SymbolLabel):
    st = leg.style(s_); st.setTextFormat(formato(7)); st.setMargin(QgsLegendStyle.Top, .9); leg.setStyle(s_, st)
leg.setBackgroundEnabled(False); por(leg, X + 2, 119)

cartao(X, 164, 81, 17)
texto("Há rede existente em cerca de metade das rotas:\no traçado precisa ser comparado com ela.\nA rota C está na prancha 03.", X + 4, 166.5, 75, 13, 7)
cartao(X, 183, 81, 19)
texto("Amanda M. Rodrigues", X + 4, 184.5, 40, 4, 8, "#0a84ff", True)
texto("SIRGAS 2000 / UTM 23S · dez/2026 · feito no QGIS\nFontes: Prefeitura de Niterói (Mapa 6); Overture Maps; SIGeo\n"
      "Exercício de portfólio, sem responsabilidade técnica", X + 4, 189.5, 75, 12, 5.5, SUAVE)

P.layoutManager().addLayout(L)
assert P.write(str(QG / "coletor_itaipu.qgz"))
x = QgsLayoutExporter(L)
pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
s = QgsLayoutExporter.ImageExportSettings(); s.dpi = 300
png = EST / "prancha-coletor-itaipu.png"
if png.exists():
    png.unlink()
r1 = x.exportToPdf(str(EST / "prancha-coletor-itaipu.pdf"), pdf)
r2 = x.exportToImage(str(png), s)
im = QImage(str(png))
for nome, larg in (("prancha-coletor-hd.jpg", 2480), ("prancha-coletor.jpg", 1200)):
    im.scaledToWidth(larg, Qt.SmoothTransformation).save(str(AQUI.parent / "img" / nome), "JPG", 88)
print("pdf", r1, "png", r2)
app.exitQgis()