"""Prancha 01/03 do coletor como projeto e layout do QGIS, no padrão visual do portfólio.
Uso (Python do QGIS): python-qgis-ltr.bat qgis_prancha_coletor.py"""
import json, os, pathlib

from osgeo import ogr
from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QImage

GEO = pathlib.Path(__file__).resolve().parent
EST = GEO.parent / "estudos" / "coletor-itaipu"
QG = EST / "qgis"
QG.mkdir(exist_ok=True)
GPKG = str(EST / "arcgis" / "coletor_itaipu.gpkg")

app = QgsApplication([], True)
app.initQgis()
project = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:31983")
project.setCrs(crs)


def camada(nome, titulo, fonte=GPKG, sub=True):
    l = QgsVectorLayer(f"{fonte}|layername={nome}" if sub else fonte, titulo, "ogr")
    assert l.isValid(), nome
    return l


# mar (contexto) convertido para GeoPackage
ctx = json.load(open(GEO / "dados" / "contexto_mar_e_vizinhos.json"))


def poligonos(aneis, arquivo, titulo):
    mem = QgsVectorLayer("Polygon?crs=EPSG:31983", titulo, "memory")
    for anel in aneis:
        if len(anel) < 4:
            continue
        f = QgsFeature()
        f.setGeometry(QgsGeometry.fromPolygonXY([[QgsPointXY(*p[:2]) for p in anel]]).makeValid())
        mem.dataProvider().addFeature(f)
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName = "GPKG"
    res = QgsVectorFileWriter.writeAsVectorFormatV3(mem, str(QG / arquivo), project.transformContext(), o)
    assert res[0] == QgsVectorFileWriter.NoError, res
    return camada(None, titulo, str(QG / arquivo), False)


mar = poligonos(ctx["mar"], "mar.gpkg", "Mar")
lagoa = camada("lagoa", "Lagoa e mar")
ruas = camada("vias", "Ruas")
faixa = camada("app_30m", "Faixa de APP de 30 m (premissa)")
rios = camada("cursos_dagua", "Curso d'água")
alt_a = camada("alternativa_A", "Alternativa A: menor caminho")
alt_b = camada("alternativa_B", "Alternativa B: evita a APP (proposta)")
# os marcadores ficam nas pontas da rota (os pontos assumidos caem a alguns metros da rua)
_rota = QgsGeometry.unaryUnion([x.geometry() for x in alt_a.getFeatures()])
_mem = QgsVectorLayer("Point?crs=EPSG:31983&field=nome:string", "pontos", "memory")
for _f in camada("pontos", "pontos").getFeatures():
    _n = QgsFeature(_mem.fields())
    _n.setGeometry(_rota.nearestPoint(_f.geometry()))
    _n["nome"] = _f["nome"]
    _mem.dataProvider().addFeature(_n)
_o = QgsVectorFileWriter.SaveVectorOptions()
_o.driverName = "GPKG"
_res = QgsVectorFileWriter.writeAsVectorFormatV3(_mem, str(QG / "pontos.gpkg"), project.transformContext(), _o)
assert _res[0] == QgsVectorFileWriter.NoError, _res
pts = camada(None, "PV-01 e ETE (pontos assumidos)", str(QG / "pontos.gpkg"), False)


def fill(l, cor, borda="0,0,0,0", w=0):
    l.renderer().setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_color": borda, "outline_width": str(w), "outline_style": "solid" if w else "no"}))


def linha(l, cor, w, traco=None):
    p = {"line_color": cor, "line_width": str(w), "capstyle": "round", "joinstyle": "round"}
    if traco:
        p.update({"use_custom_dash": "1", "customdash": traco, "capstyle": "flat"})
    l.renderer().setSymbol(QgsLineSymbol.createSimple(p))


fill(mar, "#cfe6fb")
fill(lagoa, "#cfe6fb", "#0a84ff", .2)
fill(faixa, "52,199,89,55")
linha(ruas, "#c9d1da", .14)
linha(rios, "#0a84ff", .25)
linha(alt_b, "#0a7d4f", 1.1)
linha(alt_a, "#e0245e", .6, "2.2;1.4")
pts.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#ffffff", "outline_color": "#14202b", "outline_width": "0.6", "size": "2.8"}))

# rótulos dos dois pontos
pal = QgsPalLayerSettings()
pal.fieldName = "replace(nome, ' (assumido)', '')"
pal.isExpression = True
fmt = QgsTextFormat()
f = QFont("Segoe UI"); f.setBold(True)
fmt.setFont(f); fmt.setSize(8); fmt.setColor(QColor("#14202b"))
halo = QgsTextBufferSettings(); halo.setEnabled(True); halo.setSize(1.2); halo.setColor(QColor("white"))
fmt.setBuffer(halo)
pal.setFormat(fmt)
pal.dist = 2.5
pts.setLabeling(QgsVectorLayerSimpleLabeling(pal))
pts.setLabelsEnabled(True)

