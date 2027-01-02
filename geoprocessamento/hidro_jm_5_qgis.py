# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: projeto QGIS com caminhos relativos, cinco pranchas A3 e o mapa da página.

Uso: python-qgis-ltr.bat -P -s hidro_jm_5_qgis.py PASTA_RECORTES
Lê os dados em estudos/hidrologia-joao-mendes/qgis/dados e os números em geoprocessamento/dados.
"""
import json, re, shutil, sys, zipfile
from pathlib import Path
from osgeo import gdal, ogr, osr
from qgis.core import *
from qgis.PyQt.QtCore import Qt, QSize
from qgis.PyQt.QtGui import QColor, QFont, QImage

gdal.UseExceptions(); ogr.UseExceptions()
REC = Path(sys.argv[1])
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
EST = RAIZ / "estudos/hidrologia-joao-mendes"
QG = EST / "qgis"
DADOS, GRAF = QG / "dados", QG / "graficos"
res = json.loads((AQUI / "dados/hidro_jm_resultados.json").read_text(encoding="utf-8"))
MESES = "Janeiro/2027"
alt_res = json.loads((AQUI / "dados/hidro_jm_altura_leito.json").read_text(encoding="utf-8"))   # passo 4b

SRS = osr.SpatialReference(); SRS.ImportFromEPSG(31983); SRS.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

# ------------------------------------------------------------ camadas de contexto (ficam junto do projeto)
CTX = DADOS / "contexto.gpkg"
if CTX.exists():
    CTX.unlink()
_ds = ogr.GetDriverByName("GPKG").CreateDataSource(str(CTX))


def camada(nome, feicoes, campos=()):
    l = _ds.CreateLayer(nome, SRS, ogr.wkbUnknown)
    for c in campos:
        l.CreateField(ogr.FieldDefn(c, ogr.OFTString))
    for g, atr in feicoes:
        f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(g)
        for k, v in atr.items():
            f.SetField(k, v)
        l.CreateFeature(f)


def ler(caminho, nome=None):
    ds = ogr.Open(str(caminho))
    l = ds.GetLayerByName(nome) if nome else ds.GetLayer(0)
    saida = []
    for f in l:
        if f.geometry() is None:
            continue
        g = f.geometry().Clone(); g.FlattenTo2D()
        saida.append((g, f.items()))
    return saida


gj = AQUI / "dados/limite_niteroi.geojson"
g4674, g31983 = osr.SpatialReference(), SRS
g4674.ImportFromEPSG(4674); g4674.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
tr = osr.CoordinateTransformation(g4674, g31983)
niteroi = []
for g, _ in ler(gj):
    g.Transform(tr); niteroi.append((g, {}))
camada("niteroi", niteroi)
hidrogpkg = AQUI / "dados/hidrografia_niteroi.gpkg"
camada("mar", [(g.MakeValid(), {}) for g, _ in ler(hidrogpkg, "mar")])
camada("vizinhos", [(g.MakeValid(), {}) for g, _ in ler(hidrogpkg, "vizinhos")])
uso = ler(REC / "sigeo/uso_solo_sigeo.geojson")
camada("lagoas", [(g, {}) for g, a in uso if a["Uso_do_Sol"] == "Corpo hídrico" and g.GetArea() > 5e5])
camada("sub_bacias_sigeo", [(g, {"nome": a["BACIAS"]}) for g, a in ler(REC / "sigeo/sub_bacias_sigeo.geojson")], ("nome",))
bacia_g = ler(DADOS / "bacia_mdt.gpkg")[0][0]
lotes = []
for g, a in uso:
    if a["Uso_do_Sol"].strip() in ("Não edificado", "Subutilizado") and g.Intersects(bacia_g):
        i = g.Intersection(bacia_g)
        if i and not i.IsEmpty() and i.GetArea() > 1:
            lotes.append((i, {"uso": a["Uso_do_Sol"].strip()}))
camada("lotes_adensamento", lotes, ("uso",))
# máscara: tudo o que está fora da bacia, para clarear o entorno
x0, x1, y0, y1 = bacia_g.GetEnvelope()
anel = ogr.Geometry(ogr.wkbLinearRing)
for x, y in ((x0 - 20000, y0 - 20000), (x1 + 20000, y0 - 20000), (x1 + 20000, y1 + 20000), (x0 - 20000, y1 + 20000), (x0 - 20000, y0 - 20000)):
    anel.AddPoint_2D(x, y)
fundo = ogr.Geometry(ogr.wkbPolygon); fundo.AddGeometry(anel)
camada("entorno", [(fundo.Difference(bacia_g), {})])
_ds = None
# sombreado com o mesmo recorte de contexto já gravado no passo 1

# ------------------------------------------------------------ QGIS
app = QgsApplication([], True)
app.initQgis()
P = QgsProject.instance()
crs = QgsCoordinateReferenceSystem("EPSG:31983")
P.setCrs(crs)
P.setTitle("Bacia do rio João Mendes (Niterói): chuva e escoamento")
P.setFilePathStorage(Qgis.FilePathType.Relative)
md = P.metadata(); md.setAuthor("Amanda M. P. Rodrigues, estudante de Engenharia"); P.setMetadata(md)
P.setFileName(str(QG / "bacia_joao_mendes.qgz"))
TINTA, SUAVE, AZUL, CLARO = "#15202a", "#5b6b7a", "#0a63c9", "#eaf1fc"


def vet(nome, titulo, arquivo=CTX, camada_=None):
    l = QgsVectorLayer(f"{arquivo}|layername={camada_ or nome}", titulo, "ogr")
    assert l.isValid(), nome
    return l


def ras(arquivo, titulo):
    l = QgsRasterLayer(str(DADOS / arquivo), titulo)
    assert l.isValid(), arquivo
    return l


def fill(l, cor, borda="#000000", larg=0.0, estilo="solid"):
    d = {"color": cor, "outline_color": borda, "outline_width": str(larg or 0.1), "outline_style": estilo if larg else "no"}
    l.renderer().setSymbol(QgsFillSymbol.createSimple(d))
    return l


def contorno(l, cor, larg, estilo="solid"):
    l.renderer().setSymbol(QgsFillSymbol.createSimple({"style": "no", "outline_color": cor, "outline_width": str(larg),
                                                       "outline_style": estilo, "joinstyle": "round"}))
    return l


def linha(l, cor, larg):
    l.renderer().setSymbol(QgsLineSymbol.createSimple({"line_color": cor, "line_width": str(larg), "capstyle": "round",
                                                       "joinstyle": "round"}))
    return l


def formato(tam, cor=TINTA, neg=False, halo=False):
    f = QFont("Segoe UI"); f.setBold(neg)
    t = QgsTextFormat(); t.setFont(f); t.setSize(tam); t.setColor(QColor(cor))
    if halo:
        b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.9); b.setColor(QColor("white")); t.setBuffer(b)
    return t


def rotular(l, expressao, tam, cor=TINTA, na_linha=False):
    s = QgsPalLayerSettings(); s.fieldName = expressao; s.isExpression = True
    s.setFormat(formato(tam, cor, True, True))
    s.placement = Qgis.LabelPlacement.Curved if na_linha else Qgis.LabelPlacement.OverPoint
    s.mergeLines = True
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


def classes_raster(l, itens, opacidade=1.0, discreto=True):
    """itens: (limite_superior, cor, rótulo)."""
    sh = QgsColorRampShader()
    sh.setColorRampType(QgsColorRampShader.Discrete if discreto else QgsColorRampShader.Interpolated)
    sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), r) for v, c, r in itens])
    rs = QgsRasterShader(); rs.setRasterShaderFunction(sh)
    l.setRenderer(QgsSingleBandPseudoColorRenderer(l.dataProvider(), 1, rs))
    l.renderer().setOpacity(opacidade)
    return l


def categorias_raster(l, itens, opacidade=1.0):
    cl = [QgsPalettedRasterRenderer.Class(v, QColor(c), r) for v, c, r in itens]
    l.setRenderer(QgsPalettedRasterRenderer(l.dataProvider(), 1, cl))
    l.renderer().setOpacity(opacidade)
    return l


HIPSO = [(5, "#4f9d69", "0 a 5"), (20, "#8cc27a", "5 a 20"), (50, "#d6dd8c", "20 a 50"), (100, "#f0cf77", "50 a 100"),
         (200, "#d99a58", "100 a 200"), (float("inf"), "#a8694a", "mais de 200")]
CN_CL = [(60, "#feeddc", "até 60"), (70, "#fdd0a2", "60 a 70"), (75, "#fdae6b", "70 a 75"), (80, "#fd8d3c", "75 a 80"),
         (90, "#e0590f", "80 a 90"), (float("inf"), "#8c2d04", "mais de 90")]
USO = [(1, "#3f8f52", "Vegetação arbórea"), (2, "#f2b36b", "Residencial"), (3, "#b4508c", "Comércio, serviço, misto e industrial"),
       (4, "#8a3b2e", "Ocupação desordenada e favela"), (5, "#7c6fd0", "Institucional e equipamentos"),
       (6, "#c9e59a", "Lazer, agrícola e sem informação"), (7, "#f7ec6e", "Não edificado ou subutilizado"),
       (8, "#8cc4f2", "Água"), (9, "#9a9a9a", "Rocha"), (10, "#5f5f5f", "Exploração mineral"),
       (11, "#dcefc2", "Área aberta sem lote"), (12, "#c3c9d1", "Vias e construído sem lote")]

somb = ras("sombreado.tif", "Sombreado do relevo")
somb.setRenderer(QgsSingleBandGrayRenderer(somb.dataProvider(), 1))
ce = QgsContrastEnhancement(somb.dataProvider().dataType(1)); ce.setMinimumValue(0); ce.setMaximumValue(255)
ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum); somb.renderer().setContrastEnhancement(ce)
somb.renderer().setOpacity(0.6)
mdt = classes_raster(ras("mdt_bacia_5m.tif", "Altitude (m), MDT 2019"), HIPSO, 0.78)
mdt.setBlendMode(__import__("qgis.PyQt.QtGui", fromlist=["QPainter"]).QPainter.CompositionMode_Multiply)
cob = categorias_raster(ras("cobertura_uso.tif", "Uso e cobertura (SIGeo 2023 + WorldCover 2021)"), USO)
cn = {c: classes_raster(ras(f"cn_{c}.tif", f"CN {c} (solo provável)"), CN_CL) for c in ("atual", "adensamento", "mb1985", "mb2024")}
# classes e cores da legenda oficial do MapBiomas, Coleção 11
MB_CL = [(3, "#1f8d49", "Formação florestal"), (49, "#02d659", "Restinga arbórea"), (11, "#519799", "Campo alagado e área pantanosa"),
         (12, "#d6bc74", "Formação campestre"), (15, "#edde8e", "Pastagem"), (21, "#ffefc3", "Mosaico de usos"),
         (24, "#d4271e", "Área urbanizada"), (25, "#db4d4f", "Outra área não vegetada"), (33, "#2532e4", "Rio, lago e oceano")]
mb = {a: categorias_raster(ras(f"mapbiomas_{a}.tif", f"MapBiomas {a} (Coleção 11)"), MB_CL) for a in (1985, 2024)}

solos = vet("solos", "Solos (Embrapa 1:250.000)", DADOS / "solos_bacia.gpkg")
cats = []
for ordem, cor, rot in (("ARGISSOLO", "#eba766", "Argissolo Vermelho-Amarelo"), ("GLEISSOLO", "#84a9cf", "Gleissolo"), ("", "#bfe0fb", "Água")):
    cats.append(QgsRendererCategory(ordem, QgsFillSymbol.createSimple({"color": cor, "outline_color": "#5b6b7a", "outline_width": "0.2"}), rot))
solos.setRenderer(QgsCategorizedSymbolRenderer("ordem", cats))
rotular(solos, "CASE WHEN \"ordem\" <> '' AND $area > 150000 THEN \"sigla\" END", 7)

bacia = contorno(vet("bacia", "Bacia delimitada no MDT", DADOS / "bacia_mdt.gpkg"), TINTA, 0.7)
oficial = contorno(vet("bacia_oficial", "Limite oficial (SIGeo)", DADOS / "bacia_oficial_sigeo.gpkg"), "#d6336c", 0.55, "dash")
rios = linha(vet("hidrografia", "Hidrografia (SIGeo)", DADOS / "hidrografia_bacia.gpkg"), "#1c7ed6", 0.3)
rios_jm = linha(vet("hidrografia", "Rio João Mendes", DADOS / "hidrografia_bacia.gpkg"), "#0b4a8f", 0.9)
rios_jm.setSubsetString("\"nome\" = 'Rio João Mendes'")
rotular(rios_jm, "\"nome\"", 8, "#0b4a8f", True)
foz = vet("exutorio", "Exutório", DADOS / "exutorio.gpkg")
foz.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#d6336c", "outline_color": "white", "outline_width": "0.6", "size": "3.6"}))
lagoas = fill(vet("lagoas", "Lagoas"), "#bfe0fb", "#3b82c4", 0.25)
rotular(lagoas, "CASE WHEN x(point_on_surface($geometry)) > 699800 THEN 'Lagoa de Itaipu' ELSE 'Lagoa de Piratininga' END", 8, "#0b4a8f")
vizinhas = contorno(vet("sub_bacias_sigeo", "Outras sub-bacias (SIGeo)"), "#8a97a6", 0.25, "dot")
entorno = fill(vet("entorno", "Entorno clareado"), "255,255,255,140")
lotes_l = fill(vet("lotes_adensamento", "Lotes do cenário de adensamento"), "0,0,0,0", "#3a3a3a", 0.08)
nit = fill(vet("niteroi", "Niterói"), "#ffffff", TINTA, 0.3)
nit_loc = fill(vet("niteroi", "Niterói (localização)"), "#ffffff", TINTA, 0.25)
mar = fill(vet("mar", "Mar e baía"), "#cfe3f7")
viz = fill(vet("vizinhos", "Municípios vizinhos"), "#e3e7ec", "#aab4bf", 0.2)
bacia_loc = fill(vet("bacia", "Bacia (localização)", DADOS / "bacia_mdt.gpkg"), "214,51,108,150", "#d6336c", 0.4)

# o que as fontes já dizem sobre alagamento no rio (hidro_jm_0c_ocorrencias.py)
oco = vet("ocorrencias", "Alagamento e monitoramento no rio, segundo as fontes", DADOS / "ocorrencias.gpkg")
OCO = [("6", "#e8590c", "Alagamento registrado (PMSB, ponto 6)"), ("S", "#5f3dc4", "Sensor de nível (Defesa Civil)"),
       ("G", "#212529", "Galeria trocada em 2005")]
oco.setRenderer(QgsCategorizedSymbolRenderer("codigo", [QgsRendererCategory(c, QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": cor, "outline_color": "white", "outline_width": "0.6", "size": "4.4"}), rot) for c, cor, rot in OCO]))
rot_oco = QgsPalLayerSettings()
rot_oco.fieldName = ("CASE WHEN \"codigo\" = '6' THEN 'Alagamento' WHEN \"codigo\" = 'S' THEN 'Sensor de nível' "
                     "ELSE 'Galeria de 2005' END")
rot_oco.isExpression = True; rot_oco.setFormat(formato(8, TINTA, True, True))
# lado de cada rótulo fixado: o ponto de alagamento fica 270 m da galeria e um rótulo escondia o outro
rot_oco.placement = Qgis.LabelPlacement.OverPoint
dd = QgsPropertyCollection()
dd.setProperty(QgsPalLayerSettings.Property.OffsetQuad, QgsProperty.fromExpression("CASE WHEN \"codigo\" = '6' THEN 3 WHEN \"codigo\" = 'G' THEN 5 ELSE 2 END"))
dd.setProperty(QgsPalLayerSettings.Property.OffsetXY, QgsProperty.fromExpression("CASE WHEN \"codigo\" = '6' THEN '-2.8,0' WHEN \"codigo\" = 'G' THEN '2.8,0' ELSE '2,-2' END"))
rot_oco.setDataDefinedProperties(dd); rot_oco.offsetUnits = Qgis.RenderUnit.Millimeters
rot_oco.priority = 10
regra = rot_oco.placementSettings(); regra.setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
rot_oco.setPlacementSettings(regra)
oco.setLabeling(QgsVectorLayerSimpleLabeling(rot_oco)); oco.setLabelsEnabled(True)

raiz = P.layerTreeRoot()
grupos = {
    "Base": [oco, foz, rios_jm, rios, bacia, oficial, vizinhas, lagoas, entorno],
    "Relevo": [mdt, somb],
    "Uso, cobertura e solos": [lotes_l, cob, solos],
    "Número da curva": [cn["atual"], cn["adensamento"], cn["mb1985"], cn["mb2024"]],
    "Cobertura histórica (MapBiomas)": [mb[2024], mb[1985]],
    "Localização": [bacia_loc, nit_loc, viz, mar, nit],
}
for nome, camadas_ in grupos.items():
    g = raiz.addGroup(nome)
    for l in camadas_:
        P.addMapLayer(l, False); g.addLayer(l)
for l in (solos, cn["adensamento"], cn["mb1985"], cn["mb2024"], mb[1985], mb[2024]):
    raiz.findLayer(l.id()).setItemVisibilityChecked(False)

# ------------------------------------------------------------ peças das pranchas
L = None


def por(i, x, y, w=None, h=None):
    L.addLayoutItem(i)
    if w is not None:
        i.attemptResize(QgsLayoutSize(w, h))
    i.attemptMove(QgsLayoutPoint(x, y))
    return i


def caixa(x, y, w, h, cor="#ffffff", borda=TINTA, larg=0.25):
    s = QgsLayoutItemShape(L); s.setShapeType(QgsLayoutItemShape.Rectangle)
    d = {"color": cor, "outline_color": borda, "outline_width": str(larg), "outline_style": "solid" if larg else "no"}
    s.setSymbol(QgsFillSymbol.createSimple(d))
    return por(s, x, y, w, h)


def texto(t, x, y, w, h, tam, cor=TINTA, neg=False, alinhar=Qt.AlignLeft, vert=Qt.AlignTop):
    i = QgsLayoutItemLabel(L); i.setText(t); i.setTextFormat(formato(tam, cor, neg))
    i.setMarginX(0); i.setMarginY(0); i.setHAlign(alinhar); i.setVAlign(vert)
    return por(i, x, y, w, h)


def secao(t, x, y, w=109):
    texto(t, x, y, w, 5, 9.5, neg=True)
    caixa(x, y + 5.6, w, 0.35, TINTA, TINTA, 0)


def tabela(x, y, larguras, linhas, alt=5.4, tam=7, cabecalho=True):
    for i, l in enumerate(linhas):
        cx = x
        for j, (v, w) in enumerate(zip(l, larguras)):
            texto(v, cx, y + i * alt, w - 0.5, alt - 0.6, tam, TINTA, cabecalho and i == 0,
                  Qt.AlignLeft if j == 0 else Qt.AlignRight, Qt.AlignVCenter)
            cx += w
        caixa(x, y + (i + 1) * alt - 0.35, sum(larguras), 0.15, "#aab4bf", "#aab4bf", 0)
    return y + len(linhas) * alt


def chave(x, y, rotulo, cor, tipo="area", borda="#8a97a6", w=46, tam=6.8):
    if tipo == "area":
        caixa(x, y + 0.6, 6, 3, cor, borda, 0.15)
    elif tipo == "linha":
        caixa(x, y + 1.7, 6, 0.8, cor, cor, 0)
    elif tipo == "tracejado":
        for k in range(3):
            caixa(x + k * 2.2, y + 1.8, 1.5, 0.6, cor, cor, 0)
    elif tipo == "ponto":
        s = QgsLayoutItemShape(L); s.setShapeType(QgsLayoutItemShape.Ellipse)
        s.setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_color": "white", "outline_width": "0.4"}))
        por(s, x + 1.6, y + 0.7, 3, 3)
    texto(rotulo, x + 7.5, y, w, 4.2, tam, vert=Qt.AlignVCenter)


def mapa(x, y, w, h, camadas_, escala, intervalo, centro, anot=True, barra=True, norte=True):
    m = QgsLayoutItemMap(L); por(m, x, y, w, h); m.setCrs(crs)
    cx_, cy_ = centro
    meia_w, meia_h = w * escala / 2000, h * escala / 2000
    m.setExtent(QgsRectangle(cx_ - meia_w, cy_ - meia_h, cx_ + meia_w, cy_ + meia_h))
    m.setLayers(camadas_); m.setKeepLayerSet(True); m.setBackgroundColor(QColor("#ffffff"))
    m.setFrameEnabled(True); m.setFrameStrokeColor(QColor(TINTA)); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
    if anot:
        g = QgsLayoutItemMapGrid("UTM 23S", m); m.grids().addGrid(g)
        g.setStyle(QgsLayoutItemMapGrid.Cross); g.setIntervalX(intervalo); g.setIntervalY(intervalo); g.setCrossLength(2)
        g.setLineSymbol(QgsLineSymbol.createSimple({"line_color": "#6b7885", "line_width": "0.15"}))
        g.setAnnotationEnabled(True); g.setAnnotationPrecision(0); g.setAnnotationTextFormat(formato(5.5, SUAVE))
        for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Bottom):
            g.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, lado)
        g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)
        g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Top)
        g.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
    if norte:
        caixa(x + w - 11, y + 3, 8, 11)
        texto("▲\nN", x + w - 11, y + 3.8, 8, 10, 8.5, neg=True, alinhar=Qt.AlignHCenter)
    if barra:
        seg = 500 if escala <= 30000 else 1000
        largura = 4 * seg / escala * 1000 * (1 if escala <= 30000 else 0.5)
        n_seg = 4 if escala <= 30000 else 2
        caixa(x + w - largura - 15, y + h - 13, largura + 12, 10)
        e = QgsLayoutItemScaleBar(L); e.setStyle("Single Box"); e.setLinkedMap(m); e.setUnits(Qgis.DistanceUnit.Meters)
        e.setUnitLabel("m"); e.setNumberOfSegments(n_seg); e.setNumberOfSegmentsLeft(0); e.setUnitsPerSegment(seg); e.setHeight(1.6)
        e.setTextFormat(formato(6)); por(e, x + w - largura - 12, y + h - 11.8)
    return m


def nova_prancha(nome, titulo):
    global L
    L = QgsPrintLayout(P); L.initializeDefaults(); L.setName(nome)
    L.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297))
    caixa(6, 6, 408, 285, "255,255,255,0", TINTA, 0.5)
    caixa(12, 10, 281, 11, CLARO, CLARO, 0)
    texto(titulo, 12, 10, 281, 11, 13, neg=True, alinhar=Qt.AlignHCenter, vert=Qt.AlignVCenter)
    return L


def carimbo(numero, escala_txt):
    caixa(299, 250, 109, 37, CLARO, TINTA, 0.25)
    texto("CHUVA E ESCOAMENTO · BACIA DO RIO JOÃO MENDES", 303, 253, 103, 5, 8.2, neg=True)
    texto(f"Prancha {numero}/04 · A3 · {escala_txt} · {MESES}\nProjeção UTM, fuso 23S · Datum SIRGAS 2000 (EPSG:31983)\n"
          "Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia\nFeito no QGIS 3.44 e GRASS 8.5", 303, 260, 103, 16, 7)
    texto("EXERCÍCIO ACADÊMICO. Modelo não calibrado, sem ART/TRT.\nNão usar para projeto, obra ou alerta de inundação.",
          303, 277, 103, 8, 6.6, "#b03a12", True)
    P.layoutManager().addLayout(L)


def virg(v, c=1):
    return f"{v:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def localizacao(y):
    secao("LOCALIZAÇÃO", 299, y)
    m = QgsLayoutItemMap(L); por(m, 299, y + 8, 58, 40); m.setCrs(crs)
    ext = nit_loc.extent(); ext.grow(900); m.zoomToExtent(ext)
    m.setLayers([bacia_loc, nit_loc, viz, mar]); m.setKeepLayerSet(True); m.setBackgroundColor(QColor("#e3e7ec"))
    m.setFrameEnabled(True); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.25))
    texto("Município de Niterói (RJ).\n\nEm rosa: a bacia do rio\nJoão Mendes, na Região\nOceânica.\n\nCinza: municípios\nvizinhos. Azul: mar e baía.\n\nFontes: IBGE (limite) e\nPlano Diretor 2019 (mar).",
          361, y + 9, 47, 38, 7)


env = bacia_g.GetEnvelope()
eo = ler(DADOS / "bacia_oficial_sigeo.gpkg")[0][0].GetEnvelope()
# centro do retângulo que abrange a bacia delimitada e o limite oficial
CENTRO = ((min(env[0], eo[0]) + max(env[1], eo[1])) / 2, (min(env[2], eo[2]) + max(env[3], eo[3])) / 2)
CENTRO_BACIA = ((env[0] + env[1]) / 2, (env[2] + env[3]) / 2)
m_ = res["morfometria"]; d_ = res["delimitacao"]
tc = res["tc_h"]
exportar = []

# ============================================================ prancha 01
nova_prancha("Prancha 01 - Bacia e relevo", "BACIA DO RIO JOÃO MENDES  ·  DELIMITAÇÃO, RELEVO E DRENAGEM")
mp = mapa(20, 25, 271, 240, [oco, foz, rios_jm, rios, oficial, bacia, lagoas, vizinhas, entorno, mdt, somb], 25000, 1000,
          (CENTRO[0], CENTRO[1] - 150))
texto("Fontes: MDT 2019, Prefeitura de Niterói (Zenodo 15608807, CC BY 4.0), reamostrado a 5 m; hidrografia, sub-bacias, corpos d'água e logradouros, SIGeo Niterói.\n"
      "Alagamento: PMSB de Niterói (2015), tabela 39. Sensor: Plano de Contingência da Defesa Civil 2025-2026, posição aproximada. Galeria: Galvão (2010), UFF.\n"
      "Delimitação D8 no GRASS (r.watershed) com a hidrografia oficial rebaixada em 5 m no relevo. Consulta em 01/01/2027.",
      18, 272.5, 276, 14, 6.5)
secao("LEGENDA", 299, 11)
texto("Altitude (m)", 299, 18.5, 40, 4, 7.5, neg=True)
for i, (_, cor, rot) in enumerate(HIPSO):
    chave(299 + (i % 3) * 36, 23 + (i // 3) * 4.6, rot, cor, w=27)
chave(299, 34, "Bacia no MDT", TINTA, "linha"); chave(353, 34, "Limite oficial (SIGeo)", "#d6336c", "tracejado")
chave(299, 38.6, "Rio João Mendes", "#0b4a8f", "linha"); chave(353, 38.6, "Demais cursos d'água", "#1c7ed6", "linha")
chave(299, 43.2, "Exutório (foz)", "#d6336c", "ponto"); chave(353, 43.2, "Lagoas", "#bfe0fb")
chave(299, 47.8, "Alagamento (PMSB)", "#e8590c", "ponto"); chave(353, 47.8, "Sensor de nível", "#5f3dc4", "ponto")
chave(299, 52.4, "Galeria de 2005", "#212529", "ponto")
localizacao(58)
secao("MORFOMETRIA", 299, 108)
y = tabela(299, 115, (82, 27), [
    ("Área de drenagem (limite oficial: %s km²)" % virg(res["oficial"]["area_geometria_km2"], 2), virg(m_["area_km2"], 2) + " km²"),
    ("Sobreposição com o limite oficial", virg(100 * d_["com_hidrografia"]["sobreposicao_iou"], 0) + "%"),
    ("Perímetro (contorno generalizado em 30 m)", virg(m_["perimetro_km"], 1) + " km"),
    ("Coeficiente de compacidade (Kc) · fator de forma (Kf)", virg(m_["kc"], 2) + " · " + virg(m_["kf"], 2)),
    ("Altitude mínima · média · máxima", f"{virg(m_['cota_min_m'], 0)} · {virg(m_['cota_media_m'], 0)} · {virg(m_['cota_max_m'], 0)} m"),
    ("Declividade média · mediana do terreno", f"{virg(m_['decl_media_pct'], 0)}% · {virg(m_['decl_mediana_pct'], 0)}%"),
    ("Talvegue mais longo", virg(m_["talvegue_km"], 2) + " km"),
    ("Declividade do talvegue (trecho 10–85%)", virg(100 * m_["decl_talvegue_1085_m_m"], 2) + "%"),
    ("Hidrografia SIGeo na bacia", virg(m_["hidrografia_sigeo_km"], 1) + " km"),
    ("Densidade de drenagem (SIGeo)", virg(m_["dd_sigeo_km_km2"], 2) + " km/km²"),
    ("Tempo de concentração adotado (Kirpich)", virg(res["tc_adotado_h"]) + " h"),
    ("Outras fórmulas: Dooge · retardo do SCS", f"{virg(tc['Dooge'], 2)} · {virg(tc['SCS (retardo, CN atual)'], 2)} h"),
], alt=4.9, cabecalho=False)
pic = QgsLayoutItemPicture(L); pic.setPicturePath(str(GRAF / "morfometria.svg")); por(pic, 299, 177, 109, 42)
secao("NOTAS", 299, 221)
texto("Kirpich foi escolhida pelo desempenho em bacias urbanas de até 26 km² (Silveira,\n2005), com erro padrão de 39%.\n"
      "O perímetro e a densidade de drenagem dependem da resolução usada.\nNa planície, canais, pontes e aterros podem desviar o divisor real.\n"
      "O atributo do SIGeo informa 14,86 km², mas o polígono mede " + virg(res["oficial"]["area_geometria_km2"], 2) + " km².", 299, 228, 109, 21, 6.8)
carimbo("01", "Escala 1:25.000")
exportar.append((L, "AmandaRodrigues_JoaoMendes_Prancha01_BaciaRelevo"))

# ============================================================ prancha 02
nova_prancha("Prancha 02 - Cobertura e solos", "BACIA DO RIO JOÃO MENDES  ·  USO, COBERTURA E SOLOS")
texto("Uso e cobertura do solo (atual)", 20, 24, 132, 5, 9.5, neg=True)
texto("Solos (ordem e unidade de mapeamento)", 160, 24, 132, 5, 9.5, neg=True)
mapa(20, 30, 132, 140, [foz, rios_jm, bacia, lagoas, entorno, cob], 50000, 2000, CENTRO_BACIA, barra=True)
mapa(160, 30, 132, 140, [foz, rios_jm, bacia, lagoas, solos], 50000, 2000, CENTRO_BACIA, barra=True)
texto("Área por classe em cada cenário (km²)", 18, 180, 274, 5, 9.5, neg=True)
u = res["uso_area_km2"]
nomes = [n for _, _, n in USO]
linhas_ = [("Classe", "Atual", "Adensamento")]
for n in nomes:
    if any(n in u[c] for c in u):
        linhas_.append((n,) + tuple(virg(u[c].get(n, 0), 2) if u[c].get(n, 0) else "–" for c in ("atual", "adensamento")))
tabela(18, 186, (156, 60, 60), linhas_, alt=5.4, tam=7)
texto("Fontes: uso do solo, SIGeo Niterói (2023), camada 175; ruas e vazios sem polígono classificados pelo ESA WorldCover 2021 v200 (CC BY 4.0); "
      "solos, Embrapa Solos,\nmapa de reconhecimento de baixa intensidade do RJ, 1:250.000 (GeoInfo, CC BY-NC). Consulta em 01/01/2027.", 18, 273, 276, 12, 6.5)
secao("LEGENDA", 299, 11)
texto("Uso e cobertura", 299, 18.5, 60, 4, 7.5, neg=True)
for i, (_, cor, rot) in enumerate(USO):
    chave(299, 23 + i * 4.5, rot, cor, w=90)
texto("Solos", 299, 79, 60, 4, 7.5, neg=True)
chave(299, 84, "Argissolo Vermelho-Amarelo (PVAd)", "#eba766", w=90)
chave(299, 88.5, "Gleissolo Háplico e Tiomórfico (GXbd, GJi)", "#84a9cf", w=90)
chave(299, 93, "Água", "#bfe0fb", w=90)
chave(299, 97.5, "Limite da bacia", TINTA, "linha", w=90)
secao("GRUPO HIDROLÓGICO (SCS)", 299, 106)
g = res["solo_ordem_km2"]
tabela(299, 113, (35, 20, 18, 17, 19), [
    ("Solo", "Área", "Mais perm.", "Provável", "Menos perm."),
    ("Argissolo", virg(g["Argissolo"], 2) + " km²", "B", "C", "D"),
    ("Gleissolo", virg(g["Gleissolo"], 2) + " km²", "D", "D", "D"),
], alt=5.6)
texto("Classificação de Sartori et al. (2005). O mapa 1:250.000 não informa se o Argissolo\ntem mudança textural abrupta, que decide entre B, C e D: por isso as três hipóteses.", 299, 131, 109, 9, 6.6)
secao("PREMISSAS DE IMPERMEABILIZAÇÃO", 299, 143)
fi = res["fracao_impermeavel"]
tabela(299, 150, (82, 27), [(k, virg(100 * v, 0) + "%") for k, v in fi.items()], alt=5, cabecalho=False)
texto("Fração impermeável adotada em cada classe (testada com 15 pontos a mais e a\nmenos). O WorldCover marca como construídos %s%% dos lotes residenciais."
      % virg(res["worldcover_construido_pct"]["Residencial"], 0), 299, 182, 109, 9, 6.6)
localizacao(197)
carimbo("02", "Escala 1:50.000")
exportar.append((L, "AmandaRodrigues_JoaoMendes_Prancha02_CoberturaSolos"))

# ============================================================ prancha 03
nova_prancha("Prancha 03 - CN e escoamento", "BACIA DO RIO JOÃO MENDES  ·  NÚMERO DA CURVA E ESCOAMENTO")
cnp = res["cn"]["provavel"]
texto(f"Atual (SIGeo 2023) · CN {virg(cnp['atual'])}", 20, 24, 132, 5, 9.5, neg=True)
texto(f"Adensamento (hipótese de teto) · CN {virg(cnp['adensamento'])}", 160, 24, 132, 5, 9.5, neg=True)
mapa(20, 30, 132, 118, [foz, rios_jm, bacia, lagoas, entorno, lotes_l, cn["atual"]], 50000, 2000, CENTRO_BACIA, barra=True)
mapa(160, 30, 132, 118, [foz, rios_jm, bacia, lagoas, entorno, cn["adensamento"]], 50000, 2000, CENTRO_BACIA, barra=True)
for x_, arq in ((16, "hidrograma_tr25"), (156, "escoamento_tr")):
    pic = QgsLayoutItemPicture(L); pic.setPicturePath(str(GRAF / f"{arq}.svg")); por(pic, x_, 162, 136, 96)
texto("Fontes: CN pelas tabelas do TR-55 (USDA NRCS, 1986), umidade antecedente II, Ia = 0,2 S; chuva pela equação IDF do SGB/CPRM (2013), estação Horto Florestal 02243236,\n"
      "em hietograma de 24 h por blocos alternados; vazão pelo hidrograma unitário do SCS. Sem série de vazão no rio: valores não calibrados.", 18, 273, 276, 12, 6.5)
secao("LEGENDA", 299, 11)
texto("Número da curva (CN), solo provável", 299, 18.5, 80, 4, 7.5, neg=True)
for i, (_, cor, rot) in enumerate(CN_CL):
    chave(299 + (i % 3) * 36, 23 + (i // 3) * 4.6, rot, cor, w=27)
chave(299, 33, "Lotes do adensamento", "255,255,255,0", borda="#1d1d1d", w=45); chave(353, 33, "Limite da bacia", TINTA, "linha", w=45)
secao("ESCOAMENTO EM 24 H (solo provável)", 299, 42)
tab = {(r["TR_anos"], r["cenario"]): r for r in res["tabela"] if r["solo"] == "provavel"}
linhas_ = [("TR (anos)", "Chuva", "Atual", "Adens.", "Pico atual", "Pico adens.")]
for T in (2, 10, 25, 50, 100):
    a, b = tab[T, "atual"], tab[T, "adensamento"]
    linhas_.append((str(T), virg(a["P_mm"], 0) + " mm", virg(a["Pe_mm"], 0) + " mm", virg(b["Pe_mm"], 0) + " mm",
                    virg(a["Qp_m3s"], 0) + " m³/s", virg(b["Qp_m3s"], 0) + " m³/s"))
tabela(299, 49, (19, 18, 17, 17, 19, 19), linhas_, alt=5.6)
secao("A CONCLUSÃO MUDA COM O SOLO?", 299, 87)
linhas_ = [("Volume a mais, TR 25", "Mais perm.", "Provável", "Menos perm.")]
vals = [res["efeitos"]["25"][h]["adensamento_pct"] for h in ("mais_permeavel", "provavel", "menos_permeavel")]
linhas_.append(("Adensamento (× atual)",) + tuple("+" + virg(v, 1) + "%" for v in vals))
tabela(299, 94, (52, 19, 19, 19), linhas_, alt=5.6)
texto("A direção não muda: adensar aumenta o volume nas três hipóteses.\nO efeito é bem menor que a incerteza sobre o grupo de solo.",
      299, 108, 109, 13, 6.8)
secao("SENSIBILIDADE DO PICO (TR 25, atual)", 299, 130)
sens = {r["caso"]: r for r in res["sensibilidade_TR25"]}
escolha = [("Base (solo provável)", "Base (solo provável, umidade II, Ia = 0,2 S)"), ("Argissolo no grupo B", "Solo mais permeável (Argissolo no grupo B)"),
           ("Argissolo no grupo D", "Solo menos permeável (Argissolo no grupo D)"), ("Gleissolo no grupo C", "Gleissolo no grupo C"),
           ("Gleissolo no grupo B", "Gleissolo no grupo B"), ("Solo já encharcado (umidade III)", "Umidade antecedente III (solo encharcado)"),
           ("Ia = 0,05 S", "Ia = 0,05 S (Woodward et al., 2003)"), ("Impermeável −15 pontos", "Impermeabilização 15 pontos menor"),
           ("Impermeável +15 pontos", "Impermeabilização 15 pontos maior"), ("Cobertura só pelo WorldCover", "Cobertura pelo WorldCover 2021"),
           ("Chuva de 3 h", "Chuva de 3 h em vez de 24 h"), ("Chuva de 6 h", "Chuva de 6 h em vez de 24 h"),
           ("Chuva de 12 h", "Chuva de 12 h em vez de 24 h")]
linhas_ = [("Caso", "Escoado", "Pico")]
for rot, ch in escolha:
    linhas_.append((rot, virg(sens[ch]["Pe_mm"], 0) + " mm", virg(sens[ch]["Qp_m3s"], 0) + " m³/s"))
for ini, fator in (("tc 39% menor", 0.61), ("tc 39% maior", 1.39)):
    v = next(r for r in res["sensibilidade_TR25"] if r["caso"].startswith(ini))
    linhas_.append((f"tc de {virg(res['tc_adotado_h'] * fator)} h (Kirpich ∓ 39%)", virg(v["Pe_mm"], 0) + " mm", virg(v["Qp_m3s"], 0) + " m³/s"))
tabela(299, 137, (65, 22, 22), linhas_, alt=4.4)
fx = res["faixa_pico_TR25"]
texto(f"Mudando uma premissa de cada vez, o pico vai de {virg(fx[0], 0)} a {virg(fx[1], 0)} m³/s. O que mais pesa\n"
      "é o tempo de concentração. A lagoa, a maré e o armazenamento na planície não\nentram no cálculo.",
      299, 209, 109, 13, 6.8)
secao("CENÁRIOS", 299, 224)
texto("Atual: uso do solo do SIGeo (2023).\n"
      "Adensamento: lotes não edificados ou subutilizados viram residenciais (teto).\n"
      "A comparação com 1985 está na prancha 04.", 299, 231, 109, 18, 6.8)
carimbo("03", "Mapas em 1:50.000")
exportar.append((L, "AmandaRodrigues_JoaoMendes_Prancha03_CNEscoamento"))

# ============================================================ prancha 04
nova_prancha("Prancha 04 - 1985 e 2024", "BACIA DO RIO JOÃO MENDES  ·  COBERTURA E ESCOAMENTO EM 1985 E 2024")
texto(f"1985 (MapBiomas) · CN {virg(cnp['mb1985'])}", 20, 24, 132, 5, 9.5, neg=True)
texto(f"2024 (MapBiomas) · CN {virg(cnp['mb2024'])}", 160, 24, 132, 5, 9.5, neg=True)
mapa(20, 30, 132, 133, [foz, rios_jm, bacia, lagoas, entorno, mb[1985]], 50000, 2000, CENTRO_BACIA, barra=True)
mapa(160, 30, 132, 133, [foz, rios_jm, bacia, lagoas, entorno, mb[2024]], 50000, 2000, CENTRO_BACIA, barra=True)
am = res["mapbiomas_area_km2"]
texto("Área por classe na bacia (km²)", 18, 178, 134, 5, 9.5, neg=True)
usadas = [(v, c, n) for v, c, n in MB_CL if n in am["1985"] or n in am["2024"]]
linhas_ = [("Classe do MapBiomas", "1985", "2024")]
for _, _, n in usadas:
    linhas_.append((n,) + tuple(virg(am[a].get(n, 0), 2) if am[a].get(n, 0) >= 0.005 else "–" for a in ("1985", "2024")))
tabela(18, 184, (88, 22, 22), linhas_, alt=5.4, tam=7)
pic = QgsLayoutItemPicture(L); pic.setPicturePath(str(GRAF / "hidrograma_mapbiomas.svg")); por(pic, 156, 176, 136, 92)
texto("Fontes: MapBiomas, Coleção 11 da série anual de cobertura e uso da terra (30 m, CC BY 4.0), anos 1985 e 2024, consulta em 01/01/2027. Mesmo método das demais pranchas:\n"
      "TR-55, umidade II, Ia = 0,2 S, solo provável, chuva IDF do SGB/CPRM (2013) em 24 h. Área urbanizada com 65% impermeável; mosaico de usos como área aberta regular.",
      18, 273, 276, 12, 6.5)
secao("LEGENDA", 299, 11)
for i, (_, cor, rot) in enumerate(usadas):
    chave(299 + (i % 2) * 55, 19 + (i // 2) * 4.6, rot, cor, w=46)
chave(299, 42.5, "Limite da bacia", TINTA, "linha", w=46)
secao("ESCOAMENTO EM 24 H (solo provável)", 299, 50)
linhas_ = [("TR (anos)", "Escoado 1985", "Escoado 2024", "Pico 1985", "Pico 2024")]
for T in (2, 10, 25, 50, 100):
    a, b = tab[T, "mb1985"], tab[T, "mb2024"]
    linhas_.append((str(T), virg(a["Pe_mm"], 0) + " mm", virg(b["Pe_mm"], 0) + " mm",
                    virg(a["Qp_m3s"], 0) + " m³/s", virg(b["Qp_m3s"], 0) + " m³/s"))
tabela(299, 57, (21, 23, 23, 21, 21), linhas_, alt=5.6)
secao("VOLUME A MAIS EM 2024, TR 25", 299, 95)
vals = [res["efeitos"]["25"][h]["historico_pct"] for h in ("mais_permeavel", "provavel", "menos_permeavel")]
tabela(299, 102, (52, 19, 19, 19), [("Grupo de solo", "Mais perm.", "Provável", "Menos perm."),
                                    ("2024 × 1985",) + tuple("+" + virg(v, 0) + "%" for v in vals)], alt=5.6)
nomes_p = {"Base (mosaico em condição regular, urbano 65% impermeável)": "Base adotada",
           "Mosaico de usos como área aberta em boa condição": "Mosaico como área aberta boa",
           "Mosaico de usos como lavoura": "Mosaico como lavoura",
           "Área urbanizada 15 pontos menos impermeável": "Urbano 50% impermeável",
           "Área urbanizada 15 pontos mais impermeável": "Urbano 80% impermeável",
           "Gleissolo no grupo C": "Gleissolo no grupo C", "Gleissolo no grupo B": "Gleissolo no grupo B",
           "1985 com 14% da bacia urbanizada, como em 1976": "1985 com 14% urbano (dado de 1976)",
           "1985 com 14% da bacia toda impermeável": "1985 com 14% impermeável"}
linhas_ = [("Premissa de cobertura", "CN 1985", "CN 2024", "Volume")]
for r in res["mapbiomas_sensibilidade_TR25"]:
    linhas_.append((nomes_p[r["caso"]], virg(r["CN_1985"]), virg(r["CN_2024"]), "+" + virg(r["volume_pct"], 0) + "%"))
tabela(299, 115, (52, 19, 19, 19), linhas_, alt=4.6)
u85, u24 = am["1985"]["Área urbanizada"], am["2024"]["Área urbanizada"]
co, fh = res["conferencias"], res["faixa_historico_TR25"]
secao("COMO LER", 299, 163)
texto(f"A área urbanizada passou de {virg(u85, 2)} para {virg(u24, 2)} km². O volume cresce bem menos porque o\n"
      "mosaico de usos de 1985 já escoava mais que mata e porque "
      f"{virg(co['construido_no_gleissolo_km2'])} dos {virg(co['construido_sigeo_km2'])} km²\n"
      "construídos hoje ficam em Gleissolo, onde o número da curva já era alto.\n"
      "O MapBiomas pode ver menos cidade do que havia: um estudo da UERJ fala em 14%\n"
      "da bacia urbanizada já em 1976. Mudando uma premissa, o grupo de solo ou a\n"
      f"duração da chuva de cada vez, o aumento fica entre {virg(fh[0], 0)}% e {virg(fh[1], 0)}%.", 299, 170, 109, 25, 6.8)
localizacao(197)
carimbo("04", "Mapas em 1:50.000")
exportar.append((L, "AmandaRodrigues_JoaoMendes_Prancha04_1985_2024"))

# ============================================================ mapa quadrado usado na página
L = QgsPrintLayout(P); L.initializeDefaults(); L.setName("Mapa da página - o que se sabe sobre o rio")
L.pageCollection().page(0).setPageSize(QgsLayoutSize(110, 110))
escala_pg = 1.06 * max(env[1] - env[0], env[3] - env[2]) / 0.110
mapa(0, 0, 110, 110, [oco, foz, rios_jm, rios, bacia, lagoas, entorno, mdt, somb], escala_pg, 1000, CENTRO_BACIA,
     anot=False, barra=False, norte=False)
caixa(2, 2, 47, 29, "255,255,255,235", "#aab4bf", 0.2)
for k, (rot, cor, tipo) in enumerate((("Alagamento (PMSB, 2015)", "#e8590c", "ponto"), ("Sensor de nível", "#5f3dc4", "ponto"),
                                      ("Galeria de 2005", "#212529", "ponto"), ("Rio João Mendes", "#0b4a8f", "linha"),
                                      ("Limite da bacia", TINTA, "linha"), ("Foz na lagoa de Itaipu", "#d6336c", "ponto"))):
    chave(3.5, 3 + k * 4.5, rot, cor, tipo, w=37, tam=7.5)
texto("Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia", 2, 105.5, 106, 3.5, 5.5, SUAVE, alinhar=Qt.AlignRight)
P.layoutManager().addLayout(L)
mapa_pagina = L

# ============================================================ altura acima do leito (hidro_jm_4b), triagem
AZUIS = [(1.0, "#0a4fc4", "até 1 m"), (2.0, "#2e8be6", "1 a 2 m"), (3.0, "#8fd0ff", "2 a 3 m")]
alt_leito = classes_raster(ras("altura_acima_leito_hand_m.tif", "Altura acima do leito (HAND), triagem"),
                           AZUIS + [(float("inf"), "0,0,0,0", "acima de 3 m")], 0.85)
sh = alt_leito.renderer().shader().rasterShaderFunction()
sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), r) for v, c, r in AZUIS]
                        + [QgsColorRampShader.ColorRampItem(float("inf"), QColor(0, 0, 0, 0), "acima de 3 m")])
ruas_cit = linha(vet("ruas_citadas", "Ruas citadas como alagadas", DADOS / "ruas_citadas_alagamento.gpkg"), "#ff9f0a", 0.9)
grupo_alt = raiz.insertGroup(0, "Altura acima do leito (triagem)")
for l in (ruas_cit, alt_leito):
    P.addMapLayer(l, False); grupo_alt.addLayer(l)
grupo_alt.setItemVisibilityChecked(False)
camadas_alt = [oco, ruas_cit, rios_jm, bacia, lagoas, entorno, alt_leito, mdt, somb]


def mapa_solto(x, y, w, h):
    m = QgsLayoutItemMap(L); por(m, x, y, w, h); m.setCrs(crs)
    m.setLayers(camadas_alt); m.setKeepLayerSet(True); m.setBackgroundColor(QColor("#ffffff"))
    return m


ext = bacia.extent()

# ============================================================ prancha 05 (complementar)
L = QgsPrintLayout(P); L.initializeDefaults(); L.setName("Prancha 05 - Altura acima do leito")
L.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297))
caixa(6, 6, 408, 285, "255,255,255,0", TINTA, 0.5)
caixa(12, 10, 281, 11, CLARO, CLARO, 0)
texto("BACIA DO RIO JOÃO MENDES  ·  ALTURA DO TERRENO ACIMA DO LEITO (TRIAGEM)", 12, 10, 281, 11, 13, neg=True,
      alinhar=Qt.AlignHCenter, vert=Qt.AlignVCenter)
m = mapa_solto(20, 25, 271, 240)
cx, cy = ext.center().x(), ext.center().y()
m.setExtent(QgsRectangle(cx - 271 * 12.5, cy - 240 * 12.5, cx + 271 * 12.5, cy + 240 * 12.5))
m.setFrameEnabled(True); m.setFrameStrokeColor(QColor(TINTA)); m.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
grade = QgsLayoutItemMapGrid("UTM 23S", m); m.grids().addGrid(grade)
grade.setStyle(QgsLayoutItemMapGrid.Cross); grade.setIntervalX(1000); grade.setIntervalY(1000); grade.setCrossLength(2)
grade.setLineSymbol(QgsLineSymbol.createSimple({"line_color": "#6b7885", "line_width": "0.15"}))
grade.setAnnotationEnabled(True); grade.setAnnotationPrecision(0); grade.setAnnotationTextFormat(formato(5.5, SUAVE))
for lado in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Bottom):
    grade.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, lado)
grade.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)
grade.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Top)
grade.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
caixa(280, 28, 8, 11); texto("▲\nN", 280, 28.8, 8, 10, 8.5, neg=True, alinhar=Qt.AlignHCenter)
caixa(190, 252, 98, 10)
e = QgsLayoutItemScaleBar(L); e.setStyle("Single Box"); e.setLinkedMap(m); e.setUnits(Qgis.DistanceUnit.Meters)
e.setUnitLabel("m"); e.setNumberOfSegments(4); e.setNumberOfSegmentsLeft(0); e.setUnitsPerSegment(500); e.setHeight(1.6)
e.setTextFormat(formato(6)); por(e, 194, 253.2)
texto("Fontes: MDT 2019, Prefeitura de Niterói (Zenodo 15608807, CC BY 4.0), reamostrado a 5 m; hidrografia e logradouros, SIGeo Niterói.\n"
      "Alagamento: PMSB de Niterói (2015), tabela 39. Ruas: Coluna do Gilson (2016 e 2023), A Seguir Niterói (2023) e Folha do Leste (2023); endereços na camada do projeto.\n"
      "Direções de escoamento D8 no GRASS (r.watershed). Consulta em 01/01/2027.", 18, 272.5, 276, 14, 6.5)

secao("LEGENDA", 299, 11)
texto("Altura do terreno acima do leito", 299, 18.5, 80, 4, 7.5, neg=True)
chaves = [(c, r, "area") for _, c, r in AZUIS] + [("#ff9f0a", "Rua citada como alagada", "linha"),
          ("#e8590c", "Alagamento (PMSB)", "ponto"), ("#5f3dc4", "Sensor de nível", "ponto"),
          ("#212529", "Galeria de 2005", "ponto"), ("#0b4a8f", "Rio João Mendes", "linha"), (TINTA, "Bacia no MDT", "linha")]
for i, (cor, rot, tipo) in enumerate(chaves):
    chave(299 + (i % 2) * 55, 23.5 + (i // 2) * 4.8, rot, cor, tipo)
secao("ÁREA E VIAS", 299, 52)
T = {t["h"]: t for t in alt_res["tabela"]}
tabela(299, 59, (37, 24, 24, 24), [("Altura", "Área", "Da bacia", "Vias")] +
       [(f"até {virg(h)} m", virg(T[h]["km2"], 2) + " km²", virg(T[h]["pct"]) + "%", virg(T[h]["vias_km"]) + " km") for h in (1.0, 2.0, 3.0)])
secao("TESTE COM AS RUAS CITADAS", 299, 85)
C = {x["h"]: x for x in alt_res["conjunto"] if x["limiar"] == alt_res["limiar_km2"]}
tabela(299, 92, (25, 20, 20, 20, 24), [("Altura", "Citadas", "Bacia", "Planície", "Sorteios")] +
       [(f"até {virg(h)} m", virg(C[h]["ruas_citadas_pct"], 0) + "%", virg(C[h]["bacia"]["media_ruas_pct"], 0) + "%",
         virg(C[h]["planicie"]["media_ruas_pct"], 0) + "%", virg(C[h]["planicie"]["sorteios_iguais_ou_maiores_pct"], 0) + "%")
        for h in (1.0, 2.0, 3.0)])
texto("Parte da extensão das ruas dentro da mancha. Sorteios: quantas vezes "
      f"{len(alt_res['ruas'])} ruas\nsorteadas na planície (cota mediana abaixo de 20 m) igualam ou superam as citadas.", 299, 114, 109, 9, 6.6)
secao("COMO LER", 299, 127)
S = alt_res["sensibilidade"]
texto("Para cada célula de 5 m, a cota menos a cota do ponto do leito para onde aquele\nterreno escoa (método HAND). "
      f"Leito: o que drena pelo menos {virg(alt_res['limiar_km2'])} km².\n"
      f"A 2 m, a área seria de {virg(S['1.0']['2.0'], 2)} km² com 1,0 km² e de {virg(S['0.1']['2.0'], 2)} km² com 0,1 km².\n\n"
      "Não é simulação hidráulica: não entram chuva, vazão, tempo, galerias, bueiros,\nmaré nem o nível da lagoa.\n\n"
      "As fontes não dizem em que trecho de cada rua houve alagamento, e parte dos\nepisódios ocorreu durante obras de drenagem no bairro.", 299, 134, 109, 40, 7)
caixa(299, 180, 109, 14, "#fff3e6", "#b03a12", 0.3)
texto("A MANCHA NÃO ESTÁ VALIDADA.\nNão é mapa de inundação nem previsão.", 302, 182, 103, 11, 8.5, "#b03a12", True, vert=Qt.AlignVCenter)
caixa(299, 250, 109, 37, CLARO, TINTA, 0.25)
texto("CHUVA E ESCOAMENTO · BACIA DO RIO JOÃO MENDES", 303, 253, 103, 5, 8.2, neg=True)
texto("Prancha 05 (complementar) · A3 · Escala 1:25.000 · Janeiro/2027\nProjeção UTM, fuso 23S · Datum SIRGAS 2000 (EPSG:31983)\n"
      "Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia\nFeito no QGIS 3.44 e GRASS 8.5", 303, 260, 103, 16, 7)
texto("EXERCÍCIO ACADÊMICO. Sem ART/TRT.\nNão usar para projeto, obra ou alerta de inundação.", 303, 277, 103, 8, 6.6, "#b03a12", True)
P.layoutManager().addLayout(L)
prancha05 = L

# ============================================================ imagem de capa do modelo 3D (só o mapa)
L = QgsPrintLayout(P); L.initializeDefaults(); L.setName("Capa da página - altura acima do leito")
largura, altura = 200.0, 200.0 * (ext.height() + 300) / (ext.width() + 300)
L.pageCollection().page(0).setPageSize(QgsLayoutSize(largura, altura))
m = mapa_solto(0, 0, largura, altura)
r = QgsRectangle(ext); r.grow(150); m.setExtent(r)
P.layoutManager().addLayout(L)
capa = L

# ------------------------------------------------------------ salvar e exportar
canvas_ext = QgsRectangle(env[0] - 600, env[2] - 600, env[1] + 600, env[3] + 600)
vs = P.viewSettings(); vs.setDefaultViewExtent(QgsReferencedRectangle(canvas_ext, crs))
assert P.write(str(QG / "bacia_joao_mendes.qgz"))
for lay, nome in exportar:
    x = QgsLayoutExporter(lay)
    pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
    assert x.exportToPdf(str(EST / f"{nome}.pdf"), pdf) == QgsLayoutExporter.Success
    img = QgsLayoutExporter.ImageExportSettings(); img.dpi = 200
    tmp = REC / "trabalho" / f"{nome}.png"
    assert x.exportToImage(str(tmp), img) == QgsLayoutExporter.Success
    QImage(str(tmp)).scaledToWidth(2480, Qt.SmoothTransformation).save(str(EST / f"{nome}.jpg"), "JPG", 88)
    print("exportada", nome)
img = QgsLayoutExporter.ImageExportSettings(); img.dpi = 300
tmp = REC / "trabalho" / "mapa_pagina.png"
assert QgsLayoutExporter(mapa_pagina).exportToImage(str(tmp), img) == QgsLayoutExporter.Success
QImage(str(tmp)).save(str(EST / "AmandaRodrigues_JoaoMendes_Mapa_Ocorrencias.jpg"), "JPG", 90)
x = QgsLayoutExporter(prancha05)
pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = 300
assert x.exportToPdf(str(EST / "AmandaRodrigues_JoaoMendes_Prancha05_AlturaAcimaDoLeito.pdf"), pdf) == QgsLayoutExporter.Success
img = QgsLayoutExporter.ImageExportSettings(); img.dpi = 300
tmp = REC / "trabalho" / "capa_altura.png"
assert QgsLayoutExporter(capa).exportToImage(str(tmp), img) == QgsLayoutExporter.Success
QImage(str(tmp)).save(str(EST / "3d/capa.jpg"), "JPG", 86)
app.exitQgis()

# tira do .qgz o nome do usuário do computador e confere se sobrou caminho absoluto
qgz = QG / "bacia_joao_mendes.qgz"
with zipfile.ZipFile(qgz) as z:
    membros = {n: z.read(n) for n in z.namelist()}
for n in list(membros):
    if n.endswith(".qgs"):
        t = membros[n].decode("utf-8")
        t = re.sub(r'saveUser="[^"]*"', 'saveUser=""', t)
        t = re.sub(r'saveUserFull="[^"]*"', 'saveUserFull=""', t)
        # as listas de camadas travadas dos mapas guardam o caminho completo; as camadas são achadas pelo id
        for pref in (str(QG) + "\\", QG.as_posix() + "/"):
            t = t.replace(pref, "./")
        absolutos = sorted(set(re.findall(r'[A-Za-z]:[\\/]Users[^"<|]*', t)))
        assert not absolutos, absolutos[:5]
        assert "amand" + "\\" not in t and "Users/" not in t
        membros[n] = t.encode("utf-8")
with zipfile.ZipFile(qgz, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in membros.items():
        z.writestr(n, b)
print("qgz limpo; membros:", list(membros))

# ------------------------------------------------------------ pacote para levar a outra máquina
LEIAME = """Bacia do rio João Mendes (Niterói, RJ): chuva e escoamento
Elaboração: Amanda M. P. Rodrigues, estudante de Engenharia. Janeiro/2027.

