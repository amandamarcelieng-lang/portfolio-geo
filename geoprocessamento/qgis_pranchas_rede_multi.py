"""Pranchas 02/03 (rede) e 03/03 (multicritério) como projetos do QGIS, no padrão visual do portfólio.
Uso (Python do QGIS): python-qgis-ltr.bat qgis_pranchas_rede_multi.py
A 03/03 é salva como prancha-multicriterio-qgis: a original tem mapas que dependem de dados não publicados."""
import json, os, pathlib

from qgis.core import *
from qgis.PyQt.QtCore import Qt, QFile, QIODevice
from qgis.PyQt.QtGui import QColor, QFont, QImage

GEO = pathlib.Path(__file__).resolve().parent
EST = GEO.parent / "estudos" / "coletor-itaipu"
RED = GEO.parent / "estudos" / "rede-esgoto-pv01-pv05"
GPKG = str(EST / "arcgis" / "coletor_itaipu.gpkg")
app = QgsApplication([], True)
app.initQgis()
P = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:31983")
TINTA, SUAVE, AZUL, PROP, ALT, ROTA_C = "#14202b", "#5b6b7a", "#0a84ff", "#0a7d4f", "#e0245e", "#0a84ff"
br = lambda v, c=0: f"{v:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gravar(mem, pasta, nome, titulo):
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName = "GPKG"
    res = QgsVectorFileWriter.writeAsVectorFormatV3(mem, str(pasta / f"{nome}.gpkg"), P.transformContext(), o)
    assert res[0] == QgsVectorFileWriter.NoError, res
    l = QgsVectorLayer(str(pasta / f"{nome}.gpkg"), titulo, "ogr")
    assert l.isValid(), nome
    P.addMapLayer(l, True)
    return l


def nova(pasta, nome, titulo, tipo, feicoes):
    """feicoes: lista de (QgsGeometry, texto)."""
    mem = QgsVectorLayer(f"{tipo}?crs=EPSG:31983&field=nome:string", nome, "memory")
    for g, t in feicoes:
        f = QgsFeature(mem.fields())
        f.setGeometry(g)
        f["nome"] = t
        mem.dataProvider().addFeature(f)
    return gravar(mem, pasta, nome, titulo)


def do_estudo(nome, titulo):
    l = QgsVectorLayer(f"{GPKG}|layername={nome}", titulo, "ogr")
    assert l.isValid(), nome
    P.addMapLayer(l)
    return l


def linha(l, cor, w, traco=None):
    p = {"line_color": cor, "line_width": str(w), "capstyle": "round", "joinstyle": "round"}
    if traco:
        p.update({"use_custom_dash": "1", "customdash": traco, "capstyle": "flat"})
    l.renderer().setSymbol(QgsLineSymbol.createSimple(p))


def area(l, cor, borda="0,0,0,0", w=0):
    l.renderer().setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_color": borda, "outline_width": str(w),
                                                      "outline_style": "solid" if w else "no"}))


def ponto(l, cor="#ffffff", borda=TINTA, tam=2.8):
    l.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": cor, "outline_color": borda,
                                                         "outline_width": "0.6", "size": str(tam)}))


def formato(tam, cor=TINTA, neg=False):
    f = QFont("Segoe UI"); f.setBold(neg)
    t = QgsTextFormat(); t.setFont(f); t.setSize(tam); t.setColor(QColor(cor))
    return t


def rotular(l, tam=7, cor=TINTA, neg=True, dist=2.0, na_linha=False, quad=None):
    s = QgsPalLayerSettings()
    s.fieldName = "nome"
    t = formato(tam, cor, neg)
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(.9); b.setColor(QColor("white")); t.setBuffer(b)
    s.setFormat(t); s.dist = dist
    if na_linha:
        s.placement = QgsPalLayerSettings.Line
    if quad is not None:
        s.placement = QgsPalLayerSettings.OverPoint
        s.quadOffset = quad
    s.displayAll = True
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


