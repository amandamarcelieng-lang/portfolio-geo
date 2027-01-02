# Passo 5: piloto de inventário de construções em São Domingos.
# A classificação dos itens (piloto_sao_domingos.gpkg, camada "itens") é leitura visual, feita uma vez.
# Este script baixa a foto aérea de 2019, recorta o Sentinel-2, monta o projeto QGIS, exporta os mapas e o ZIP.
# Rodar com o Python do QGIS.
import csv, json, os, re, urllib.request, zipfile
from osgeo import gdal, ogr, osr
from qgis.core import (Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem, QgsFillSymbol,
                       QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutItemScaleBar, QgsLayoutPoint,
                       QgsLayoutSize, QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsRasterLayer, QgsRectangle,
                       QgsRendererCategory, QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor, QFont, QImage

gdal.UseExceptions()
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EST = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi")
DIR = os.path.join(EST, "piloto")
WEB = os.path.join(DIR, "web")
os.makedirs(WEB, exist_ok=True)
GPKG = os.path.join(DIR, "piloto_sao_domingos.gpkg")
ORTO = os.path.join(DIR, "ortofoto_2019_sigeo.tif")
S2 = os.path.join(DIR, "sentinel2_2026.tif")
QGZ = os.path.join(DIR, "piloto_sao_domingos.qgz")
CSV = os.path.join(DIR, "piloto_sao_domingos.csv")
ZIP = os.path.join(DIR, "AmandaRodrigues_SR_Piloto_SaoDomingos.zip")
MOSAICO = "https://geo.niteroi.rj.gov.br/arcgis/rest/services/Imagens/Mosaico_2019_mapservice/MapServer"

app = QgsApplication([], False)
app.initQgis()

# ---- recorte: limite do bairro com 40 m de folga, em pixels de 0,4 m ----
ds = ogr.Open(GPKG)
x0, x1, y0, y1 = ds.GetLayerByName("bairro").GetExtent()
x0, y0, PX = round(x0 - 40), round(y0 - 40), 0.4
W, H = int((x1 + 40 - x0) / PX) + 1, int((y1 + 40 - y0) / PX) + 1
x1, y1 = x0 + W * PX, y0 + H * PX

if not os.path.exists(ORTO):
    tmp = ORTO + ".jpg"
    url = f"{MOSAICO}/export?bbox={x0},{y0},{x1},{y1}&bboxSR=31983&imageSR=31983&size={W},{H}&format=jpg&f=image"
    open(tmp, "wb").write(urllib.request.urlopen(url, timeout=180).read())
    gdal.Translate(ORTO, tmp, outputBounds=[x0, y1, x1, y0], outputSRS="EPSG:31983",
                   creationOptions=["COMPRESS=JPEG", "PHOTOMETRIC=YCBCR", "JPEG_QUALITY=85", "TILED=YES"])
    for f in (tmp, tmp + ".aux.xml"):
        if os.path.exists(f):
            os.remove(f)
gdal.Warp(S2, os.path.join(EST, "qgis", "dados", "rgb_2026.tif"), outputBounds=[x0, y0, x1, y1], dstSRS="EPSG:31983",
          creationOptions=["COMPRESS=DEFLATE"])

# ---- tabela, com latitude e longitude do centro de cada item ----
utm = osr.SpatialReference(); utm.ImportFromEPSG(31983)
geo = osr.SpatialReference(); geo.ImportFromEPSG(4674)
for s in (utm, geo):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
para_geo = osr.CoordinateTransformation(utm, geo)
campos = ["item", "situacao", "descricao", "area_m2", "contorno", "como_apareceu", "mancha_do_estudo"]
with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(campos + ["latitude", "longitude"])
    for it in ds.GetLayerByName("itens"):
        c = it.GetGeometryRef().Centroid()
        lon, lat, _ = para_geo.TransformPoint(c.GetX(), c.GetY())
        w.writerow([it[k] for k in campos] + [f"{lat:.6f}", f"{lon:.6f}"])
ds = None

# ---- projeto QGIS ----
p = QgsProject.instance()
p.setCrs(QgsCoordinateReferenceSystem("EPSG:31983"))
p.setFilePathStorage(Qgis.FilePathType.Relative)
p.setFileName(QGZ)
orto = QgsRasterLayer(ORTO, "Foto aérea 2019 (SIGeo Niterói)")
s2 = QgsRasterLayer(S2, "Sentinel-2, inverno de 2026")
bairro = QgsVectorLayer(GPKG + "|layername=bairro", "Bairro São Domingos (IBGE)", "ogr")
itens = QgsVectorLayer(GPKG + "|layername=itens", "O que mudou desde 2019", "ogr")
assert all(c.isValid() for c in (orto, s2, bairro, itens))

bairro.renderer().setSymbol(QgsFillSymbol.createSimple({"style": "no", "outline_color": "255,255,255", "outline_width": "0.5"}))
CORES = [("nova", "255,0,200", "Construção nova"), ("estrutura leve", "255,150,0", "Estrutura leve"),
         ("obra sem telhado", "0,230,255", "Obra sem telhado"), ("dúvida", "255,230,0", "Dúvida")]
itens.setRenderer(QgsCategorizedSymbolRenderer("situacao", [
    QgsRendererCategory(v, QgsFillSymbol.createSimple({"style": "no", "outline_color": cor, "outline_width": "0.7"}), nome)
    for v, cor, nome in CORES]))
txt = QgsTextFormat()
txt.setFont(QFont("Arial", 9, QFont.Bold)); txt.setSize(9); txt.setColor(QColor("white"))
halo = QgsTextBufferSettings(); halo.setEnabled(True); halo.setSize(0.8); halo.setColor(QColor("black"))
txt.setBuffer(halo)
pal = QgsPalLayerSettings(); pal.fieldName = "item"; pal.setFormat(txt)
itens.setLabeling(QgsVectorLayerSimpleLabeling(pal)); itens.setLabelsEnabled(True)
for c in (orto, s2, bairro, itens):
    p.addMapLayer(c)

LARG = 297.0
ALT_MAPA = LARG * H / W
MM = QgsUnitTypes.LayoutMillimeters


def rotulo(lay, texto, x, y, w, h, tam, negrito=False, cor="#15202b"):
    r = QgsLayoutItemLabel(lay)
    f = QgsTextFormat(); f.setFont(QFont("Arial", 9, QFont.Bold if negrito else QFont.Normal)); f.setSize(tam); f.setColor(QColor(cor))
    r.setTextFormat(f); r.setText(texto)
    lay.addLayoutItem(r)
    r.attemptMove(QgsLayoutPoint(x, y, MM)); r.attemptResize(QgsLayoutSize(w, h, MM))


def prancha(nome, titulo, fundo, credito, saida):
    lay = QgsPrintLayout(p); lay.initializeDefaults(); lay.setName(nome)
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(LARG, ALT_MAPA + 34, MM))
    rotulo(lay, titulo, 6, 3, 285, 8, 14, True)
    m = QgsLayoutItemMap(lay)
    lay.addLayoutItem(m)
    m.attemptMove(QgsLayoutPoint(0, 12, MM)); m.attemptResize(QgsLayoutSize(LARG, ALT_MAPA, MM))
    m.setCrs(p.crs()); m.setLayers([itens, bairro, fundo]); m.setKeepLayerSet(True)
    m.setExtent(QgsRectangle(x0, y0, x1, y1))
    y = ALT_MAPA + 13
    x = 6
    for _, cor, txt_ in CORES:
        rotulo(lay, "■", x, y, 5, 6, 13, cor="#" + "".join(f"{int(v):02x}" for v in cor.split(",")))
        rotulo(lay, txt_, x + 6, y + .6, 42, 6, 9, True)
        x += 48
    barra = QgsLayoutItemScaleBar(lay)
    barra.setStyle("Single Box"); barra.setLinkedMap(m); barra.setUnits(QgsUnitTypes.DistanceMeters)
    barra.setNumberOfSegments(2); barra.setNumberOfSegmentsLeft(0); barra.setUnitsPerSegment(100); barra.setUnitLabel("m")
    barra.setHeight(2)
    lay.addLayoutItem(barra); barra.attemptMove(QgsLayoutPoint(230, y - 1, MM))
    rotulo(lay, credito, 6, y + 12, 285, 8, 7.5)
    p.layoutManager().addLayout(lay)
    e = QgsLayoutExporter.ImageExportSettings(); e.dpi = 300
    png = saida + ".png"
    assert QgsLayoutExporter(lay).exportToImage(png, e) == QgsLayoutExporter.Success
    img = QImage(png)
    img.scaledToWidth(1600, 1).save(saida + ".jpg", "JPG", 88)
    os.remove(png)


