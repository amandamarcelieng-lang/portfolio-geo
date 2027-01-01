# Sensoriamento remoto em Niterói - passo 1: imagens Sentinel-2 L2A públicas, inverno (jun-set) de 2019 a 2026.
# Fonte: catálogo Earth Search (Element84), COGs no AWS Open Data. Roda com o Python do QGIS.
# Saída: um composto anual (mediana dos pixels sem nuvem) em EPSG:31983, 10 m.
import json, os, urllib.request
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
for k, v in {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "5",
             "GDAL_HTTP_RETRY_DELAY": "3", "AWS_NO_SIGN_REQUEST": "YES"}.items():
    gdal.SetConfigOption(k, v)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(BASE, "dados-sensoriamento")   # fora do repositório
os.makedirs(CACHE, exist_ok=True)
BOUNDS = [689500, 7455000, 711500, 7472500]
ANOS = range(2019, 2027)
POR_ANO = 5
TILES = ("23KPQ", "23KQQ")   # KQQ cobre a ponta leste, além de E 709.800


def stac(tile, ano):
    body = {"collections": ["sentinel-2-l2a"], "datetime": f"{ano}-06-01T00:00:00Z/{ano}-09-30T23:59:59Z",
            "query": {"grid:code": {"eq": f"MGRS-{tile}"}, "eo:cloud_cover": {"lt": 20}}, "limit": 100}
    req = urllib.request.Request("https://earth-search.aws.element84.com/v1/search",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=90))["features"]


def ler(href, res_alg="near"):
    ds = gdal.Warp("", "/vsicurl/" + href, format="MEM", outputBounds=BOUNDS, xRes=10, yRes=10,
                   dstSRS="EPSG:31983", resampleAlg=res_alg, srcNodata=0, dstNodata=0)
    return ds.ReadAsArray()


def cena(itens, bandas):
    """Lê uma data juntando os dois tiles. Devolve refletância (NaN onde há nuvem ou falta dado)."""
    out = {b: np.full((1750, 2200), np.nan, "float32") for b in bandas}
    for it in itens:
        falta = np.isnan(out["red"])
        if not falta[:, 2030:].any() and it["properties"]["grid:code"].endswith("KQQ"):
            continue
        aplicado = it["properties"].get("earthsearch:boa_offset_applied", False)
        scl = ler(it["assets"]["scl"]["href"])
        bom = falta & ~np.isin(scl, [0, 1, 3, 8, 9, 10])
        for b in bandas:
            a = it["assets"][b]
            rb = (a.get("raster:bands") or [{}])[0]
            offset = 0.0 if aplicado else rb.get("offset", 0.0)
            dn = ler(a["href"], "bilinear")
            ok = bom & (dn > 0)
            out[b][ok] = np.maximum(dn[ok] * 0.0001 + offset, 0.0001)
    return out


def salvar(nome, arr):
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(os.path.join(CACHE, nome), 2200, 1750, 1, gdal.GDT_Float32,
                    ["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES"])
    ds.SetGeoTransform([BOUNDS[0], 10, 0, BOUNDS[3], 0, -10])
    ds.SetProjection('EPSG:31983')
    b = ds.GetRasterBand(1)
    b.SetNoDataValue(-9999)
    b.WriteArray(np.where(np.isnan(arr), -9999, arr))


WC = os.path.join(CACHE, "worldcover_2021.tif")   # usado só como máscara de água
if not os.path.exists(WC):
    gdal.Warp(WC, "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                  "ESA_WorldCover_10m_2021_v200_S24W045_Map.tif",
              outputBounds=BOUNDS, xRes=10, yRes=10, dstSRS="EPSG:31983", resampleAlg="near",
              creationOptions=["COMPRESS=DEFLATE"])

for ano in ANOS:
    if os.path.exists(os.path.join(CACHE, f"ndvi_{ano}.tif")) and os.path.exists(os.path.join(CACHE, f"cenas_{ano}.json")):
        continue
    datas = {}
    for tile in TILES:
        for it in stac(tile, ano):
            d = it["properties"]["datetime"][:10]
            atual = datas.setdefault(d, {}).get(tile)
            # se o catálogo tiver duas versões da mesma data, fica a de processamento mais novo
            if atual is None or it["id"] > atual["id"]:
                datas[d][tile] = it
    datas = {d: t for d, t in datas.items() if "23KPQ" in t}
    melhores = sorted(datas, key=lambda d: datas[d]["23KPQ"]["properties"]["eo:cloud_cover"])[:POR_ANO]
    rgb = ano in (2019, 2026)
    bandas = ["red", "nir"] + (["green", "blue"] if rgb else [])
    pilha = {k: [] for k in ["ndvi"] + (["red", "green", "blue"] if rgb else [])}
    usadas = []
    for d in sorted(melhores):
        itens = [datas[d][t] for t in TILES if t in datas[d]]
        c = cena(itens, bandas)
        pilha["ndvi"].append((c["nir"] - c["red"]) / (c["nir"] + c["red"]))
        for b in pilha:
            if b != "ndvi":
                pilha[b].append(c[b])
        usadas.append({"data": d, "ids": [i["id"] for i in itens],
                       "nuvem_tile_pct": round(datas[d]["23KPQ"]["properties"]["eo:cloud_cover"], 3)})
        print(ano, d, "ok", flush=True)
    import warnings
    warnings.simplefilter("ignore", RuntimeWarning)
    for b, p in pilha.items():
        salvar(f"{b}_{ano}.tif", np.nanmedian(np.stack(p), axis=0))
    with open(os.path.join(CACHE, f"cenas_{ano}.json"), "w", encoding="utf-8") as f:
        json.dump(usadas, f, ensure_ascii=False, indent=1)
print("pronto")