ordem = [pts, alt_a, alt_b, rios, faixa, ruas, lagoa, mar]  # de cima para baixo
for l in reversed(ordem):
    project.addMapLayer(l)

layout = QgsPrintLayout(project)
layout.initializeDefaults()  # A4 paisagem
layout.setName("Prancha 01 - Coletor-tronco")
pagina = layout.pageCollection().page(0)
pagina.setPageStyleSymbol(QgsFillSymbol.createSimple({"color": "#f2f6fa", "outline_style": "no"}))


def por(item, x, y, w=None, h=None):
    layout.addLayoutItem(item)
    item.attemptMove(QgsLayoutPoint(x, y))
    if w:
        item.attemptResize(QgsLayoutSize(w, h))
    return item


def cartao(x, y, w, h):
    s = QgsLayoutItemShape(layout)
    s.setShapeType(QgsLayoutItemShape.Rectangle)
    s.setCornerRadius(QgsLayoutMeasurement(3.5))
    s.setSymbol(QgsFillSymbol.createSimple({"color": "#ffffff", "outline_color": "#e3e9f0", "outline_width": "0.3"}))
    por(s, x, y, w, h)


def texto(t, x, y, w, h, tam, cor="#14202b", neg=False, dir_=False):
    i = QgsLayoutItemLabel(layout)
    i.setText(t)
    fo = QFont("Segoe UI"); fo.setBold(neg)
    tf = QgsTextFormat(); tf.setFont(fo); tf.setSize(tam); tf.setColor(QColor(cor))
    i.setTextFormat(tf)
    i.setMarginX(0); i.setMarginY(0)
    i.setHAlign(Qt.AlignRight if dir_ else Qt.AlignLeft)
    return por(i, x, y, w, h)


texto("Qual caminho o coletor de esgoto deve seguir?", 8, 6, 240, 9, 17, neg=True)
texto("Estrada Francisco da Cruz Nunes (PV-01) → ETE Itaipu, Niterói (RJ) · estudo preliminar com demanda fictícia e dados reais", 8, 16, 240, 5, 8, "#5b6b7a")
texto("Prancha 01/03 · A4", 249, 8, 40, 5, 7, "#5b6b7a", dir_=True)

# mapa
cartao(8, 24, 188, 178)
ext = alt_a.extent(); ext.combineExtentWith(alt_b.extent()); ext.grow(380)
mapa = QgsLayoutItemMap(layout)
por(mapa, 10, 26, 184, 174)
mapa.setCrs(crs)
mapa.zoomToExtent(ext)
mapa.setLayers(ordem); mapa.setKeepLayerSet(True)
mapa.setBackgroundColor(QColor("#f7f9fb"))

norte = QgsLayoutItemPicture(layout)
norte.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
por(norte, 181, 29, 10, 14)

barra = QgsLayoutItemScaleBar(layout)
barra.setStyle("Single Box")
barra.setLinkedMap(mapa)
barra.setUnits(QgsUnitTypes.DistanceMeters)
barra.setUnitLabel("m")
barra.setNumberOfSegments(2); barra.setNumberOfSegmentsLeft(0); barra.setUnitsPerSegment(250)
barra.setHeight(1.8)
barra.setBackgroundEnabled(True); barra.setBackgroundColor(QColor(255, 255, 255, 225))
por(barra, 13, 186)

# localização
cartao(200, 24, 89, 37)
texto("Onde fica", 204, 27, 40, 5, 8, neg=True)
texto("Itaipu, na Região\nOceânica de Niterói.\nO quadro rosa é a\nárea do mapa.", 204, 34, 40, 20, 6.5, "#5b6b7a")
hid = camada(None, "Hidrografia de Niterói", str(GEO / "dados" / "hidrografia_niteroi_31983.geojson"), False)
hid.setCrs(crs)
linha(hid, "#0a84ff", .08)
terra = poligonos(ctx["vizinhos"], "vizinhos.gpkg", "Municípios vizinhos")
fill(terra, "#eef2f6")
project.addMapLayer(hid, False); project.addMapLayer(terra, False)
loc = QgsLayoutItemMap(layout)
por(loc, 245, 26, 40, 33)
loc.setCrs(crs)
loc.zoomToExtent(QgsRectangle(692000, 7457000, 712000, 7478000))
loc.setLayers([hid, terra]); loc.setKeepLayerSet(True)
loc.setBackgroundColor(QColor("#cfe6fb"))
ov = loc.overview()
ov.setLinkedMap(mapa)
ov.setFrameSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#e0245e", "outline_width": "0.5"}))

# legenda ligada às camadas
cartao(200, 64, 89, 45)
texto("Legenda", 204, 67, 40, 5, 8, neg=True)
leg = QgsLayoutItemLegend(layout)
leg.setAutoUpdateModel(False)
raiz = leg.model().rootGroup(); raiz.clear()
for l in (alt_b, alt_a, pts, faixa, rios, lagoa, ruas):
    raiz.addLayer(l)
