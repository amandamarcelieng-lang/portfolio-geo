# Passo 2c: para cada mancha, quanto era vegetação nativa (MapBiomas 2019 e INEA) e se fica dentro de obra pública conhecida.
# Roda depois do 2b. Fontes:
#  - MapBiomas, cobertura 30 m, mapa de 2019 (série 1985–2025, Coleção 11; CC BY 4.0). Vem da pasta pública
#    "MapBiomas Downloads" (Brazil > coverage > coverage-30m). Na primeira vez, faça no Google Drive uma cópia de
#    coverage_coverage-30m_2019.tif com o nome temporario_mapbiomas_cobertura30m_2019.tif e passe como argumento a pasta
#    onde o Drive para computador a mostra. Depois do recorte, a cópia pode ir para a lixeira.
#  - INEA, uso e cobertura do solo 1:25.000 (base do CAR; o serviço não informa o ano das imagens).
#  - Contornos das obras do OpenStreetMap (© colaboradores, ODbL); a existência de cada obra vem de notícia (OBRAS).
#    A pista de atletismo da UFF não tem contorno no OpenStreetMap: PISTA foi traçado por mim sobre a imagem Esri
#    World Imagery (consulta em 01/01/2027).
import csv, json, os, sys, urllib.parse, urllib.request
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(REPO, "..", "dados-sensoriamento")
DADOS = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi", "qgis", "dados")
INEA = "https://geoportal.inea.rj.gov.br/server/rest/services/Hosted/GPL_USO_COB_SICAR_ERJ_25_gdb/FeatureServer/0"
NATIVAS = {"ANF": "Floresta", "NNF": "Natural não florestada", "RESTINGA": "Restinga", "MANGUE": "Mangue"}
# códigos da Coleção 11: formações florestais, restinga, mangue, campo alagado e outras formações naturais
NATIVAS_MB = [3, 4, 5, 6, 7, 11, 12, 49, 50, 77, 84]
URBANA_MB = 24
CAIXA = [689500, 7455000, 711500, 7472500]
PISTA = [(691600, 7466697), (691611, 7466709), (691638, 7466718), (691667, 7466718), (691688, 7466710), (691696, 7466720),
         (691707, 7466726), (691732, 7466726), (691732, 7466674), (691720, 7466672), (691720, 7466662), (691706, 7466662),
         (691706, 7466571), (691696, 7466553), (691680, 7466540), (691651, 7466533), (691624, 7466537), (691606, 7466553),
         (691593, 7466585), (691593, 7466680)]  # EPSG:31983
NOTICIA = "https://folhadoleste.com.br/"
OBRAS = {
    "pista": ("Pista de atletismo da UFF", [],
              "https://ion.niteroi.rj.gov.br/noticias/prefeito-vistoria-obras-do-centro-poliesportivo-da-concha-acustica/"),
    "parque": ("Parque Orla de Piratininga", ["relation/13298760", "way/1319729513", "way/1319735627", "way/1319729511"],
               NOTICIA + "axel-grael-entrega-parque-orla-piratininga-alfredo-sirkis-e-centro-ecocultural-sueli-pontes-a-populacao-de-niteroi/"),
    "concha": ("Parque Poliesportivo da Concha Acústica", ["way/126575305"], NOTICIA + "obras-parque-poliesportivo-concha-acustica-niteroi/"),
    "terminal": ("Terminal do Caramujo", ["way/1243339196"], NOTICIA + "obras-do-terminal-do-caramujo-tem-inicio/"),
}


def pedir(url, dados=None):
    req = urllib.request.Request(url, data=dados, headers={"User-Agent": "study-script"})
    return json.load(urllib.request.urlopen(req, timeout=200))


def guardado(nome, baixar):
    arq = os.path.join(CACHE, nome)
    if not os.path.exists(arq):
        json.dump(baixar(), open(arq, "w", encoding="utf-8"), ensure_ascii=False)
    return json.load(open(arq, encoding="utf-8"))


