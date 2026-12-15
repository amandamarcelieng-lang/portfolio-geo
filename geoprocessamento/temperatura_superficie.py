"""Temperatura da superfície de Niterói a partir do Landsat 8 (banda térmica 10).

Para cada cena: lê só o recorte de Niterói direto do acervo público do Google
(gcp-public-data-landsat, Coleção 1, nível 1TP), calcula

    radiância -> temperatura de brilho -> emissividade pelo NDVI -> LST (°C)

mascara nuvem, água e o que está fora de Niterói, e cruza o resultado com a
vegetação (NDVI) e com a distância até a hidrografia do Mapa 6 (Plano Diretor, 2019).

Saídas em temperatura/: GeoTIFFs (SIRGAS 2000 / UTM 23S), PNGs para o mapa web,
grade de consulta e resultados.json.

Uso:  python geoprocessamento/temperatura_superficie.py
Requer: pip install rasterio numpy scipy shapely pillow
Limites: LST de banda única, SEM correção atmosférica (subestima alguns °C); serve
para comparar áreas e estações, não como medida absoluta. Imagem das ~9h50 locais.
"""
import json, os, re, sys, math, pathlib, urllib.request
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.transform import Affine
from rasterio.features import rasterize
from rasterio.warp import reproject, Resampling, calculate_default_transform, transform_bounds
from scipy import ndimage
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "temperatura"
SAIDA.mkdir(exist_ok=True)
BASE = "https://storage.googleapis.com/gcp-public-data-landsat/LC08/01/217/076"
CENAS = {
    "verao": "LC08_L1TP_217076_20190224_20190308_01_T1",    # 24/02/2019
    "inverno": "LC08_L1TP_217076_20200602_20200608_01_T1",  # 02/06/2020
}
# recorte (UTM 23S, SIRGAS 2000, EPSG:31983): E, N
E0, E1, N0, N1 = 688000, 716000, 7452000, 7476000
OFFSET_N = 10_000_000   # o Landsat C1 entrega UTM 23 com N sem o falso norte do hemisfério sul
CRS = "EPSG:31983"

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
if os.path.exists("/root/.ccr/ca-bundle.crt"):
    os.environ.setdefault("GDAL_HTTP_CAINFO", "/root/.ccr/ca-bundle.crt")

def mtl(cena):
    t = urllib.request.urlopen(f"{BASE}/{cena}/{cena}_MTL.txt", timeout=60).read().decode()
    g = lambda k: float(re.search(k + r" = ([-0-9.eE+]+)", t).group(1))
    d = re.search(r'DATE_ACQUIRED = ([0-9-]+)', t).group(1)
    h = re.search(r'SCENE_CENTER_TIME = "([0-9:]+)', t).group(1)
    return dict(ML=g("RADIANCE_MULT_BAND_10"), AL=g("RADIANCE_ADD_BAND_10"), K1=g("K1_CONSTANT_BAND_10"),
                K2=g("K2_CONSTANT_BAND_10"), sun=g("SUN_ELEVATION"), data=d, hora=h,
                MP={b: g(f"REFLECTANCE_MULT_BAND_{b}") for b in (3, 4, 5)},
                AP={b: g(f"REFLECTANCE_ADD_BAND_{b}") for b in (3, 4, 5)})

def banda(cena, nome):
    with rasterio.open(f"{BASE}/{cena}/{cena}_{nome}.TIF") as s:
        w = from_bounds(E0, N0 - OFFSET_N, E1, N1 - OFFSET_N, s.transform)
        w = w.round_offsets().round_lengths()
        a = s.read(1, window=w)
        t = s.window_transform(w)
    return a, Affine(t.a, t.b, t.c, t.d, t.e, t.f + OFFSET_N)