class Prancha:
    def __init__(self, nome, larg, alt):
        self.l = QgsPrintLayout(P); self.l.initializeDefaults(); self.l.setName(nome)
        pg = self.l.pageCollection().page(0)
        pg.setPageSize(QgsLayoutSize(larg, alt))
        pg.setPageStyleSymbol(QgsFillSymbol.createSimple({"color": "#f2f6fa", "outline_style": "no"}))
        P.layoutManager().addLayout(self.l)

    def por(self, item, x, y, w=None, h=None):
        self.l.addLayoutItem(item)
        item.attemptMove(QgsLayoutPoint(x, y))
        if w:
            item.attemptResize(QgsLayoutSize(w, h))
        return item

    def caixa(self, x, y, w, h, cor="#ffffff", borda="#e3e9f0", raio=3.5):
        s = QgsLayoutItemShape(self.l)
        s.setShapeType(QgsLayoutItemShape.Rectangle)
        s.setCornerRadius(QgsLayoutMeasurement(raio))
        s.setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_color": borda, "outline_width": "0.3",
                                                "outline_style": "solid" if borda != "no" else "no"}))
        return self.por(s, x, y, w, h)

    def texto(self, t, x, y, w, h, tam, cor=TINTA, neg=False, dir_=False):
        i = QgsLayoutItemLabel(self.l)
        i.setText(t)
        i.setTextFormat(formato(tam, cor, neg))
        i.setMarginX(0); i.setMarginY(0)
        i.setHAlign(Qt.AlignRight if dir_ else Qt.AlignLeft)
        return self.por(i, x, y, w, h)

    def mapa(self, x, y, w, h, camadas, ext, fundo="#f7f9fb"):
        m = QgsLayoutItemMap(self.l)
        self.por(m, x, y, w, h)
        m.setCrs(crs); m.zoomToExtent(ext); m.setLayers(camadas); m.setKeepLayerSet(True)
        m.setBackgroundColor(QColor(fundo))
        return m

    def norte_escala(self, m, x, y, unidade, xb, yb):
        n = QgsLayoutItemPicture(self.l)
        n.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
        self.por(n, x, y, 9, 12)
        b = QgsLayoutItemScaleBar(self.l)
        b.setStyle("Single Box"); b.setLinkedMap(m); b.setUnits(QgsUnitTypes.DistanceMeters); b.setUnitLabel("m")
        b.setNumberOfSegments(2); b.setNumberOfSegmentsLeft(0); b.setUnitsPerSegment(unidade); b.setHeight(1.6)
        b.setTextFormat(formato(7))
        b.setBackgroundEnabled(True); b.setBackgroundColor(QColor(255, 255, 255, 225))
        self.por(b, xb, yb)

    def legenda(self, camadas, x, y, colunas=1):
        g = QgsLayoutItemLegend(self.l)
        g.setAutoUpdateModel(False)
        r = g.model().rootGroup(); r.clear()
        for c in camadas:
            r.addLayer(c)
        g.setTitle(""); g.setSymbolHeight(2.4); g.setSymbolWidth(6); g.setColumnCount(colunas); g.setSplitLayer(False)
        for e in (QgsLegendStyle.Symbol, QgsLegendStyle.SymbolLabel):
            st = g.style(e); st.setTextFormat(formato(6.6)); st.setMargin(QgsLegendStyle.Top, .7); g.setStyle(e, st)
        for no in r.findLayers():
            if isinstance(no.layer().renderer(), QgsCategorizedSymbolRenderer):
                QgsLegendRenderer.setNodeLegendStyle(no, QgsLegendStyle.Hidden)
        g.setBackgroundEnabled(False)
        self.por(g, x, y)

    def tabela(self, x, y, colunas, linhas, larguras, passo=4.6, tam=6.6):
        for k, lin in enumerate([colunas] + linhas):
            cx = x
            for j, (v, w) in enumerate(zip(lin, larguras)):
                self.texto(str(v), cx, y + k * passo, w, passo - .6, tam, SUAVE if k == 0 else TINTA, k == 0, j > 0)
                cx += w

    def carimbo(self, x, y, w, fontes):
        self.caixa(x, y, w, 20)
        self.texto("Amanda M. Rodrigues", x + 4, y + 2, 30, 4, 8, AZUL, True)
        self.texto("SIRGAS 2000 / UTM 23S · dez/2026", x + w - 54, y + 2.4, 50, 3.5, 5.8, SUAVE, dir_=True)
        self.texto(fontes + "\nElaboração: Amanda, estudante de Eng. Ambiental e Sanitária · feito no QGIS\n"
                   "Exercício de portfólio, sem responsabilidade técnica", x + 4, y + 7, w - 8, 12, 5.5, SUAVE)

    def exportar(self, base_nome, imagens):
        e = QgsLayoutExporter(self.l)
        d = QgsLayoutExporter.PdfExportSettings(); d.dpi = 250
        i = QgsLayoutExporter.ImageExportSettings(); i.dpi = 250
        png = pathlib.Path(f"{base_nome}.png")
        if png.exists():
            png.unlink()
        assert e.exportToPdf(f"{base_nome}.pdf", d) == 0
        assert e.exportToImage(str(png), i) == 0
        im = QImage(str(png))
        for nome, larg in imagens:
            im.scaledToWidth(larg, Qt.SmoothTransformation).save(str(GEO.parent / "img" / nome), "JPG", 88)


