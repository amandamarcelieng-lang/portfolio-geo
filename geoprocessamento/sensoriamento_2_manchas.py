# Passo 2: manchas de queda persistente de vegetação em Niterói. Roda com o Python do QGIS.
# Antes = mediana 2019-2021. Depois = mediana 2024-2026.
# Um pixel entra quando: antes >= 0,50 (tinha vegetação), depois - antes <= -0,20,
# e 2025 e 2026, separadamente, seguem pelo menos 0,15 abaixo do antes.
import csv, json, os, warnings, zipfile, tempfile
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
warnings.simplefilter("ignore", RuntimeWarning)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(REPO, "..", "dados-sensoriamento")
EST = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi")
DADOS = os.path.join(EST, "qgis", "dados")
os.makedirs(DADOS, exist_ok=True)
LOTE = os.path.join(REPO, "estudos", "restricoes-lote", "qgis", "dados")
MIN_PX = 25            # 0,25 ha
T_ANTES, T_QUEDA, T_ANO = 0.50, -0.20, -0.15
GT = [689500, 10, 0, 7472500, 0, -10]
sr = osr.SpatialReference()
sr.ImportFromEPSG(31983)
sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)


def gpkg_de(origem, camada_saida, destino, onde=None, reprojetar=True):
    gdal.VectorTranslate(destino, origem, format="GPKG", layerName=camada_saida, dstSRS="EPSG:31983",
                         reproject=reprojetar, where=onde, geometryType="PROMOTE_TO_MULTI")


# ---- camadas de referência: todas copiadas para dentro do projeto ----
emg = tempfile.mkdtemp()
zipfile.ZipFile(os.path.join(REPO, "estudos", "emergencia-niteroi",
                             "AmandaRodrigues_Emergencia_ProjetoQGIS.zip")).extract("emergencia_niteroi.gpkg", emg)
EMG = os.path.join(emg, "emergencia_niteroi.gpkg")
REF = os.path.join(DADOS, "referencia.gpkg")
if os.path.exists(REF):
    os.remove(REF)
src = gdal.OpenEx(EMG)
nomes = [src.GetLayer(i).GetName() for i in range(src.GetLayerCount())]
print("camadas na emergencia:", nomes)


def achar(*partes, fora=()):
    for n in nomes:
        low = n.lower()
        if all(p in low for p in partes) and not any(f in low for f in fora):
            return n
    raise KeyError(partes)


def copiar(ds_path, layer, nome):
    gdal.VectorTranslate(REF, ds_path, format="GPKG", accessMode="update" if os.path.exists(REF) else None,
                         layers=[layer] if layer else None, layerName=nome, dstSRS="EPSG:31983",
                         reproject=True, geometryType="PROMOTE_TO_MULTI")


copiar(EMG, achar("limite", fora=("vizinh",)), "limite")
copiar(EMG, achar("vizinhos", fora=("localiza",)), "vizinhos")
copiar(EMG, achar("lagoas"), "lagoas")
# bairros: setores do Censo 2022 dissolvidos pelo nome do bairro
setores = achar("setores")
gdal.VectorTranslate(REF, EMG, format="GPKG", accessMode="update", layerName="bairros",
                     SQLDialect="SQLITE", geometryType="MULTIPOLYGON",
                     SQLStatement=f'SELECT NM_BAIRRO AS bairro, ST_Union(geom) AS geom FROM "{setores}" GROUP BY NM_BAIRRO')
copiar(os.path.join(LOTE, "uc_integral.gpkg"), None, "uc_integral")
copiar(os.path.join(LOTE, "parnit.gpkg"), None, "parnit")
copiar(os.path.join(REPO, "geoprocessamento", "dados", "peset_inea.geojson"), None, "peset")
copiar(os.path.join(REPO, "geoprocessamento", "dados", "hidrografia_niteroi.gpkg"), "hidrografia", "cursos")


def mascara(camada):
    m = gdal.GetDriverByName("MEM").Create("", 2200, 1750, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT)
    m.SetProjection(sr.ExportToWkt())
    v = gdal.OpenEx(REF)
    gdal.Rasterize(m, v, layers=[camada], burnValues=[1])
    return m.ReadAsArray() == 1


def ler(nome):
    a = gdal.Open(os.path.join(CACHE, nome)).ReadAsArray().astype("float32")
    a[a == -9999] = np.nan
    return a