BASE = "Contornos: © OpenStreetMap contributors, Overture Maps Foundation (ODbL). Limite: IBGE 2022. Amanda M. P. Rodrigues, estudante de Engenharia. Exercício acadêmico. "
prancha("2019", "São Domingos: o que mudou desde a foto aérea de 2019", orto,
        BASE + "Foto: Mosaico 2019, SIGeo Niterói.", os.path.join(WEB, "piloto_2019"))
prancha("2026", "Os mesmos contornos sobre o Sentinel-2 de 2026 (10 m)", s2,
        BASE + "Imagem: Copernicus Sentinel, dados modificados.", os.path.join(WEB, "piloto_2026"))
assert p.write()


def limpa_qgz(caminho):
    """tira do projeto o usuário do Windows e os caminhos deste computador"""
    with zipfile.ZipFile(caminho) as z:
        partes = {n: z.read(n) for n in z.namelist()}
    for n in [n for n in partes if n.endswith(".qgs")]:
        x = partes[n].decode("utf-8")
        x = re.sub(r' saveUser(Full)?="[^"]*"', "", x)
        x = re.sub(r"<author>[^<]*</author>", "<author>Amanda M. P. Rodrigues, estudante de Engenharia</author>", x)
        for pasta in (DIR, DIR.replace("\\", "/")):
            x = x.replace(pasta + os.sep, "./").replace(pasta + "/", "./")
        assert "Users" not in x, "sobrou caminho local no projeto"
        partes[n] = x.encode("utf-8")
    with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
        for n, dados in partes.items():
            z.writestr(n, dados)


