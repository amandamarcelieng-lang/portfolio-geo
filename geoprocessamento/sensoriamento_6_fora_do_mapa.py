# Passo 6: o que o método deixou passar. O "antes" (mediana 2019-2021) já inclui anos em que alguns terrenos
# estavam sem vegetação. Aqui a detecção é refeita com o antes só de 2019 e de 2019-2020; o que aparece fora
# das manchas originais é conferido em alta resolução (leitura_fora_do_mapa.csv, leitura feita uma vez).
# Rodar com o Python do QGIS.
import csv, json, os, re, sqlite3, warnings, zipfile
import numpy as np
from osgeo import gdal, ogr, osr
from qgis.core import (Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem, QgsFillSymbol,
                       QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutItemScaleBar, QgsLayoutPoint,
                       QgsLayoutSize, QgsMarkerSymbol, QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsRectangle,
                       QgsRendererCategory, QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtGui import QColor, QFont, QImage

gdal.UseExceptions()
warnings.simplefilter("ignore", RuntimeWarning)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(REPO, "..", "dados-sensoriamento")
EST = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi")
DADOS = os.path.join(EST, "qgis", "dados")
DIR = os.path.join(EST, "fora_do_mapa")
WEB = os.path.join(DIR, "web")
os.makedirs(WEB, exist_ok=True)
GPKG = os.path.join(DIR, "fora_do_mapa.gpkg")
QGZ = os.path.join(DIR, "fora_do_mapa.qgz")
CSV = os.path.join(DIR, "fora_do_mapa.csv")
LEITURA = os.path.join(DIR, "leitura_fora_do_mapa.csv")
ZIP = os.path.join(DIR, "AmandaRodrigues_SR_ForaDoMapa.zip")
GT = [689500, 10, 0, 7472500, 0, -10]
ANOS = range(2019, 2027)
# terreno de Camboinhas que mostrou o problema, traçado à mão sobre a foto de 2019 (EPSG:31983)
EXEMPLO = [(699535.5, 7459484.25), (699555, 7459485.75), (699560, 7459481.75), (699575, 7459468.25), (699591.75, 7459470),
           (699595, 7459470), (699616.75, 7459468.25), (699622.5, 7459469.25), (699648.25, 7459456.75), (699649.25, 7459443.25),
           (699636.75, 7459440), (699629, 7459440), (699618.25, 7459449.25), (699612.5, 7459440), (699603.25, 7459436.75),
           (699596.75, 7459423.25), (699590, 7459420), (699575, 7459425.75), (699531.75, 7459441.75), (699520, 7459446.75),
           (699523.25, 7459457.5), (699531.75, 7459478.25)]


def ler(p):
    a = gdal.Open(p).ReadAsArray().astype("float32")
    a[a == -9999] = np.nan
    return a


anos = {a: ler(os.path.join(CACHE, f"ndvi_{a}.tif")) for a in ANOS}
terra = np.isfinite(ler(os.path.join(DADOS, "diferenca_ndvi.tif")))


def grade():
    m = gdal.GetDriverByName("MEM").Create("", 2200, 1750, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT)
    return m


def detectar(base=(2019, 2020, 2021), min_px=25):
    """mesma regra do passo 2, mudando só os anos do antes"""
    antes = np.nanmedian(np.stack([anos[a] for a in base]), axis=0)
    dif = np.nanmedian(np.stack([anos[a] for a in (2024, 2025, 2026)]), axis=0) - antes
    q = terra & (antes >= 0.50) & (dif <= -0.20) & (anos[2025] - antes <= -0.15) & (anos[2026] - antes <= -0.15)
    m = grade()
    m.GetRasterBand(1).WriteArray(q.astype("uint8"))
    vm = ogr.GetDriverByName("Memory").CreateDataSource("p")
    lp = vm.CreateLayer("p", None, ogr.wkbPolygon)
    lp.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
    gdal.Polygonize(m.GetRasterBand(1), m.GetRasterBand(1), lp, 0, ["8CONNECTED=8"])
    return [f.GetGeometryRef().Clone() for f in lp if f.GetGeometryRef().GetArea() >= min_px * 100]


def mascara(g):
    ds = ogr.GetDriverByName("Memory").CreateDataSource("m")
    camada = ds.CreateLayer("m", None, ogr.wkbPolygon)
    f = ogr.Feature(camada.GetLayerDefn())
    f.SetGeometry(g)
    camada.CreateFeature(f)
    m = grade()
    gdal.RasterizeLayer(m, [1], camada, burn_values=[1])
    return (m.ReadAsArray() == 1) & terra


def toca(g, h):
    return g.Intersects(h) and g.Intersection(h).GetArea() > 0


def poligono(pontos):
    anel = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in pontos + pontos[:1]:
        anel.AddPoint_2D(x, y)
    p = ogr.Geometry(ogr.wkbPolygon)
    p.AddGeometry(anel)
    return p


dm = ogr.Open(os.path.join(DADOS, "manchas.gpkg"))
pub = [(int(f["id"]), int(f["grupo"]), f.GetGeometryRef().Clone()) for f in dm.GetLayer(0)]
assert len(detectar()) == len(pub), "o método não reproduz as manchas publicadas"
obras = [(i, g) for i, grupo, g in pub if grupo in (1, 2)]
A19, A1920 = detectar((2019,)), detectar((2019, 2020))
novos = []
for lista in (A19, A1920):
    for g in lista:
        if any(toca(g, p) for _, _, p in pub) or any(toca(g, n) for n in novos):
            continue
        novos.append(g)
novos.sort(key=lambda g: -g.GetArea())

ref = ogr.Open(os.path.join(DADOS, "referencia.gpkg"))
bairros = [(f["bairro"], f.GetGeometryRef().Clone()) for f in ref.GetLayerByName("bairros")]
leitura = list(csv.DictReader(open(LEITURA, encoding="utf-8-sig"), delimiter=";"))
utm = osr.SpatialReference(); utm.ImportFromEPSG(31983)
geo = osr.SpatialReference(); geo.ImportFromEPSG(4674)
for s in (utm, geo):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
para_geo = osr.CoordinateTransformation(utm, geo)

itens, num = [], 0
for g in novos:
    x0, x1, y0, y1 = g.GetEnvelope()
    r = next(r for r in leitura if abs(int(r["e_utm"]) - (x0 + x1) / 2) <= 1 and abs(int(r["n_utm"]) - (y0 + y1) / 2) <= 1)
    c = g.Centroid()
    lon, lat, _ = para_geo.TransformPoint(c.GetX(), c.GetY())
    m = mascara(g)
    ndvi = {a: round(float(np.nanmedian(anos[a][m])), 2) for a in ANOS}
    vista = r["leitura"] == "construção"
    revisto = r["revisto"] == "sim"
    num += vista  # o número não muda quando a conferência tira um terreno
    itens.append(dict(num=f"F{num}" if vista else "", leitura=r["leitura"], conferencia=r["conferencia"], revisto=revisto, area_ha=round(g.GetArea() / 1e4, 2),
                      bairro=next((n for n, b in bairros if b.Contains(c)), next((n for n, b in bairros if b.Intersects(g)), "")),
                      o_que_se_ve=r["o_que_se_ve"], what_is_visible=r["what_is_visible"], ndvi=ndvi,
                      latitude=f"{lat:.6f}", longitude=f"{lon:.6f}", geom=g))
assert len(itens) == len(leitura)

lote = poligono(EXEMPLO)
pedacos = sorted((g.GetArea() / 1e4 for g in detectar(min_px=1) if toca(g, lote)), reverse=True)
con = [i for i in itens if i["conferencia"] in ("sim", "em parte")]
resumo = dict(
    novas=len(itens), vistas_ia=sum(i["leitura"] == "construção" for i in itens), ja_existia=sum(i["conferencia"] == "já existia em 2019" for i in itens),
    em_parte=sum(i["conferencia"] == "em parte" for i in itens), revistos=sum(i["revisto"] for i in itens), construcao=len(con), construcao_ha=round(sum(i["area_ha"] for i in con), 2),
    duvida=sum(i["leitura"] == "dúvida" for i in itens), sem_construcao=sum(i["leitura"] == "sem construção" for i in itens),
    queda_cedo=sum(min(i["ndvi"][2020], i["ndvi"][2021]) < 0.50 for i in con),
    publicadas_que_somem_com_2019=sum(not any(toca(g, p) for g in A19) for _, p in obras),
    publicadas_maiores=sum(sum(g.GetArea() for g in A19 if toca(g, p)) >= 1.5 * p.GetArea() for _, p in obras),
    exemplo_ha=round(lote.GetArea() / 1e4, 2), exemplo_pedacos_ha=[round(a, 2) for a in pedacos[:2]])
json.dump(resumo, open(os.path.join(DIR, "resumo_fora_do_mapa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

CAMPOS = ["num", "leitura", "conferencia", "bairro", "area_ha", "o_que_se_ve"]
with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(CAMPOS + [f"ndvi_{a}" for a in ANOS] + ["latitude", "longitude"])
    for i in itens:
        w.writerow([str(i[k]).replace(".", ",") if k == "area_ha" else i[k] for k in CAMPOS]
                   + [str(i["ndvi"][a]).replace(".", ",") for a in ANOS] + [i["latitude"], i["longitude"]])

# ---- geopackage: tudo o que o projeto usa ----
for sobra in (GPKG, GPKG + "-wal", GPKG + "-shm"):
    if os.path.exists(sobra):
        os.remove(sobra)
for n, camada in enumerate(("limite", "vizinhos", "lagoas", "bairros")):
    gdal.VectorTranslate(GPKG, os.path.join(DADOS, "referencia.gpkg"), format="GPKG", layers=[camada],
                         accessMode="update" if n else None)
out = ogr.Open(GPKG, 1)
sr = osr.SpatialReference(); sr.ImportFromEPSG(31983)


def camada_de(nome, campos, linhas):
    ly = out.CreateLayer(nome, sr, ogr.wkbUnknown)
    for c, t in campos:
        ly.CreateField(ogr.FieldDefn(c, t))
    for geom, valores in linhas:
        f = ogr.Feature(ly.GetLayerDefn())
        f.SetGeometry(geom)
        for (c, _), v in zip(campos, valores):
            f[c] = v
        ly.CreateFeature(f)


S, I, D = ogr.OFTString, ogr.OFTInteger, ogr.OFTReal
camada_de("construcoes_do_estudo", [("id", I)], [(g.Centroid(), [i]) for i, g in obras])
camada_de("terrenos_fora", [("num", S), ("leitura", S), ("conferencia", S), ("bairro", S), ("area_ha", D), ("o_que_se_ve", S)],
          [(i["geom"].Centroid(), [i[k] for k in CAMPOS]) for i in con])
camada_de("terrenos_fora_contorno", [("num", S), ("leitura", S)], [(i["geom"], [i["num"], i["leitura"]]) for i in con])
camada_de("exemplo_camboinhas", [("area_ha", D)], [(lote, [resumo["exemplo_ha"]])])
del out

# ---- projeto QGIS e mapa ----
app = QgsApplication([], False)
app.initQgis()
p = QgsProject.instance()
p.setCrs(QgsCoordinateReferenceSystem("EPSG:31983"))
p.setFilePathStorage(Qgis.FilePathType.Relative)
p.setFileName(QGZ)


def vetor(camada, nome):
    v = QgsVectorLayer(f"{GPKG}|layername={camada}", nome, "ogr")
    assert v.isValid(), camada
    p.addMapLayer(v)
    return v


def area(camada, nome, cor, borda, larg="0.2"):
    v = vetor(camada, nome)
    v.renderer().setSymbol(QgsFillSymbol.createSimple({"color": cor, "outline_color": borda, "outline_width": larg}))
    return v


vizinhos = area("vizinhos", "Municípios vizinhos", "222,226,232", "190,196,204")
limite = area("limite", "Niterói", "252,251,247", "90,100,110", "0.4")
bairros_l = area("bairros", "Bairros (IBGE 2022)", "0,0,0,0", "200,203,208", "0.15")
lagoas = area("lagoas", "Lagoas", "176,208,235", "130,170,205")
contorno = area("terrenos_fora_contorno", "Contorno dos terrenos fora do mapa", "0,0,0,0", "190,0,140", "0.25")
exemplo = area("exemplo_camboinhas", "Exemplo de Camboinhas", "0,0,0,0", "220,40,40", "0.25")
feitas = vetor("construcoes_do_estudo", "Construções do estudo")
feitas.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "242,163,60", "outline_color": "120,70,10", "size": "2.6"}))
pontos = vetor("terrenos_fora", "Terrenos fora do mapa")
pontos.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "214,0,158", "outline_color": "255,255,255", "size": "3.4"}))
txt = QgsTextFormat()
txt.setFont(QFont("Arial", 9, QFont.Bold)); txt.setSize(9); txt.setColor(QColor(120, 0, 88))
halo = QgsTextBufferSettings(); halo.setEnabled(True); halo.setSize(0.9); halo.setColor(QColor("white"))
txt.setBuffer(halo)
pal = QgsPalLayerSettings(); pal.fieldName = "num"; pal.setFormat(txt)
pal.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; pal.dist = 1.0
pontos.setLabeling(QgsVectorLayerSimpleLabeling(pal)); pontos.setLabelsEnabled(True)