def iniciar():
    P.clear(); P.setCrs(crs); P.writeEntryBool("Paths", "/Absolute", False)


def merged(layer):
    g = QgsGeometry.unaryUnion([f.geometry() for f in layer.getFeatures()])
    return g.mergeLines()


# ======================================================================= prancha 02/03: rede
R = json.load(open(RED / "rede-esgoto-pv01-pv05.json", encoding="utf-8"))
D3 = json.load(open(RED / "rede-3d.json", encoding="utf-8"))
QR = RED / "qgis"; QR.mkdir(exist_ok=True)
iniciar()
ruas = do_estudo("vias", "Ruas"); linha(ruas, "#c9d1da", .35)
pv = [QgsPointXY(*p) for p in R["pv"]]
ox, oy = D3["origem"]
eixo = QgsGeometry.fromPolylineXY([QgsPointXY(ox + p[0], oy + p[1]) for p in D3["rede"]])
rede = nova(QR, "rede", "Rede coletora DN 200", "LineString", [(eixo, "")]); linha(rede, PROP, 1.2)
alt_b = merged(do_estudo("alternativa_B", "Continuação da rota"))
cont = P.mapLayersByName("Continuação da rota")[0]; linha(cont, "#8fcfb4", .7)
pvs = nova(QR, "pocos", "Poço de visita (PV)", "Point",
           [(QgsGeometry.fromPointXY(p), f"PV-0{i+1}\nCT {br(R['ct'][i],2)} · CF {br(R['cf'][i],2)}") for i, p in enumerate(pv)])
ponto(pvs, "#ffffff", ALT, 3.2); rotular(pvs, 6.5, dist=3)
nomes = nova(QR, "nomes_ruas", "Nomes das ruas", "Point",
             [(QgsGeometry.fromPointXY(QgsPointXY(ox + n[1], oy + n[2])), n[0]) for n in D3["nomes"]])
nomes.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
rotular(nomes, 6, SUAVE, False, 0)

# perfil longitudinal desenhado como camadas (x = distância, y = cota x exagero)
EX, X0, Z0 = 14.0, 500000.0, 7000000.0
dist, acum = [0.0], 0.0
for a, b in zip(D3["rede"][:-1], D3["rede"][1:]):
    acum += ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5
    dist.append(acum)
total = R["est"][-1]
dist = [d * total / acum for d in dist]
xy = lambda d, z: QgsPointXY(X0 + d, Z0 + (z - 9) * EX)
terreno = nova(QR, "perfil_terreno", "Terreno (reta entre as cotas dos PVs)", "LineString",
               [(QgsGeometry.fromPolylineXY([xy(d, p[2]) for d, p in zip(dist, D3["rede"])]), "")])
linha(terreno, "#e08a00", .6, "2;1.2")
fundo_tubo = nova(QR, "perfil_tubo", "Geratriz inferior do tubo", "LineString",
                  [(QgsGeometry.fromPolylineXY([xy(d, z) for d, z in zip(R["est"], R["cf"])]), "")])