leg.setTitle("")
leg.setSymbolHeight(2.4); leg.setSymbolWidth(7)
for estilo in (QgsLegendStyle.Symbol, QgsLegendStyle.SymbolLabel):
    st = leg.style(estilo)
    tf = st.textFormat(); fo = QFont("Segoe UI"); tf.setFont(fo); tf.setSize(6.8); tf.setColor(QColor("#14202b")); st.setTextFormat(tf)
    st.setMargin(QgsLegendStyle.Top, .9)
    leg.setStyle(estilo, st)
leg.setBackgroundEnabled(False)
por(leg, 202, 71)

# comparação, com os números calculados das camadas
geo = lambda l: QgsGeometry.unaryUnion([x.geometry() for x in l.getFeatures()])
ga, gb = geo(alt_a), geo(alt_b)


def travessias(g):
    inter = [r.geometry().intersection(g) for r in rios.getFeatures() if r.geometry().intersects(g)]
    u = QgsGeometry.unaryUnion(inter)
    return len(u.asGeometryCollection()), len(inter)


(ta, ca), (tb, cb) = travessias(ga), travessias(gb)
at_a, at_b = next(alt_a.getFeatures()), next(alt_b.getFeatures())
n = lambda v: f"{v:,.0f}".replace(",", ".")
cartao(200, 112, 89, 50)
texto("Comparação", 204, 115, 40, 5, 8, neg=True)
texto("A", 248, 115, 14, 5, 8, "#e0245e", True, True)
texto("B", 271, 115, 14, 5, 8, "#0a7d4f", True, True)
linhas = [("Extensão (m)", n(at_a["extensao_m"]), n(at_b["extensao_m"])),
          ("Trecho em APP (m)", n(at_a["em_app_m"]), n(at_b["em_app_m"])),
          ("Parte da rota em APP", f'{100 * at_a["em_app_m"] / at_a["extensao_m"]:.0f}%', f'{100 * at_b["em_app_m"] / at_b["extensao_m"]:.0f}%'),
          ("Interferências em APP", str(at_a["interf_app"]), str(at_b["interf_app"])),
          ("Pontos de travessia", str(ta), str(tb)),
          ("Cursos d'água cruzados", str(ca), str(cb))]
for k, (r, va, vb) in enumerate(linhas):
    y = 122.5 + k * 6.3
    texto(r, 204, y, 42, 4.5, 6.8)
    texto(va, 248, y, 14, 4.5, 6.8, dir_=True)
    texto(vb, 271, y, 14, 4.5, 6.8, neg=True, dir_=True)

cartao(200, 165, 89, 17)
texto(f'B é {100 * (at_b["extensao_m"] / at_a["extensao_m"] - 1):.0f}% mais longa, com {100 * (1 - at_b["em_app_m"] / at_a["em_app_m"]):.0f}% menos\n'
      f'trecho em APP e travessias de {ta} para {tb}. Em caso real, faltam\n'
      'topografia, vazões e consulta ao órgão ambiental.\nA rota C (multicritério) está na prancha 03.', 204, 167, 83, 14, 6.5)

cartao(200, 185, 89, 17)
texto("amanda.geo", 204, 186.8, 30, 4, 8, "#0a84ff", True)
texto("SIRGAS 2000 / UTM 23S · dez/2026", 235, 187.2, 50, 3.5, 5.8, "#5b6b7a", dir_=True)
texto("Fontes: Prefeitura de Niterói (Mapa 6, 2019); Overture Maps (ruas e água, ODbL)\n"
      "Elaboração: Amanda, estudante de Eng. Ambiental e Sanitária · feito no QGIS\n"
      "Exercício de portfólio, sem responsabilidade técnica", 204, 191.5, 84, 10, 5.5, "#5b6b7a")

project.layoutManager().addLayout(layout)
project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext, crs))
project.writeEntryBool("Paths", "/Absolute", False)
assert project.write(str(QG / "coletor_itaipu.qgz"))

ex = QgsLayoutExporter(layout)
pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
img = QgsLayoutExporter.ImageExportSettings(); img.dpi = 300
png = EST / "prancha-coletor-itaipu.png"
if png.exists():
    png.unlink()
r1 = ex.exportToPdf(str(EST / "prancha-coletor-itaipu.pdf"), pdf)
r2 = ex.exportToImage(str(png), img)
im = QImage(str(png))
for nome, larg in (("prancha-coletor-hd.jpg", 2480), ("prancha-coletor.jpg", 1200)):
    im.scaledToWidth(larg, Qt.SmoothTransformation).save(str(GEO.parent / "img" / nome), "JPG", 88)
print("pdf", r1, "png", r2, "travessias", ta, tb, "cursos", ca, cb)
app.exitQgis()