def baixar_inea():
    r = pedir(INEA + "/query?" + urllib.parse.urlencode(dict(
        where="1=1", outFields="sigla_clas", f="geojson", outSR=31983, inSR=31983, resultRecordCount=2000,
        geometry="689500,7455000,711500,7472500", geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects")))
    assert len(r["features"]) < 1000, "paginar a consulta do INEA"
    return r


def baixar_osm():
    ids = [i.split("/") for _, lista, _ in OBRAS.values() for i in lista]
    q = "[out:json][timeout:150];(" + "".join(f"{t}({n});" for t, n in ids) + ");out geom;"
    return pedir("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode())


wgs, utm = osr.SpatialReference(), osr.SpatialReference()
wgs.ImportFromEPSG(4326)
utm.ImportFromEPSG(31983)
for s in (wgs, utm):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
tr = osr.CoordinateTransformation(wgs, utm)


def poligono(elemento):
    partes = [elemento["geometry"]] if "geometry" in elemento else [
        m["geometry"] for m in elemento["members"] if m.get("geometry") and m.get("role") != "inner"]
    linhas = ogr.Geometry(ogr.wkbMultiLineString)
    for parte in partes:
        linha = ogr.Geometry(ogr.wkbLineString)
        for c in parte:
            linha.AddPoint_2D(c["lon"], c["lat"])
        linhas.AddGeometry(linha)
    p = ogr.BuildPolygonFromEdges(linhas, 0, 1, 1e-5)
    p.Transform(tr)
    return p.MakeValid()


uso = [(f["properties"]["sigla_clas"], ogr.CreateGeometryFromJson(json.dumps(f["geometry"])).MakeValid())
       for f in guardado("inea_uso25.geojson", baixar_inea)["features"]]
osm = {f"{e['type']}/{e['id']}": e for e in guardado("osm_obras.json", baixar_osm)["elements"]}
pegadas = {}
for chave, (nome, ids, _) in OBRAS.items():
    uniao = None
    if chave == "pista":
        anel = ogr.Geometry(ogr.wkbLinearRing)
        for x, y in PISTA + PISTA[:1]:
            anel.AddPoint_2D(x, y)
        uniao = ogr.Geometry(ogr.wkbPolygon)
        uniao.AddGeometry(anel)
    for i in ids:
        g = poligono(osm[i])
        uniao = g if uniao is None else uniao.Union(g)
    pegadas[chave] = uniao

MB = os.path.join(CACHE, "mapbiomas_cobertura30m_2019.tif")
if not os.path.exists(MB):
    gdal.Warp(MB, os.path.join(sys.argv[1], "temporario_mapbiomas_cobertura30m_2019.tif"), dstSRS="EPSG:31983",
              outputBounds=CAIXA, xRes=30, yRes=30, resampleAlg="near", targetAlignedPixels=True,
              creationOptions=["COMPRESS=DEFLATE"])
# reamostrado a 5 m (vizinho mais próximo) só para medir a fração de cada mancha, que é pequena perto do pixel de 30 m
fino = gdal.Warp("", MB, format="MEM", xRes=5, yRes=5, resampleAlg="near")
MAPA = fino.ReadAsArray()


def classes_2019(g):
    m = gdal.GetDriverByName("MEM").Create("", fino.RasterXSize, fino.RasterYSize, 1, gdal.GDT_Byte)
    m.SetGeoTransform(fino.GetGeoTransform())
    m.SetProjection(fino.GetProjection())
    v = ogr.GetDriverByName("Memory").CreateDataSource("v")
    lv = v.CreateLayer("l", utm)
    ft = ogr.Feature(lv.GetLayerDefn())
    ft.SetGeometry(g)
    lv.CreateFeature(ft)
    gdal.RasterizeLayer(m, [1], lv, burn_values=[1])
    return MAPA[m.ReadAsArray() == 1]


gpkg = ogr.Open(os.path.join(DADOS, "manchas.gpkg"), 1)
camada = gpkg.GetLayerByName("manchas")
saida = {}
ha = dict(total=0.0, urbana_2019=0.0, sem_dado_2019=0.0, nativa_2019=0.0, nativa_inea=0.0)
for f in camada:
    g = f.GetGeometryRef()
    area = g.GetArea()
    nativa = sum(u.Intersection(g).GetArea() for c, u in uso if c in NATIVAS and u.Intersects(g)) / area
    obra, dentro = "", 0.0
    for chave, p in pegadas.items():
        parte = p.Intersection(g).GetArea() / area if p.Intersects(g) else 0.0
        if parte > dentro:
            obra, dentro = OBRAS[chave][0], parte
    if dentro < 0.10:       # encostar na borda não conta
        obra, dentro = "", 0.0
    px = classes_2019(g)
    mb = float(np.isin(px, NATIVAS_MB).mean())
    saida[f["id"]] = (min(100, round(nativa * 100)), obra, round(dentro * 100), round(mb * 100))
    if f["grupo"] == 3:      # provável falso: fora dos totais
        continue
    for chave, fracao in (("total", 1), ("urbana_2019", float((px == URBANA_MB).mean())), ("sem_dado_2019", float((px == 0).mean())),
                          ("nativa_2019", mb), ("nativa_inea", min(1, nativa))):
        ha[chave] += fracao * area / 1e4

antigo = camada.GetLayerDefn().GetFieldIndex("vegetacao_nativa_pct")
if antigo >= 0:
    camada.DeleteField(antigo)
for nome, tipo in (("nativa_mapbiomas2019_pct", ogr.OFTInteger), ("nativa_inea_pct", ogr.OFTInteger), ("obra_publica", ogr.OFTString),
                   ("obra_publica_pct", ogr.OFTInteger)):
    if camada.GetLayerDefn().GetFieldIndex(nome) < 0:
        camada.CreateField(ogr.FieldDefn(nome, tipo))
camada.ResetReading()
for f in camada:
    f["nativa_inea_pct"], f["obra_publica"], f["obra_publica_pct"], f["nativa_mapbiomas2019_pct"] = saida[f["id"]]
    camada.SetFeature(f)
gpkg = None

arq = os.path.join(DADOS, "manchas.csv")
linhas = list(csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";"))
for r in linhas:
    r.pop("vegetacao_nativa_pct", None)
    r["nativa_mapbiomas2019_pct"], r["nativa_inea_pct"] = saida[int(r["id"])][3], saida[int(r["id"])][0]
    r["obra_publica"], r["obra_publica_pct"] = saida[int(r["id"])][1], saida[int(r["id"])][2]
with open(arq, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, list(linhas[0].keys()), delimiter=";")
    w.writeheader()
    w.writerows(linhas)

# camadas usadas no cruzamento, para o projeto QGIS
dest = os.path.join(DADOS, "contexto.gpkg")
if os.path.exists(dest):
    os.remove(dest)
ds = ogr.GetDriverByName("GPKG").CreateDataSource(dest)
for nome, campo, itens in (("vegetacao_nativa", "classe", [(NATIVAS[c], g) for c, g in uso if c in NATIVAS]),
                           ("obras_publicas", "obra", [(OBRAS[k][0], g) for k, g in pegadas.items()])):
    lc = ds.CreateLayer(nome, utm, ogr.wkbMultiPolygon)
    lc.CreateField(ogr.FieldDefn(campo, ogr.OFTString))
    for valor, g in itens:
        f = ogr.Feature(lc.GetLayerDefn())
        f[campo] = valor
        f.SetGeometry(ogr.ForceToMultiPolygon(g.Clone()))
        lc.CreateFeature(f)
# vegetação nativa de 2019 como polígonos, para o projeto QGIS
mascara = gdal.Open(MB)
bin_ = gdal.GetDriverByName("MEM").Create("", mascara.RasterXSize, mascara.RasterYSize, 1, gdal.GDT_Byte)
bin_.SetGeoTransform(mascara.GetGeoTransform())
bin_.SetProjection(mascara.GetProjection())
bin_.GetRasterBand(1).WriteArray(np.isin(mascara.ReadAsArray(), NATIVAS_MB).astype("uint8"))
lm = ds.CreateLayer("vegetacao_nativa_2019", utm, ogr.wkbPolygon)
lm.CreateField(ogr.FieldDefn("nativa", ogr.OFTInteger))
gdal.Polygonize(bin_.GetRasterBand(1), bin_.GetRasterBand(1), lm, 0)
ds = None

R = json.load(open(os.path.join(DADOS, "resumo.json"), encoding="utf-8"))
grupo = {int(r["id"]): int(r["grupo"]) for r in linhas}
validas = {i for i in saida if grupo[i] != 3}
mb_meia = {i for i in validas if saida[i][3] >= 50}
inea_meia = {i for i in validas if saida[i][0] >= 50}
ambos = sorted(mb_meia & inea_meia)
R["nativa"] = dict(mapbiomas_2019=len(mb_meia), inea=len(inea_meia), ambos=ambos, so_inea=sorted(inea_meia - mb_meia),
                   so_mapbiomas=sorted(mb_meia - inea_meia), ambos_grupo1=[i for i in ambos if grupo[i] == 1],
                   nenhum_dos_dois=sum(saida[i][0] == 0 and saida[i][3] == 0 for i in validas),
                   ha={k: round(v, 1) for k, v in ha.items()})
# total sem o grupo 3 medido nas geometrias (somar as áreas já arredondadas do CSV dava 0,1 ha a menos)
R["validas"]["ha"] = int(ha["total"] * 10 + 0.5 + 1e-6) / 10  # 28,95 arredonda para cima
R["obras"] = [dict(nome=nome, fonte=url, dentro=sorted(i for i, v in saida.items() if grupo[i] != 3 and v[1] == nome and v[2] >= 50),
                   em_parte=sorted(i for i, v in saida.items() if grupo[i] != 3 and v[1] == nome and v[2] < 50)) for nome, _, url in OBRAS.values()]
json.dump(R, open(os.path.join(DADOS, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(R["nativa"])
for o in R["obras"]:
    print(o["nome"], "dentro", o["dentro"], "em parte", o["em_parte"], [(i, saida[i][2]) for i in o["dentro"] + o["em_parte"]])