linha(fundo_tubo, PROP, .9)
pocos_p = nova(QR, "perfil_pocos", "Poços no perfil", "LineString",
               [(QgsGeometry.fromPolylineXY([xy(d, R["cf"][i]), xy(d, R["ct"][i])]), f"PV-0{i+1}") for i, d in enumerate(R["est"])])
linha(pocos_p, ALT, .7)
grade = nova(QR, "perfil_grade", "Cotas (m)", "LineString",
             [(QgsGeometry.fromPolylineXY([xy(-6, z), xy(total + 6, z)]), f"{z} m") for z in range(10, 17)])
linha(grade, "#e3e9f0", .25)
cotas = nova(QR, "perfil_cotas", "Rótulos de cota", "Point", [(QgsGeometry.fromPointXY(xy(-12, z)), f"{z} m") for z in range(10, 17)])
cotas.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
rotular(cotas, 6, SUAVE, False, 0)
topo = nova(QR, "perfil_rotulos", "Rótulos dos poços", "Point",
            [(QgsGeometry.fromPointXY(xy(d, R["ct"][i] + .45)), f"PV-0{i+1}") for i, d in enumerate(R["est"])])
topo.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "size": "0", "outline_style": "no", "color": "0,0,0,0"}))
rotular(topo, 6.5, TINTA, True, 0)

s = Prancha("Prancha 02 - Rede PV-01 a PV-05", 420, 297)
s.texto("Planta e perfil da rede coletora de esgoto, PV-01 a PV-05", 10, 7, 340, 11, 22, neg=True)
s.texto("Pré-dimensionamento, nível de triagem · trecho comum às rotas B e C (Estrada Francisco da Cruz Nunes), Niterói (RJ) · demanda fictícia",
        10, 19, 340, 6, 10, SUAVE)
s.texto("Prancha 02/03 · A3", 360, 9, 50, 5, 8, SUAVE, dir_=True)
s.caixa(10, 30, 270, 112)
ext = eixo.boundingBox(); ext.grow(30)
m = s.mapa(12, 32, 266, 108, [nomes, pvs, rede, cont, ruas], ext)
s.norte_escala(m, 265, 38, 50, 15, 126)
s.texto("N", 268, 34, 6, 4, 10, TINTA, True)
m.setScale(1200)
g = QgsLayoutItemMapGrid("UTM 23S", m); m.grids().addGrid(g)
g.setStyle(QgsLayoutItemMapGrid.Cross); g.setIntervalX(50); g.setIntervalY(50); g.setCrossLength(2)
g.setLineSymbol(QgsLineSymbol.createSimple({"line_color": "#8593a3", "line_width": "0.15"}))
g.setAnnotationEnabled(True); g.setAnnotationPrecision(0); g.setAnnotationTextFormat(formato(5.5, SUAVE))
for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Top):
    g.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, lado)
for lado in (QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Bottom):
    g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, lado)
g.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
s.texto("Escala 1:1.200 (A3)", 200, 133, 50, 4, 8, TINTA, True)
s.texto("Planta", 16, 35, 30, 5, 9, neg=True)
s.caixa(10, 146, 270, 90)
s.texto("Perfil longitudinal · DN 200 · exagero vertical de 14×", 15, 149, 150, 5, 9, neg=True)
s.mapa(12, 155, 266, 78, [topo, cotas, pocos_p, fundo_tubo, terreno, grade],
       QgsRectangle(X0 - 20, Z0 + 0 * EX, X0 + total + 12, Z0 + 7.6 * EX), "#ffffff")
s.legenda([terreno, fundo_tubo, pocos_p], 170, 148, 3)
T = R["trechos"]
s.caixa(10, 240, 270, 47)
s.tabela(15, 243, [""] + [f"PV-0{i+1}" for i in range(5)],
         [["Estaca (m)"] + [br(v) for v in R["est"]],
          ["Cota do terreno (m)"] + [br(v, 2) for v in R["ct"]],
          ["Cota de fundo (m)"] + [br(v, 2) for v in R["cf"]],
          ["Profundidade (m)"] + [br(v, 2) for v in R["H"]],
          ["Declividade a montante"] + ["—"] + [f"{br(t['i']*100, 2)}%" for t in T],
          ["Lâmina y/D · v (m/s)"] + ["—"] + [f"{br(t['yD']*100)}% · {br(t['v'], 2)}" for t in T],
          ["Tensão trativa (Pa)"] + ["—"] + [br(t["tau"], 2) for t in T]],
         [60, 40, 40, 40, 40, 40], 5.3, 7)