def salvar(nome, arr, tipo=gdal.GDT_Float32, nodata=-9999):
    ds = gdal.GetDriverByName("GTiff").Create(os.path.join(DADOS, nome), 2200, 1750, 1, tipo,
                                              ["COMPRESS=DEFLATE", "ZLEVEL=9", "TILED=YES"])
    ds.SetGeoTransform(GT)
    ds.SetProjection(sr.ExportToWkt())
    ds.GetRasterBand(1).SetNoDataValue(nodata)
    ds.GetRasterBand(1).WriteArray(np.where(np.isnan(arr), nodata, arr) if tipo == gdal.GDT_Float32 else arr)


limite = mascara("limite")
agua = mascara("lagoas")
wc = gdal.Open(os.path.join(CACHE, "worldcover_2021.tif")).ReadAsArray()
agua |= wc == 80
anos = {a: ler(f"ndvi_{a}.tif") for a in range(2019, 2027)}
antes = np.nanmedian(np.stack([anos[a] for a in (2019, 2020, 2021)]), axis=0)
depois = np.nanmedian(np.stack([anos[a] for a in (2024, 2025, 2026)]), axis=0)
dif = depois - antes
terra = limite & ~agua & np.isfinite(dif)
queda = terra & (antes >= T_ANTES) & (dif <= T_QUEDA) & (anos[2025] - antes <= T_ANO) & (anos[2026] - antes <= T_ANO)

# sensibilidade: quanto o resultado muda com outro limiar
sens = {}
for t in (-0.15, -0.20, -0.25):
    q = terra & (antes >= T_ANTES) & (dif <= t) & (anos[2025] - antes <= t + .05) & (anos[2026] - antes <= t + .05)
    sens[str(t)] = round(float(q.sum()) / 100, 2)

salvar("ndvi_antes_2019_2021.tif", np.where(limite, antes, np.nan))
salvar("ndvi_depois_2024_2026.tif", np.where(limite, depois, np.nan))
salvar("diferenca_ndvi.tif", np.where(terra, dif, np.nan))

# RGB antes e depois, mesmo realce nas duas datas
for ano in (2019, 2026):
    pilha = np.stack([ler(f"{b}_{ano}.tif") for b in ("red", "green", "blue")])
    byte = np.where(np.isfinite(pilha) & limite, np.clip((pilha / 0.20) ** (1 / 1.5) * 255, 1, 255), 0).astype("uint8")
    ds = gdal.GetDriverByName("GTiff").Create(os.path.join(DADOS, f"rgb_{ano}.tif"), 2200, 1750, 3, gdal.GDT_Byte,
                                              ["COMPRESS=DEFLATE", "ZLEVEL=9", "TILED=YES", "PHOTOMETRIC=RGB"])
    ds.SetGeoTransform(GT)
    ds.SetProjection(sr.ExportToWkt())
    for i in range(3):
        ds.GetRasterBand(i + 1).SetNoDataValue(0)
        ds.GetRasterBand(i + 1).WriteArray(byte[i])
    ds = None

# ---- manchas ----
mem = gdal.GetDriverByName("MEM").Create("", 2200, 1750, 1, gdal.GDT_Byte)
mem.SetGeoTransform(GT)
mem.SetProjection(sr.ExportToWkt())
mem.GetRasterBand(1).WriteArray(queda.astype("uint8"))
vm = ogr.GetDriverByName("Memory").CreateDataSource("p")
lp = vm.CreateLayer("p", sr, ogr.wkbPolygon)
lp.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
gdal.Polygonize(mem.GetRasterBand(1), mem.GetRasterBand(1), lp, 0, ["8CONNECTED=8"])
geoms = [f.GetGeometryRef().Clone() for f in lp if f.GetGeometryRef().GetArea() >= MIN_PX * 100]
geoms.sort(key=lambda g: -g.GetArea())


def feicoes(camada):
    v = gdal.OpenEx(REF)
    return [(f.items(), f.GetGeometryRef().Clone().MakeValid()) for f in v.GetLayerByName(camada)]


def uniao(*camadas):
    u = ogr.Geometry(ogr.wkbMultiPolygon)
    for c in camadas:
        for _, g in feicoes(c):
            u = u.Union(g)
    return u


bairros = feicoes("bairros")
uc = uniao("uc_integral", "parnit", "peset")
cursos = [g for _, g in feicoes("cursos")]
wgs = osr.SpatialReference()
wgs.ImportFromEPSG(4674)
wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
para_geo = osr.CoordinateTransformation(sr, wgs)

gpkg = os.path.join(DADOS, "manchas.gpkg")
if os.path.exists(gpkg):
    os.remove(gpkg)
