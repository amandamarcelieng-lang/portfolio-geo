# Passo 2b: separa as manchas em três grupos, conforme a evidência da mudança. Roda depois do passo 2.
# Entra a leitura visual (leitura_visual.csv, editável) e dois testes sobre os dados:
#   o índice não voltou a subir; continua aparecendo com cortes mais exigentes.
import csv, json, os, warnings
import numpy as np
from osgeo import gdal, ogr

gdal.UseExceptions()
warnings.simplefilter("ignore", RuntimeWarning)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(REPO, "..", "dados-sensoriamento")
DADOS = os.path.join(REPO, "estudos", "sensoriamento-remoto-niteroi", "qgis", "dados")
GT = [689500, 10, 0, 7472500, 0, -10]
ANOS = range(2019, 2027)
VOLTA = 0.10


def ler(p):
    a = gdal.Open(p).ReadAsArray().astype("float32")
    a[a == -9999] = np.nan
    return a


def grade():
    m = gdal.GetDriverByName("MEM").Create("", 2200, 1750, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT)
    return m


anos = {a: ler(os.path.join(CACHE, f"ndvi_{a}.tif")) for a in ANOS}
terra = np.isfinite(ler(os.path.join(DADOS, "diferenca_ndvi.tif")))


def detectar(base=(2019, 2020, 2021), depois=(2024, 2025, 2026), corte=-0.20, no_ano=-0.15,
             persistir=(2025, 2026), antes_min=0.50, min_px=25):
    antes = np.nanmedian(np.stack([anos[a] for a in base]), axis=0)
    dif = np.nanmedian(np.stack([anos[a] for a in depois]), axis=0) - antes
    q = terra & (antes >= antes_min) & (dif <= corte)
    for a in persistir:
        q &= anos[a] - antes <= no_ano
    m = grade()
    m.GetRasterBand(1).WriteArray(q.astype("uint8"))
    vm = ogr.GetDriverByName("Memory").CreateDataSource("p")
    lp = vm.CreateLayer("p", None, ogr.wkbPolygon)
    lp.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
    gdal.Polygonize(m.GetRasterBand(1), m.GetRasterBand(1), lp, 0, ["8CONNECTED=8"])
    return [f.GetGeometryRef().Clone() for f in lp if f.GetGeometryRef().GetArea() >= min_px * 100], q


def mascara(geoms):
    ds = ogr.GetDriverByName("Memory").CreateDataSource("m")
    camada = ds.CreateLayer("m", None, ogr.wkbPolygon)
    for g in geoms:
        f = ogr.Feature(camada.GetLayerDefn())
        f.SetGeometry(g)
        camada.CreateFeature(f)
    m = grade()
    gdal.RasterizeLayer(m, [1], camada, burn_values=[1])
    return m.ReadAsArray() == 1


# variações do método: o total muda com elas; as "exigentes" entram na regra do grupo 1
VARIACOES = {"queda_015": dict(corte=-0.15, no_ano=-0.10), "queda_025": dict(corte=-0.25, no_ano=-0.20),
             "antes_060": dict(antes_min=0.60), "antes_2019_2020": dict(base=(2019, 2020)),
             "depois_2025_2026": dict(depois=(2025, 2026)), "persistir_2024_2026": dict(persistir=(2024, 2025, 2026))}
EXIGENTES = ("queda_025", "antes_060", "antes_2019_2020")

_, queda = detectar()
gpkg = ogr.Open(os.path.join(DADOS, "manchas.gpkg"), 1)
camada = gpkg.GetLayerByName("manchas")
pixels = {f["id"]: mascara([f.GetGeometryRef().Clone()]) & queda for f in camada}

resumo_var, fica = {}, {}
for nome, kw in VARIACOES.items():
    geoms, _ = detectar(**kw)
    m = mascara(geoms)
    resumo_var[nome] = dict(manchas=len(geoms), ha=round(sum(g.GetArea() for g in geoms) / 1e4, 2))
    fica[nome] = {i: (k & m).sum() >= 0.5 * k.sum() for i, k in pixels.items()}

leitura = {int(r["id"]): r["leitura"] for r in
           csv.DictReader(open(os.path.join(DADOS, "leitura_visual.csv"), encoding="utf-8-sig"), delimiter=";")}
arq = os.path.join(DADOS, "manchas.csv")
leitor = csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";")
linhas = list(leitor)
for r in linhas:
    i = int(r["id"])
    serie = [float(np.nanmedian(anos[a][pixels[i]])) for a in ANOS]
    voltando = serie[-1] - min(serie) >= VOLTA
    resiste = all(fica[v][i] for v in EXIGENTES)
    vista = leitura[i]
    if vista in ("duvidosa", "esperada"):
        grupo = 3
    elif vista == "clara" and not voltando and resiste:
        grupo = 1
    else:
        grupo = 2
    r.update(grupo=grupo, leitura_visual=vista, voltando="sim" if voltando else "não",
             resiste_corte="sim" if resiste else "não",
             **{f"ndvi_{a}": f"{v:.2f}".replace(".", ",") for a, v in zip(ANOS, serie)})

campos = list(linhas[0].keys())
with open(arq, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, campos, delimiter=";")
    w.writeheader()
    w.writerows(linhas)

if camada.GetLayerDefn().GetFieldIndex("grupo") < 0:
    camada.CreateField(ogr.FieldDefn("grupo", ogr.OFTInteger))
grupos = {int(r["id"]): r["grupo"] for r in linhas}
camada.ResetReading()
for f in camada:
    f["grupo"] = grupos[f["id"]]
    camada.SetFeature(f)
gpkg = None

R = json.load(open(os.path.join(DADOS, "resumo.json"), encoding="utf-8"))
R["variacoes"] = resumo_var
R["grupos"] = {g: dict(manchas=sum(r["grupo"] == g for r in linhas),
                       ha=round(sum(float(r["area_ha"].replace(",", ".")) for r in linhas if r["grupo"] == g), 2))
               for g in (1, 2, 3)}
# o grupo 3 (provável falso) fica na lista, mas fora dos totais
validas = [r for r in linhas if r["grupo"] != 3]
area = lambda r: float(r["area_ha"].replace(",", "."))
bairros = {}
for r in validas:
    n, h = bairros.get(r["bairro"], (0, 0.0))
    bairros[r["bairro"]] = (n + 1, h + area(r))
R["validas"] = dict(manchas=len(validas), ha=round(sum(map(area, validas)), 2))
R["por_bairro_validas"] = sorted(([b, n, round(h, 2)] for b, (n, h) in bairros.items()), key=lambda t: -t[2])
R["em_todas_variacoes"] = sum(all(fica[v][int(r["id"])] for v in VARIACOES) for r in validas)
json.dump(R, open(os.path.join(DADOS, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(R["grupos"], resumo_var, R["em_todas_variacoes"])
for g in (1, 2, 3):
    print("grupo", g, [(int(r["id"]), r["ano_queda"], r["voltando"], r["resiste_corte"], r["leitura_visual"]) for r in linhas if r["grupo"] == g])