CX = 286
s.caixa(CX, 30, 124, 52)
s.texto("Onde fica", CX + 4, 33, 60, 5, 9, neg=True)

rota_toda = nova(QR, "rota_completa", "Rota", "LineString", [(alt_b, "")]); linha(rota_toda, PROP, .6)
lag = do_estudo("lagoa", "Lagoa"); area(lag, "#cfe6fb")
ex2 = alt_b.boundingBox(); ex2.grow(250)
loc = s.mapa(CX + 50, 32, 71, 48, [rota_toda, lag, ruas], ex2)
QL = EST / "qgis"
mun = []
for arq, cor, borda in (("limite", "#ffffff", TINTA), ("loc_vizinhos", "#e2e7ee", "#aeb8c4"), ("loc_mar", "#bfdcf7", "0,0,0,0")):
    fonte = GEO / "dados" / "limite_niteroi.geojson" if arq == "limite" else QL / f"{arq}.gpkg"
    l = QgsVectorLayer(str(fonte), "Niterói" if arq == "limite" else arq, "ogr")
    assert l.isValid(), arq
    area(l, cor, borda, .25)
    P.addMapLayer(l)
    mun.append(l)
ni = mun[0]
cx_ni = QgsCoordinateTransform(ni.crs(), crs, P).transformBoundingBox(ni.extent()); cx_ni.grow(900)
geral = s.mapa(CX + 4, 38, 44, 36, mun, cx_ni, "#e2e7ee")
ov2 = geral.overview(); ov2.setLinkedMap(loc)
ov2.setFrameSymbol(QgsFillSymbol.createSimple({"color": "224,36,94,110", "outline_color": ALT, "outline_width": "0.4"}))
s.texto("Niterói (RJ)", CX + 4, 75, 30, 4, 7, TINTA, True)
ov = loc.overview(); ov.setLinkedMap(m)
ov.setFrameSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": ALT, "outline_width": "0.5"}))
s.caixa(CX, 86, 124, 38)
s.texto("Legenda da planta", CX + 4, 89, 60, 5, 9, neg=True)
s.legenda([rede, cont, pvs, ruas], CX + 2, 95)
s.texto("CT = cota do terreno\nCF = cota de fundo", CX + 76, 97, 45, 12, 6.8, SUAVE)
s.caixa(CX, 128, 124, 48)
s.texto("Quantitativos (DN 200)", CX + 4, 131, 80, 5, 9, neg=True)
tt = R["total"]
s.tabela(CX + 4, 139, ["Trecho", "Ext. (m)", "Esc. (m³)", "Lastro (m³)"],
         [[f"{t['de']} → {t['ate']}", br(t["L"], 2), br(t["esc"], 2), br(t["las"], 2)] for t in T]
         + [["Total", br(tt["L"], 2), br(tt["esc"], 2), br(tt["las"], 2)]], [44, 22, 25, 25], 5, 7)
s.texto(f"Vala de 0,80 m · lastro de 0,15 m · reaterro de {br(tt['rea'], 2)} m³", CX + 4, 170, 116, 4, 6.5, SUAVE)
h = R["hidraulica"]
s.caixa(CX, 180, 124, 82)
s.texto("Como ler", CX + 4, 183, 60, 5, 9, neg=True)
s.texto("• Pré-dimensionamento demonstrativo: não é projeto executivo.\n"
        "• Cotas do modelo SRTM de 30 m, com erro de alguns metros.\n  Em projeto real, usar levantamento topográfico.\n"
        "• Declividade do tubo entre 0,5% e 5%; cobertura mínima de 1,20 m.\n"
        f"• Entre PV-04 e PV-05 o terreno sobe: a rede segue com 0,5%\n  e chega a {br(R['H'][-1], 2)} m de profundidade.\n"
        f"• Manning (n = 0,013), população fictícia de {br(h['populacao_fictícia'])} hab.,\n  vazão de fim de plano de {br(h['vazao_fim_plano_Ls'], 1)} L/s.\n"
        "• Critérios: lâmina até 75%, tensão trativa de 1 Pa ou mais\n  e velocidade até 5 m/s. Conferir a NBR 9649 vigente.\n"
        "• Há rede de esgoto cadastrada junto a este trecho (SIGeo);\n  um projeto real precisa considerá-la.", CX + 4, 191, 117, 68, 7.2)