out = ogr.GetDriverByName("GPKG").CreateDataSource(gpkg)
ly = out.CreateLayer("manchas", sr, ogr.wkbPolygon)
CAMPOS = [("id", ogr.OFTInteger), ("area_ha", ogr.OFTReal), ("bairro", ogr.OFTString), ("uc_integral_pct", ogr.OFTReal),
          ("dist_curso_m", ogr.OFTInteger), ("ndvi_antes", ogr.OFTReal), ("ndvi_depois", ogr.OFTReal), ("diferenca", ogr.OFTReal),
          ("ano_queda", ogr.OFTInteger), ("e_utm", ogr.OFTInteger), ("n_utm", ogr.OFTInteger),
          ("latitude", ogr.OFTReal), ("longitude", ogr.OFTReal)]
for n, t in CAMPOS:
    ly.CreateField(ogr.FieldDefn(n, t))
linhas = []
for i, g in enumerate(geoms, 1):
    tmp = ogr.GetDriverByName("Memory").CreateDataSource("m")
    tl = tmp.CreateLayer("m", sr, ogr.wkbPolygon)
    ft = ogr.Feature(tl.GetLayerDefn())
    ft.SetGeometry(g)
    tl.CreateFeature(ft)
    m = gdal.GetDriverByName("MEM").Create("", 2200, 1750, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT)
    m.SetProjection(sr.ExportToWkt())
    gdal.RasterizeLayer(m, [1], tl, burn_values=[1])
    k = (m.ReadAsArray() == 1) & queda
    a_med = float(np.median(antes[k]))
    ano_q = next((a for a in range(2020, 2027)
                  if all(np.nanmedian((anos[b] - antes)[k]) <= T_ANO for b in range(a, 2027))), 2026)
    ponto = g.PointOnSurface()
    bairro = max(bairros, key=lambda b: g.Intersection(b[1]).GetArea())[0]["bairro"]
    lon, lat, _ = para_geo.TransformPoint(ponto.GetX(), ponto.GetY())
    r = dict(id=i, area_ha=round(g.GetArea() / 1e4, 2), bairro=bairro,
             uc_integral_pct=round(100 * g.Intersection(uc).GetArea() / g.GetArea(), 0),
             dist_curso_m=round(min(g.Distance(c) for c in cursos)), ndvi_antes=round(a_med, 2), ndvi_depois=round(float(np.median(depois[k])), 2),
             diferenca=round(float(np.median(dif[k])), 2), ano_queda=ano_q,
             e_utm=round(ponto.GetX()), n_utm=round(ponto.GetY()), latitude=round(lat, 5), longitude=round(lon, 5))
    f = ogr.Feature(ly.GetLayerDefn())
    for n, _ in CAMPOS:
        f.SetField(n, r[n])
    f.SetGeometry(g)
    ly.CreateFeature(f)
    linhas.append(r)
out = None
with open(os.path.join(DADOS, "manchas.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, [n for n, _ in CAMPOS], delimiter=";")
    w.writeheader()
    # vírgula decimal, para o Excel em português ler como número
    w.writerows([{k: str(v).replace(".", ",") if isinstance(v, float) else v for k, v in r.items()} for r in linhas])

por_bairro = {}
for r in linhas:
    b = por_bairro.setdefault(r["bairro"], [0, 0.0])
    b[0] += 1
    b[1] += r["area_ha"]
cenas = {a: json.load(open(os.path.join(CACHE, f"cenas_{a}.json"), encoding="utf-8")) for a in range(2019, 2027)}
resumo = dict(
    limite_ha=round(float(limite.sum()) / 100, 2), terra_ha=round(float(terra.sum()) / 100, 2),
    sem_dado_ha=round(float((limite & ~agua & ~np.isfinite(dif)).sum()) / 100, 2),
    vegetada_antes_ha=round(float((terra & (antes >= T_ANTES)).sum()) / 100, 2),
    pixels_queda_ha=round(float(queda.sum()) / 100, 2),
    manchas=len(linhas), manchas_ha=round(sum(r["area_ha"] for r in linhas), 2),
    top10_ha=round(sum(r["area_ha"] for r in linhas[:10]), 2),
    manchas_em_uc=sum(r["uc_integral_pct"] > 50 for r in linhas),
    ha_em_uc=round(sum(r["area_ha"] for r in linhas if r["uc_integral_pct"] > 50), 2),
    manchas_ate_30m=sum(r["dist_curso_m"] <= 30 for r in linhas),
    sensibilidade_ha=sens,
    mediana_anual_ndvi_vegetada={a: round(float(np.nanmedian(anos[a][terra & (antes >= T_ANTES)])), 3) for a in anos},
    por_bairro=sorted(([b, n, round(h, 2)] for b, (n, h) in por_bairro.items()), key=lambda x: -x[2]),
    cenas=cenas)
json.dump(resumo, open(os.path.join(DADOS, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in resumo.items() if k != "cenas"}, ensure_ascii=False, indent=1))
for r in linhas[:10]:
    print(r)