Abrir: extraia a pasta inteira e abra bacia_joao_mendes.qgz no QGIS 3.44 ou mais novo.
Os caminhos são relativos. As cinco pranchas A3 e o mapa da página estão em Projeto > Layouts.
dados/    camadas do projeto, em SIRGAS 2000 / UTM 23S (EPSG:31983)
graficos/ gráficos em SVG usados nas pranchas

Fontes (consulta em 01/01/2027): MDT 2019 da Prefeitura de Niterói (zenodo.org/records/15608807, CC BY 4.0);
SIGeo Niterói (geo.niteroi.rj.gov.br, camadas 5, 25, 150 e 175); Embrapa Solos (geoinfo.dados.embrapa.br, CC BY-NC);
alagamento: PMSB de Niterói (2015); sensor de nível: Plano de Contingência da Defesa Civil 2025-2026; galeria: Galvão (2010), UFF;
ESA WorldCover 2021 v200 (CC BY 4.0);
MapBiomas Coleção 11, anos 1985 e 2024 (brasil.mapbiomas.org, CC BY 4.0); SGB/CPRM, IDF de Niterói (2013); limite municipal: IBGE;
mar e municípios vizinhos: Mapa 6 da Revisão do Plano Diretor (Prefeitura de Niterói, 2019).

Exercício acadêmico. Modelo não calibrado, sem ART/TRT. Não usar para projeto, obra ou alerta de inundação.

Prancha 05 e grupo 'Altura acima do leito (triagem)': método HAND, não validado. Ruas citadas como alagadas em
dados/ruas_citadas_alagamento.gpkg, com o endereço de cada notícia no atributo 'fontes'.
"""
pacote = EST / "AmandaRodrigues_BaciaJoaoMendes_ProjetoQGIS.zip"
with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(qgz, "bacia_joao_mendes.qgz")
    for pasta in (DADOS, GRAF):
        for f in sorted(pasta.iterdir()):
            if f.suffix.lower() in (".gpkg", ".tif", ".svg"):
                z.write(f, f"{pasta.name}/{f.name}")
    z.writestr("LEIA-ME.txt", LEIAME)
print("pacote", round(pacote.stat().st_size / 1e6, 1), "MB")