s.carimbo(CX, 267, 124, "Fontes: Overture Maps (ruas, ODbL); relevo SRTM (AWS Terrain Tiles); SIGeo (rede)")
assert P.write(str(QR / "rede_pv01_pv05.qgz"))
s.exportar(RED / "rede-esgoto-pv01-pv05", (("prancha-rede-pv-hd.jpg", 3000), ("prancha-rede-pv.jpg", 1200)))
print("prancha 02 ok", flush=True)

# ======================================================================= prancha 03/03: multicritério
J = json.load(open(EST / "multicriterio.json", encoding="utf-8"))
QM = EST / "qgis"; QM.mkdir(exist_ok=True)
iniciar()
ruas = do_estudo("vias", "Ruas"); linha(ruas, "#d5dce3", .2)
lag = do_estudo("lagoa", "Lagoa"); area(lag, "#cfe6fb", AZUL, .2)
faixa = do_estudo("app_30m", "Faixa de APP de 30 m (premissa)"); area(faixa, "52,199,89,55")
rios = do_estudo("cursos_dagua", "Curso d'água"); linha(rios, AZUL, .25)
a = do_estudo("alternativa_A", "A: menor caminho"); linha(a, ALT, .7, "2.2;1.4")
b = do_estudo("alternativa_B", "B: reduz o trecho em APP"); linha(b, PROP, 1.0)
gj = J["rota_C_geojson"]
partes = gj["coordinates"] if gj["type"] == "MultiLineString" else [gj["coordinates"]]
gc = QgsGeometry.fromMultiPolylineXY([[QgsPointXY(*p[:2]) for p in ln] for ln in partes])
gc.transform(QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), crs, P))
c = nova(QM, "rota_c", "C: multicritério (AHP)", "MultiLineString", [(gc, "")]); linha(c, "#1d4ed8", 1.6)
pts = []
for f in do_estudo("pontos", "pontos originais").getFeatures():
    pts.append((merged(a).nearestPoint(f.geometry()), f["nome"].replace(" (assumido)", "")))
pontos = nova(QM, "pontos_multi", "PV-01 e ETE (assumidos)", "Point", pts); ponto(pontos); rotular(pontos, 8)

# classes por trecho de rua: as duas que os dados publicados permitem refazer
app_g = QgsGeometry.unaryUnion([f.geometry() for f in faixa.getFeatures()])
motor = QgsGeometry.createGeometryEngine(app_g.constGet()); motor.prepareGeometry()


def pct_app(g):
    if not motor.intersects(g.constGet()):
        return 0.0
    return 100 * g.intersection(app_g).length() / max(g.length(), 1)


def classificada(nome, titulo, campo_classe, classes):
    mem = QgsVectorLayer("LineString?crs=EPSG:31983&field=classe:string", nome, "memory")
    for f in ruas.getFeatures():
        n = QgsFeature(mem.fields()); n.setGeometry(f.geometry()); n["classe"] = campo_classe(f)
        mem.dataProvider().addFeature(n)
    l = gravar(mem, QM, nome, titulo)
    cats = []
    for valor, cor, w in classes:
        sim = QgsLineSymbol.createSimple({"line_color": cor, "line_width": str(w)})
        cats.append(QgsRendererCategory(valor, sim, valor))
    l.setRenderer(QgsCategorizedSymbolRenderer("classe", cats))
    return l


def cls_app(f):
    v = pct_app(f.geometry())
    return "sem APP" if v < 1 else ("até 50%" if v < 50 else "mais de 50%")


m_app = classificada("trechos_app", "Trecho na APP", cls_app, [("sem APP", "#e3e9f0", .2), ("até 50%", "#9be0ae", .45), ("mais de 50%", "#1f9d4d", .55)])
fino = nova(QM, "rota_c_fina", "Rota C", "MultiLineString", [(gc, "")]); linha(fino, TINTA, .45)

