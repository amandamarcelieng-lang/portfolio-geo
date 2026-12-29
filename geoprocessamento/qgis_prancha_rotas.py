"""Prancha das rotas A, B e C, no mesmo padrão da prancha 01.
Uso (Python do QGIS): python-qgis-ltr.bat qgis_prancha_rotas.py"""
import os, pathlib, shutil
from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QImage

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
QG = EST / "qgis-rotas"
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

ordem = [textos, ete, pontos, a, c, b, rede, rios, fmp, faixa, ruas, lagoa]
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


da, db, dc = next(a.getFeatures()), next(b.getFeatures()), next(c.getFeatures())
n = lambda v: f"{v:,.0f}".replace(",", ".")

texto("Três alternativas de traçado do coletor-tronco", 8, 6, 281, 10, 18, neg=True)
texto("Itaipu, Niterói (RJ) · A: menor caminho · B: reduz o trecho em APP · C: multicritério (AHP) · triagem com dados públicos", 8, 17, 250, 5, 8.5, SUAVE)
texto("A × B × C · A4", 265, 9, 25, 5, 7, SUAVE)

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

X = 208
# ---- onde fica: limite do município, vizinhos, mar e a área do mapa
import json
ctx = json.load(open(AQUI / "dados" / "contexto_mar_e_vizinhos.json", encoding="utf-8"))


def aneis(chave, arquivo, titulo):
    return nova(arquivo, titulo, "Polygon", [(QgsGeometry.fromPolygonXY([[QgsPointXY(*q[:2]) for q in an]]).makeValid(), "")
                                             for an in ctx[chave] if len(an) >= 4])


mar, vizinhos = aneis("mar", "loc_mar", "Mar"), aneis("vizinhos", "loc_vizinhos", "Municípios vizinhos")
niteroi = QgsVectorLayer(str(QG / "limite_niteroi.geojson"), "Niterói", "ogr")
assert niteroi.isValid()
area(mar, "#bfdcf7")
vizinhos.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "#e2e7ee", "outline_color": "#aeb8c4", "outline_width": "0.2"}))
niteroi.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "#ffffff", "outline_color": TINTA, "outline_width": "0.35"}))
tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4674"), crs, P)


def lugares(arquivo, itens, tam, cor):
    l = nova(arquivo, arquivo, "Point", [(QgsGeometry.fromPointXY(tr.transform(QgsPointXY(x_, y_))), t_) for t_, x_, y_ in itens])
    l.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
    rotular(l, tam, cor)
    return l


nome_cidade = lugares("loc_cidade", [("NITERÓI", -43.065, -22.905)], 7, TINTA)
nomes_viz = lugares("loc_nomes", [("São Gonçalo", -43.040, -22.862), ("Maricá", -42.975, -22.915),
                                  ("Baía de|Guanabara", -43.145, -22.877), ("Oceano Atlântico", -43.060, -22.995)], 5.6, SUAVE)
camadas_loc = [nome_cidade, nomes_viz, niteroi, vizinhos, mar]
for l in reversed(camadas_loc):
    P.addMapLayer(l, False)
    P.layerTreeRoot().addLayer(l)
cartao(X, 24, 81, 44)
texto("Onde fica", X + 4, 26.5, 40, 4, 8.5, neg=True)
caixa_ni = tr.transformBoundingBox(niteroi.extent()) if niteroi.crs() != crs else niteroi.extent()
caixa_ni.grow(900)
loc = QgsLayoutItemMap(L); por(loc, X + 32, 26, 47, 40); loc.setCrs(crs); loc.zoomToExtent(caixa_ni)
loc.setLayers(camadas_loc); loc.setKeepLayerSet(True); loc.setBackgroundColor(QColor("#e2e7ee"))
ov = loc.overview(); ov.setLinkedMap(m)
ov.setFrameSymbol(QgsFillSymbol.createSimple({"color": "224,36,94,110", "outline_color": ROSA, "outline_width": "0.5"}))
texto("Itaipu, Região\nOceânica de\nNiterói (RJ).\n\nEm rosa, a área\ndo mapa.", X + 4, 34, 27, 30, 6.8, SUAVE)

cartao(X, 71, 81, 33)
texto("Comparação", X + 4, 73.5, 30, 4, 8.5, neg=True)
colunas = ((X + 35, "A", ROSA, da, "11"), (X + 50, "B", VERDE, db, "5"), (X + 65, "C", AZUL, dc, "6"))
for x_, nome, cor, d, trav in colunas:
    texto(nome, x_, 73.8, 14, 4, 8, cor, True)
    for i, valor in enumerate((f'{n(d["em_app_m"])} m', trav, f'{n(d["extensao_m"])} m')):
        texto(valor, x_, 80.5 + i * 7.3, 15, 6, 8.5, cor, True)
for i, titulo in enumerate(("Trecho em APP", "Travessias", "Comprimento")):
    texto(titulo, X + 4, 81 + i * 7.3, 30, 5, 7.2)
cartao(X, 107, 81, 57)
texto("Legenda", X + 4, 109.5, 40, 5, 8.5, neg=True)
leg = QgsLayoutItemLegend(L); leg.setAutoUpdateModel(False); r = leg.model().rootGroup(); r.clear()
for l in (c, b, a, rede, fmp, faixa, rios, lagoa, ruas, pontos, ete):
    r.addLayer(l)
leg.setTitle(""); leg.setSymbolHeight(2.4); leg.setSymbolWidth(7)
for s_ in (QgsLegendStyle.Symbol, QgsLegendStyle.SymbolLabel):
    st = leg.style(s_); st.setTextFormat(formato(7)); st.setMargin(QgsLegendStyle.Top, .6); leg.setStyle(s_, st)
leg.setBackgroundEnabled(False); por(leg, X + 2, 114)

cartao(X, 167, 81, 14)
texto("Há rede existente em cerca de metade das rotas:\no traçado precisa ser comparado com ela.\nOnde as rotas coincidem, as cores se sobrepõem.", X + 4, 168.5, 75, 12, 6.8)
cartao(X, 183, 81, 19)
texto("Amanda M. Rodrigues", X + 4, 184.5, 40, 4, 8, "#0a84ff", True)
texto("SIRGAS 2000 / UTM 23S · dez/2026 · feito no QGIS\nFontes: Prefeitura de Niterói (Mapa 6); Overture Maps; SIGeo\n"
      "Exercício de portfólio, sem responsabilidade técnica", X + 4, 189.5, 75, 12, 5.5, SUAVE)

P.layoutManager().addLayout(L)
assert P.write(str(QG / "coletor_rotas.qgz"))
x = QgsLayoutExporter(L)
pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
o = QgsLayoutExporter.ImageExportSettings(); o.dpi = 300
png = EST / "prancha-rotas-abc.png"
if png.exists():
    png.unlink()
r1 = x.exportToPdf(str(EST / "AmandaRodrigues_ColetorItaipu_Prancha01_TresRotas.pdf"), pdf)
r2 = x.exportToImage(str(png), o)
QImage(str(png)).scaledToWidth(2480, Qt.SmoothTransformation).save(str(AQUI.parent / "img" / "prancha-rotas-abc.jpg"), "JPG", 88)
png.unlink()
shutil.make_archive(str(EST / "projeto-qgis-rotas"), "zip", QG)
print("pdf", r1, "png", r2)
app.exitQgis()