MM = QgsUnitTypes.LayoutMillimeters
e = limite.extent()
e.grow(400)
LARG = 297.0
ALT_MAPA = LARG * e.height() / e.width()


def rotulo(lay, texto, x, y, w, h, tam, negrito=False, cor="#15202b"):
    r = QgsLayoutItemLabel(lay)
    f = QgsTextFormat(); f.setFont(QFont("Arial", 9, QFont.Bold if negrito else QFont.Normal)); f.setSize(tam); f.setColor(QColor(cor))
    r.setTextFormat(f); r.setText(texto)
    lay.addLayoutItem(r)
    r.attemptMove(QgsLayoutPoint(x, y, MM)); r.attemptResize(QgsLayoutSize(w, h, MM))


lay = QgsPrintLayout(p); lay.initializeDefaults(); lay.setName("fora_do_mapa")
lay.pageCollection().page(0).setPageSize(QgsLayoutSize(LARG, ALT_MAPA + 36, MM))
rotulo(lay, "Niterói: construções do estudo e terrenos que o método deixou passar", 6, 3, 285, 9, 14, True)
m = QgsLayoutItemMap(lay)
lay.addLayoutItem(m)
m.attemptMove(QgsLayoutPoint(0, 13, MM)); m.attemptResize(QgsLayoutSize(LARG, ALT_MAPA, MM))
m.setCrs(p.crs()); m.setLayers([pontos, feitas, contorno, bairros_l, lagoas, limite, vizinhos]); m.setKeepLayerSet(True)
m.setExtent(QgsRectangle(e))
y = ALT_MAPA + 15
rotulo(lay, "●", 6, y - 1, 6, 7, 15, cor="#f2a33c")
rotulo(lay, f"{len(obras)} construções do estudo", 13, y, 80, 6, 10, True)
rotulo(lay, "●", 100, y - 1, 6, 7, 15, cor="#d6009e")
rotulo(lay, f"{len(con)} terrenos fora do mapa, conferidos", 107, y, 100, 6, 10, True)
barra = QgsLayoutItemScaleBar(lay)
barra.setStyle("Single Box"); barra.setLinkedMap(m); barra.setUnits(QgsUnitTypes.DistanceKilometers)
barra.setNumberOfSegments(2); barra.setNumberOfSegmentsLeft(0); barra.setUnitsPerSegment(1); barra.setUnitLabel("km")
barra.setHeight(2)
lay.addLayoutItem(barra); barra.attemptMove(QgsLayoutPoint(245, y - 1, MM))
rotulo(lay, "Limite e bairros: IBGE, Censo 2022. Lagoas: Overture Maps, © OpenStreetMap contributors. Detecção: Copernicus Sentinel, dados modificados. "
       "Leitura por IA, conferida pela autora. Amanda M. P. Rodrigues, estudante de Engenharia. Exercício acadêmico.", 6, y + 12, 285, 8, 7.5)