s = Prancha("Prancha 03 - Multicritério", 420, 297)
freq = br(J["monte_carlo"]["freq_rota_C_pct"], 1)
s.texto("Análise multicritério das alternativas de traçado", 10, 7, 340, 11, 22, neg=True)
s.texto(f"A rota equilibrada (C) é escolhida em {freq}% de {br(J['monte_carlo']['n'])} sorteios de pesos · 7 critérios, AHP com CR = {br(J['ahp']['CR'], 3)} · demanda fictícia",
        10, 19, 340, 6, 10, SUAVE)
s.texto("Prancha 03/03 · A3", 360, 9, 50, 5, 8, SUAVE, dir_=True)
ext = QgsGeometry.unaryUnion([merged(a), merged(b), gc]).boundingBox(); ext.grow(320)
s.caixa(10, 30, 224, 172)
m = s.mapa(12, 32, 220, 168, [pontos, a, c, b, rios, faixa, lag, ruas], ext)
m.setScale(18000)
s.norte_escala(m, 219, 42, 250, 15, 185)
s.texto("N", 222, 38, 6, 4, 10, TINTA, True)
g = QgsLayoutItemMapGrid("UTM 23S", m); m.grids().addGrid(g)
g.setStyle(QgsLayoutItemMapGrid.Cross); g.setIntervalX(500); g.setIntervalY(500); g.setCrossLength(2)
g.setLineSymbol(QgsLineSymbol.createSimple({"line_color": "#8593a3", "line_width": "0.15"}))
g.setAnnotationEnabled(True); g.setAnnotationPrecision(0); g.setAnnotationTextFormat(formato(5.5, SUAVE))
for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Top):
    g.setAnnotationPosition(QgsLayoutItemMapGrid.InsideMapFrame, lado)
for lado in (QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Bottom):
    g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, lado)
g.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
s.texto(f"Escala 1:{round(m.scale(), -2):,.0f} (A3)".replace(",", "."), 180, 193, 50, 4, 8, TINTA, True)
s.caixa(10, 206, 224, 81)
s.texto("Quanto de cada rua está na APP", 14, 209, 120, 5, 9, neg=True)
s.mapa(12, 216, 168, 69, [fino, m_app, lag], ext)
s.texto("Parte do trecho na faixa\n\nLinha preta: rota C", 184, 216, 46, 20, 7, SUAVE)
leg = s.legenda([m_app], 182, 230)
mun = []
for arq, cor, borda in (("limite", "#ffffff", TINTA), ("loc_vizinhos", "#e2e7ee", "#aeb8c4"), ("loc_mar", "#bfdcf7", "0,0,0,0")):
    fonte = GEO / "dados" / "limite_niteroi.geojson" if arq == "limite" else QM / f"{arq}.gpkg"
    l = QgsVectorLayer(str(fonte), "Niterói" if arq == "limite" else arq, "ogr")
    assert l.isValid(), arq
    area(l, cor, borda, .25)
    P.addMapLayer(l)
    mun.append(l)
cx_ni = QgsCoordinateTransform(mun[0].crs(), crs, P).transformBoundingBox(mun[0].extent()); cx_ni.grow(900)
s.texto("Onde fica: Niterói (RJ)", 184, 247, 46, 4, 7, TINTA, True)
geral = s.mapa(184, 252, 46, 32, mun, cx_ni, "#e2e7ee")
ov = geral.overview(); ov.setLinkedMap(m)
ov.setFrameSymbol(QgsFillSymbol.createSimple({"color": "224,36,94,110", "outline_color": ALT, "outline_width": "0.4"}))
CX = 240
s.caixa(CX, 30, 170, 30)
s.texto("Legenda", CX + 4, 33, 60, 5, 9, neg=True)
s.legenda([c, b, a, pontos, faixa, rios, lag, ruas], CX + 2, 39, 2)
NOMES = {"ext": "Extensão (m)", "app": "Trecho em APP (m)", "trav": "Pontos de travessia", "traf": "Impacto no tráfego (m pond.)",
         "sub": "Subida contra o fluxo (m)", "baixa": "Cota de até 5 m (m)", "edif": "Edificações a até 12 m"}