limpa_qgz(QGZ)

LEIA = ("Piloto de inventário de construções em São Domingos, Niterói. Projeto QGIS 3.44.\n"
        "Abra piloto_sao_domingos.qgz com todos os arquivos na mesma pasta. A tabela usa ponto e vírgula.\n"
        "Leitura visual feita com IA, comparando o Mosaico 2019 do SIGeo Niterói com a Esri World Imagery (não incluída), e conferida por mim.\n"
        "Fontes, consultadas em 02/01/2027:\n"
        f"Foto aérea 2019, Prefeitura de Niterói: {MOSAICO}\n"
        "Regras de uso dos dados abertos do SIGeo: https://www.sigeo.niteroi.rj.gov.br/pages/dados-abertos\n"
        "Contornos: © OpenStreetMap contributors, Overture Maps Foundation (ODbL), com Google Open Buildings (CC BY 4.0) e Microsoft. "
        "https://docs.overturemaps.org/attribution/\n"
        "Limite do bairro: IBGE, Censo 2022. Sentinel-2: Copernicus Sentinel, dados modificados.\n"
        "Amanda M. P. Rodrigues, estudante de Engenharia. Exercício acadêmico.\n")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for f in (QGZ, GPKG, ORTO, S2, CSV):
        z.write(f, os.path.basename(f))
    z.writestr("LEIA-ME.txt", LEIA)
print("ok", W, H, os.path.getsize(ZIP) // 1e6, "MB")
app.exitQgis()