p.layoutManager().addLayout(lay)
cfg = QgsLayoutExporter.ImageExportSettings(); cfg.dpi = 300
png = os.path.join(WEB, "mapa.png")
assert QgsLayoutExporter(lay).exportToImage(png, cfg) == QgsLayoutExporter.Success
QImage(png).scaledToWidth(1800, 1).save(os.path.join(WEB, "mapa.jpg"), "JPG", 90)
os.remove(png)
p.viewSettings().setDefaultViewExtent(__import__("qgis.core", fromlist=["QgsReferencedRectangle"]).QgsReferencedRectangle(e, p.crs()))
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
LEIA = ("Terrenos que o método do estudo de sensoriamento remoto em Niterói deixou passar. Projeto QGIS 3.44.\n"
        "Abra fora_do_mapa.qgz com todos os arquivos na mesma pasta. As tabelas usam ponto e vírgula e vírgula decimal.\n"
        "leitura_fora_do_mapa.csv: leitura de cada mancha feita com IA, comparando o Mosaico 2019 do SIGeo Niterói com a Esri World Imagery (não incluída), e conferida por mim em 02/01/2027, depois da leitura da IA.\n"
        "Limite e bairros: IBGE, Censo 2022. Lagoas: Overture Maps, © OpenStreetMap contributors. Detecção: Copernicus Sentinel, dados modificados.\n"
        "Amanda M. P. Rodrigues, estudante de Engenharia. Exercício acadêmico.\n")
# fecha o QGIS e devolve o GeoPackage a um arquivo só (sem -wal e -shm) antes de compactar
p.clear()
app.exitQgis()
banco = sqlite3.connect(GPKG)
assert banco.execute("pragma journal_mode=delete").fetchone()[0] == "delete", "GeoPackage ainda aberto"
banco.close()
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for f in (QGZ, GPKG, CSV, LEITURA):
        z.write(f, os.path.basename(f))
    z.writestr("LEIA-ME.txt", LEIA)
print(json.dumps(resumo, ensure_ascii=False))