F = J["rotas"]
W = J["ahp"]["pesos"]
s.caixa(CX, 64, 170, 66)
s.texto("Rotas nos 7 critérios (menor é melhor)", CX + 4, 67, 120, 5, 9, neg=True)
linhas = [[f"{NOMES[k]} · {round(W[k]*100)}%"] + [br(r[k], 1 if k == "sub" else 0) for r in F] for k in NOMES]
linhas.append(["Índice composto (0 ideal, 1 pior)"] + [br(r["indice"], 3) for r in F])
s.tabela(CX + 4, 75, ["Critério · peso AHP", "A", "B", "C"], linhas, [87, 24, 24, 24], 5.7, 7.2)
s.caixa(CX, 134, 170, 52)
s.texto("Perfil padronizado (barra menor é melhor)", CX + 4, 137, 120, 5, 9, neg=True)
I, N = J["padronizacao"]["ideal"], J["padronizacao"]["anti_ideal"]
for i, k in enumerate(NOMES):
    y = 144.5 + i * 5.6
    s.texto(NOMES[k].split(" (")[0], CX + 4, y + .5, 55, 4, 6.6)
    for j, (r, cor) in enumerate(zip(F, (ALT, PROP, "#1d4ed8"))):
        v = (r[k] - I[k]) / (N[k] - I[k])
        if v > 0:
            s.caixa(CX + 62, y + j * 1.5, max(.6, 102 * min(v, 1)), 1.3, cor, "no", .4)
C = J["cenarios"]; mc = J["monte_carlo"]
s.caixa(CX, 190, 170, 72)
s.texto("A escolha resiste?", CX + 4, 193, 80, 5, 9, neg=True)
iguais = sum(1 for o in J["oat"] if o["igual_base"])
s.texto(f"• Um peso por vez, ±20%: a rota C não muda em {iguais} de {len(J['oat'])} testes.\n"
        f"• Monte Carlo: C em {freq}%; B em {br(mc['mais_frequentes'][1]['freq_pct'], 1)}%; {mc['rotas_distintas']} rotas distintas.\n"
        f"• C tem {br(round(F[2]['ext']) - round(F[0]['ext']))} m a mais que A e {round((1 - F[2]['app'] / F[0]['app']) * 100)}% menos trecho em APP.\n"
        "• B é melhor em APP e travessias, mas pior em cota baixa\n  e edificações próximas.\n\n"
        "Limites\n• Relevo de 30 m é grosseiro para cota baixa e subida.\n"
        "• Redes existentes, solo, lençol, custo e lei municipal não\n  entraram nos critérios.\n"
        "• Pesos julgados pela autora, sem especialista.\n"
        "• Os mapas de tráfego, cota baixa, edificações e sorteios\n  estão nos mapas complementares, feitos em Python.", CX + 4, 201, 163, 60, 7.2)
s.carimbo(CX, 267, 170, "Fontes: Prefeitura de Niterói (Mapa 6, 2019); Overture Maps; Copernicus GLO-30 · cálculo do estudo em Python")
# desenho das rotas para o AutoCAD
dxf = QgsDxfExport()
dxf.setDestinationCrs(crs)
camadas = [a, b, c, pontos, rios, faixa]
dxf.addLayers([QgsDxfExport.DxfLayer(l) for l in camadas])
dxf.setExtent(QgsGeometry.unaryUnion([merged(a), merged(b), gc]).boundingBox().buffered(400))
dxf.setSymbologyScale(10000); dxf.setSymbologyExport(Qgis.FeatureSymbologyExport.PerFeature)
saida = QFile(str(EST / "rotas-coletor-itaipu.dxf"))
assert saida.open(QIODevice.WriteOnly | QIODevice.Truncate)
assert dxf.writeToFile(saida, "CP1252") == QgsDxfExport.ExportResult.Success
saida.close()
assert P.write(str(QM / "multicriterio.qgz"))
s.exportar(EST / "prancha-multicriterio-qgis", (("prancha-multicriterio-qgis-hd.jpg", 3000),))
print("prancha 03 ok")
app.exitQgis()