def contexto():
    """Máscara de Niterói (terra, dentro do recorte do mapa) e hidrografia, do Mapa 6."""
    txt = (RAIZ / "bacias-data.js").read_text(encoding="utf-8")
    D = json.loads(txt[txt.index("=") + 1:].rstrip().rstrip(";"))
    def evenodd(lista):
        g = None
        for flat in lista:
            if len(flat) < 8:
                continue
            p = Polygon([(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]).buffer(0)
            g = p if g is None else g.symmetric_difference(p)
        return g
    return D, evenodd(D["ctx"]["mar"]), evenodd(D["ctx"]["vizinhos"])

def lst_cena(cena):
    m = mtl(cena)
    b10, T = banda(cena, "B10"); b4, _ = banda(cena, "B4"); b5, _ = banda(cena, "B5")
    b3, _ = banda(cena, "B3"); bqa, _ = banda(cena, "BQA")
    L = m["ML"] * b10.astype("float64") + m["AL"]
    BT = m["K2"] / np.log(m["K1"] / np.where(L > 0, L, np.nan) + 1)         # K
    refl = lambda q, b: (m["MP"][b] * q + m["AP"][b]) / math.sin(math.radians(m["sun"]))
    r3, r4, r5 = refl(b3, 3), refl(b4, 4), refl(b5, 5)
    ndvi = (r5 - r4) / (r5 + r4)
    ndwi = (r3 - r5) / (r3 + r5)
    # emissividade (Sobrino et al.): solo nu, mistura e vegetação plena
    pv = np.clip((ndvi - 0.2) / (0.5 - 0.2), 0, 1) ** 2
    eps = np.where(ndvi < 0.2, 0.979 - 0.046 * r4, np.where(ndvi > 0.5, 0.99, 0.004 * pv + 0.986))
    lam, rho = 10.895e-6, 1.438e-2
    lst = BT / (1 + (lam * BT / rho) * np.log(eps)) - 273.15
    conf = lambda lo: ((bqa >> lo) & 3) >= 2   # confiança média/alta
    ruim = (bqa == 1) | conf(5) | conf(7) | conf(11) | (b10 == 0) | ~np.isfinite(lst)
    agua = ndwi > 0.05
    return dict(m=m, T=T, lst=lst, ndvi=ndvi, ruim=ruim, agua=agua)

def main():
    D, mar, viz = contexto()
    res = {"cenas": {}, "faixas_ndvi": {}, "distancia_rio": {}, "estratificado": {}}
    camadas = {}
    for chave, cena in CENAS.items():
        c = lst_cena(cena)
        T = c["T"]; h, w = c["lst"].shape
        cx = (T.c + T.a * (np.arange(w) + .5)); cy = (T.f + T.e * (np.arange(h) + .5))
        # máscara de Niterói: terra, fora dos vizinhos, dentro da moldura do mapa
        fora = unary_union([mar, viz])
        mascara = ~rasterize([(fora, 1)], out_shape=(h, w), transform=T, fill=0, all_touched=False).astype(bool)
        mascara &= (cx[None, :] > 692965) & (cx[None, :] < 711755) & (cy[:, None] > 7458160) & (cy[:, None] < 7471286)
        validos = mascara & ~c["ruim"] & ~c["agua"]
        lst = np.where(validos, c["lst"], np.nan)
        ndvi = np.where(validos, c["ndvi"], np.nan)
        cobertura = float(validos.sum() / max(1, (mascara & ~c["agua"]).sum()))
        # distância à hidrografia (m): linhas rasterizadas na mesma grade
        linhas = [LineString([(l[i], l[i + 1]) for i in range(0, len(l), 2)]) for l in D["lines"]]
        rio = rasterize([(g, 1) for g in linhas], out_shape=(h, w), transform=T, fill=0, all_touched=True).astype(bool)
        dist = ndimage.distance_transform_edt(~rio) * abs(T.a)
        camadas[chave] = dict(lst=lst, ndvi=ndvi, dist=dist, T=T, validos=validos, mascara=mascara)
        v = lst[validos]
        res["cenas"][chave] = dict(cena=cena, data=c["m"]["data"], hora_utc=c["m"]["hora"], sol_elev=round(c["m"]["sun"], 1),
            pixels_validos=int(validos.sum()), cobertura_sem_nuvem=round(cobertura, 3),
            media=round(float(np.nanmean(v)), 2), p5=round(float(np.nanpercentile(v, 5)), 2),
            mediana=round(float(np.nanmedian(v)), 2), p95=round(float(np.nanpercentile(v, 95)), 2),
            minimo=round(float(np.nanmin(v)), 2), maximo=round(float(np.nanmax(v)), 2))
        # faixas de NDVI
        classes = [("Solo exposto e áreas construídas", -1, .2), ("Vegetação rala ou mista", .2, .4), ("Vegetação média", .4, .6), ("Vegetação densa", .6, 2)]
        res["faixas_ndvi"][chave] = [dict(classe=n, ndvi_de=a, ndvi_ate=b, area_km2=round(float(((ndvi >= a) & (ndvi < b)).sum() * 900 / 1e6), 2),
            lst_media=round(float(np.nanmean(lst[(ndvi >= a) & (ndvi < b)])), 2)) for n, a, b in classes]
        # distância à hidrografia
        faixas = [(0, 60), (60, 150), (150, 300), (300, 600), (600, 1e9)]
        rot = ["até 60 m", "60 a 150 m", "150 a 300 m", "300 a 600 m", "mais de 600 m"]
        res["distancia_rio"][chave] = []
        for (a, b), r in zip(faixas, rot):
            s = validos & (dist >= a) & (dist < b)
            res["distancia_rio"][chave].append(dict(faixa=r, area_km2=round(float(s.sum() * 900 / 1e6), 2),
                lst_media=round(float(np.nanmean(lst[s])), 2), ndvi_medio=round(float(np.nanmean(ndvi[s])), 3)))
        # controle: dentro de cada classe de NDVI, a distância ao rio ainda muda a temperatura?
        est = []
        for n, a, b in classes:
            lin = {"classe": n}
            for (da, db), r in zip([(0, 150), (150, 600), (600, 1e9)], ["perto (até 150 m)", "médio (150 a 600 m)", "longe (mais de 600 m)"]):
                s = validos & (ndvi >= a) & (ndvi < b) & (dist >= da) & (dist < db)
                lin[r] = dict(n=int(s.sum()), lst=round(float(np.nanmean(lst[s])), 2) if s.sum() > 30 else None)
            est.append(lin)
        res["estratificado"][chave] = est
        print(chave, res["cenas"][chave])

        # GeoTIFF em SIRGAS 2000 / UTM 23S
        prof = dict(driver="GTiff", height=h, width=w, count=2, dtype="float32", crs=CRS, transform=T, nodata=np.nan, compress="deflate", predictor=3)
        with rasterio.open(SAIDA / f"lst_{chave}.tif", "w", **prof) as d:
            d.write(lst.astype("float32"), 1); d.write(ndvi.astype("float32"), 2)
            d.set_band_description(1, "LST (graus C)"); d.set_band_description(2, "NDVI")

    # escala comum às duas estações para a diferença; escala própria para cada mapa
    PAL = [(0, (90, 200, 250)), (.25, (168, 230, 207)), (.5, (255, 229, 154)), (.75, (255, 159, 10)), (1, (255, 59, 48))]
    def cor(t):
        t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,))
        for (p0, c0), (p1, c1) in zip(PAL[:-1], PAL[1:]):
            m = (t >= p0) & (t <= p1); k = ((t - p0) / (p1 - p0))[m, None]
            out[m] = np.array(c0) * (1 - k) + np.array(c1) * k
        return out
    res["escala"] = {}; res["bounds"] = None; res["grade"] = {}
    for chave, c in camadas.items():
        lst = c["lst"]; T = c["T"]; h, w = lst.shape
        lo, hi = float(np.nanpercentile(lst, 2)), float(np.nanpercentile(lst, 98))
        res["escala"][chave] = [round(lo, 1), round(hi, 1)]
        # reprojeta para Web Mercator (EPSG:3857) para o Leaflet sobrepor sem deslocamento
        b = rasterio.transform.array_bounds(h, w, T)
        dT, dw, dh = calculate_default_transform(CRS, "EPSG:3857", w, h, *b, resolution=30)
        dst = np.full((dh, dw), np.nan, dtype="float32")
        reproject(lst.astype("float32"), dst, src_transform=T, src_crs=CRS, dst_transform=dT, dst_crs="EPSG:3857", resample=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
        ok = np.isfinite(dst)
        # corta as margens vazias para o mapa abrir centrado nos dados
        ls, cs = np.where(ok.any(axis=1))[0], np.where(ok.any(axis=0))[0]
        r0, r1, c0, c1 = ls[0], ls[-1] + 1, cs[0], cs[-1] + 1
        dst = dst[r0:r1, c0:c1]; ok = ok[r0:r1, c0:c1]; dh, dw = dst.shape
        dT = dT * rasterio.Affine.translation(c0, r0)
        rgba = np.zeros((dh, dw, 4), dtype="uint8")
        rgba[..., :3] = cor((dst - lo) / (hi - lo)).astype("uint8"); rgba[..., 3] = np.where(ok, 255, 0)
        Image.fromarray(rgba, "RGBA").save(SAIDA / f"lst_{chave}.png", optimize=True)
        # grade de consulta: 1 byte por pixel, T = 10 + v/5 (0,2 °C de passo); 0 = sem dado
        g = np.where(ok, np.clip(np.round((dst - 10) * 5) + 1, 1, 255), 0).astype("uint8")
        Image.fromarray(g, "L").save(SAIDA / f"grade_{chave}.png", optimize=True)
        west, south, east, north = transform_bounds("EPSG:3857", "EPSG:4326", *rasterio.transform.array_bounds(dh, dw, dT))
        res["bounds"] = [[south, west], [north, east]]
        res["grade"][chave] = dict(largura=dw, altura=dh)
    # diferença verão - inverno (pixels válidos nas duas)
    a, b = camadas["verao"], camadas["inverno"]
    ok = np.isfinite(a["lst"]) & np.isfinite(b["lst"])
    dif = np.where(ok, a["lst"] - b["lst"], np.nan)
    res["diferenca"] = dict(media=round(float(np.nanmean(dif)), 2), pixels=int(ok.sum()))
    # as duas estações têm grades iguais? (mesma cena, mesmo recorte)
    res["gerado_por"] = "geoprocessamento/temperatura_superficie.py"
    (SAIDA / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("faixas_ndvi", "distancia_rio", "estratificado")}, ensure_ascii=False)[:3000])

if __name__ == "__main__":
    main()
