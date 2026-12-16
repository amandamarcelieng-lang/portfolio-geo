"""Bacia contribuinte da Lagoa de Itaipu (Niterói) delimitada a partir do relevo Copernicus GLO-30.
Etapas: recorte e reprojeção para UTM 23S (metros) -> lagoa e mar como sumidouros -> condicionamento (preenchimento de depressões)
-> direção de fluxo D8 -> acumulação -> limiar de rios calibrado pela hidrografia do Mapa 6 -> sub-bacias das entradas da lagoa -> conferência.
Uso: python bacias_itaipu.py DEM_TILE.tif PASTA_DO_ESTUDO_COLETOR PASTA_SAIDA"""
import sys, json, math, pickle, pathlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, rasterio
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from rasterio import features
from shapely.geometry import shape, mapping, LineString
from shapely.ops import unary_union, linemerge
DEM, ENT, SAI = pathlib.Path(sys.argv[1].split(',')[0]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]); SAI.mkdir(parents=True, exist_ok=True)
RAIZ = pathlib.Path(__file__).resolve().parent
G = pickle.load(open(ENT / "geom.pkl", "rb")); hid = json.load(open(RAIZ / "dados/hidrografia_niteroi_31983.geojson"))
PX = 30.0; X0, X1, Y0, Y1 = 693000, 709000, 7457000, 7466500
# 1) recorte e reprojeção: o DEM vem em graus (EPSG:4326), as derivadas precisam de metros
nx, ny = int((X1 - X0) / PX), int((Y1 - Y0) / PX); tr = from_origin(X0, Y1, PX, PX)
_ts = [rasterio.open(t) for t in sys.argv[1].split(",")]
if len(_ts) > 1:
    from rasterio.merge import merge as _merge
    _m, _t = _merge(_ts); _p = _ts[0].profile; _p.update(height=_m.shape[1], width=_m.shape[2], transform=_t, driver="GTiff", tiled=False, compress=None)
    with rasterio.open(SAI / "_dem_mosaico.tif", "w", **_p) as _o: _o.write(_m)
    DEM = SAI / "_dem_mosaico.tif"
src = rasterio.open(DEM); dem = np.full((ny, nx), np.nan, dtype="float32")
reproject(rasterio.band(src, 1), dem, dst_transform=tr, dst_crs="EPSG:31983", resampling=Resampling.bilinear, dst_nodata=np.nan)
print("DEM", dem.shape, "min/max", np.nanmin(dem), np.nanmax(dem), "nodata", int(np.isnan(dem).sum()))
# 2) água como sumidouro: lagoa e mar saem do DEM (viram vazio) e recebem rótulo
def mascara(geoms): return features.rasterize([(g, 1) for g in geoms], out_shape=(ny, nx), transform=tr, fill=0, dtype="uint8").astype(bool)
# água: lagoa de Itaipu (sumidouro principal) e demais corpos d'água/mar (Overture base/water + contexto do estudo), todos tratados como saídas
import pyarrow.dataset as ds, pyarrow.fs as pfs, pyarrow.compute as pc
from shapely import wkb as _wkb
from shapely.ops import transform as _tf
from pyproj import Transformer as _T
_w, _s, _e, _n = transform_bounds("EPSG:31983", "EPSG:4326", X0, Y0, X1, Y1); _pj = _T.from_crs(4326, 31983, always_xy=True).transform
_d = ds.dataset("overturemaps-us-west-2/release/2026-11-18.0/theme=base/type=water/", filesystem=pfs.S3FileSystem(anonymous=True, region="us-west-2"), format="parquet")
_t = _d.to_table(columns=["names", "class", "subtype", "geometry"], filter=(pc.field("bbox", "xmin") < _e) & (pc.field("bbox", "xmax") > _w) & (pc.field("bbox", "ymin") < _n) & (pc.field("bbox", "ymax") > _s))
outras = []
for nm, cl, st, g in zip(_t.column("names").to_pylist(), _t.column("class").to_pylist(), _t.column("subtype").to_pylist(), _t.column("geometry").to_pylist()):
    gg = _tf(_pj, _wkb.loads(bytes(g)))
    if gg.geom_type in ("Polygon", "MultiPolygon") and gg.area > 5e4 and "Itaipu" not in ((nm or {}).get("primary") or ""): outras.append(gg)
print("outros corpos d'água (>0,05 km²):", len(outras), [round(o.area / 1e6, 2) for o in outras][:12])
lagoa = mascara(G["lagoas"]); mar = (mascara(G["mar"]) | (mascara(outras) if outras else False)) & ~lagoa
land = dem.copy(); land[lagoa | mar] = np.nan
np.save(SAI / "_land.npy", land); np.save(SAI / "_lagoa.npy", lagoa); np.save(SAI / "_mar.npy", mar)
json.dump(dict(nx=nx, ny=ny, px=PX, origem=[X0, Y1]), open(SAI / "_grade.json", "w"))
print("lagoa cells", int(lagoa.sum()), "mar cells", int(mar.sum()))

# 3) condicionamento + direção de fluxo D8 em um passo: Priority-Flood com epsilon (Barnes et al. 2014).
#    A inundação parte das saídas reais (lagoa, mar e borda do recorte); cada célula guarda por qual vizinha foi alcançada = direção D8.
#    Depressões espúrias são preenchidas só até o ponto de transbordo, e as áreas planas ganham gradiente mínimo.
import heapq
EPS = 1e-3; H, W = land.shape
agua = lagoa | mar; z = np.where(np.isnan(land), np.inf, land).astype("float64")
OFF = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
filled = np.full((H, W), np.inf); parent = np.full(H * W, -1, dtype=np.int64); rotulo = np.zeros((H, W), dtype=np.int8)   # 1 lagoa, 2 mar, 3 borda
vis = np.zeros((H, W), dtype=bool); heap = []; ordem = []
def semear(r, c, f, rot):
    vis[r, c] = True; filled[r, c] = f; rotulo[r, c] = rot; heapq.heappush(heap, (f, r * W + c))
for r in range(H):
    for c in range(W):
        if lagoa[r, c]: semear(r, c, -50.0, 1)
        elif mar[r, c]: semear(r, c, -60.0, 2)
for r in range(H):
    for c in range(W):
        if not vis[r, c] and (r in (0, H - 1) or c in (0, W - 1)) and not np.isinf(z[r, c]): semear(r, c, z[r, c], 3)
while heap:
    f, i = heapq.heappop(heap); r, c = divmod(i, W); ordem.append(i)
    for dr, dc in OFF:
        rr, cc = r + dr, c + dc
        if 0 <= rr < H and 0 <= cc < W and not vis[rr, cc]:
            vis[rr, cc] = True; fz = max(z[rr, cc], f + EPS); filled[rr, cc] = fz; parent[rr * W + cc] = i; rotulo[rr, cc] = rotulo[r, c]; heapq.heappush(heap, (fz, rr * W + cc))
terra = ~agua; fill = np.where(terra, filled - z, 0.0); fill[~np.isfinite(fill)] = 0
print("preenchimento: máx %.1f m | p99 %.2f m | células com > 2 m: %d (%.2f%% da terra)" % (fill.max(), np.percentile(fill[terra], 99), (fill > 2).sum(), 100 * (fill > 2).sum() / terra.sum()))
# 4) acumulação (em células) na ordem inversa da inundação
acc = np.where(terra, 1.0, 0.0).ravel(); 
for i in reversed(ordem):
    p = parent[i]
    if p >= 0 and terra.ravel()[i]: acc[p] += acc[i]
acc = acc.reshape(H, W); acc[agua] = 0
lag_cells = (rotulo == 1) & terra
print("bacia da lagoa: %.2f km² | direto ao mar: %.2f km² | borda: %.2f km²" % (lag_cells.sum() * PX * PX / 1e6, ((rotulo == 2) & terra).sum() * PX * PX / 1e6, ((rotulo == 3) & terra).sum() * PX * PX / 1e6))
np.savez_compressed(SAI / "_fluxo.npz", acc=acc, parent=parent.reshape(H, W), rotulo=rotulo, fill=fill, land=land, ordem=np.array(ordem))

# 5) rios modelados: limiar de acumulação calibrado para igualar a extensão da hidrografia do Mapa 6 dentro da própria bacia
par2 = parent.reshape(H, W)
def passo(i):   # comprimento do passo de i até a vizinha de jusante (30 m reto, 42,4 m diagonal)
    p = parent[i]; return 0.0 if p < 0 else PX * (math.sqrt(2) if (abs(i // W - p // W) == 1 and abs(i % W - p % W) == 1) else 1.0)
passos = np.array([passo(i) for i in range(H * W)]).reshape(H, W)
lag_poly = unary_union([shape(g) for g, v in features.shapes(lag_cells.astype("uint8"), mask=lag_cells, transform=tr) if v == 1]).buffer(0)
ref = unary_union([LineString(f["geometry"]["coordinates"]) for f in hid["features"]]); ref_dentro = ref.intersection(lag_poly)
L_ref = ref_dentro.length
def comp_modelado(T): return float(passos[(acc >= T) & lag_cells].sum())
varredura = [(T, comp_modelado(T)) for T in (10, 20, 30, 45, 60, 90, 130, 200, 300, 500, 800)]
T0 = min(varredura, key=lambda t: abs(t[1] - L_ref))[0]
print("Mapa 6 dentro da bacia: %.1f km | limiar escolhido %d células (%.2f km²) -> %.1f km" % (L_ref / 1000, T0, T0 * PX * PX / 1e6, comp_modelado(T0) / 1000))
def rios_geom(T):
    segs = []
    for i in np.flatnonzero(((acc >= T) & lag_cells).ravel()):
        p = parent[i]
        if p >= 0:
            r, c = divmod(i, W); rp, cp = divmod(p, W)
            segs.append(LineString([(X0 + (c + .5) * PX, Y1 - (r + .5) * PX), (X0 + (cp + .5) * PX, Y1 - (rp + .5) * PX)]))
    return linemerge(unary_union(segs)) if segs else None
rios = rios_geom(T0)
# concordância com a hidrografia do Mapa 6 (tolerância de 3 células = 90 m)
TOL = 90.0
prec = rios.intersection(ref.buffer(TOL)).length / rios.length; rec = ref_dentro.intersection(rios.buffer(TOL)).length / ref_dentro.length
print("concordância (90 m): %.0f%% do modelado está sobre o Mapa 6 | %.0f%% do Mapa 6 está sobre o modelado" % (100 * prec, 100 * rec))

# 6) sub-bacias: cada entrada de rio na lagoa (célula cuja jusante é a lagoa) define uma sub-bacia
raiz = np.full(H * W, -1, dtype=np.int64); lag_flat = lagoa.ravel(); terra_f = terra.ravel(); rot_f = rotulo.ravel()
for i in ordem:
    if not terra_f[i] or rot_f[i] != 1: continue
    p = parent[i]; raiz[i] = i if lag_flat[p] else raiz[p]
areas = {}
for i in np.flatnonzero(raiz >= 0): areas[raiz[i]] = areas.get(raiz[i], 0) + 1
grandes = sorted([k for k, v in areas.items() if v * PX * PX >= 1.0e6], key=lambda k: -areas[k])
rid = np.zeros(H * W, dtype=np.int16)
for n, k in enumerate(grandes, 1): rid[raiz == k] = n
resto = (raiz >= 0) & (rid == 0)
print("sub-bacias >= 1 km²:", len(grandes), [round(areas[k] * PX * PX / 1e6, 2) for k in grandes], "| resto %.2f km² em %d entradas menores" % (resto.sum() * PX * PX / 1e6, len(set(raiz[resto]))))
zf = np.where(np.isnan(land), np.nan, land).ravel()
subs = []
for n, k in enumerate(grandes, 1):
    m = (rid == n); idx = np.flatnonzero(m); area = m.sum() * PX * PX / 1e6
    # talvegue = caminho de maior acumulação a montante da foz, seguindo o D8 ao contrário pelo vizinho de maior acc; aqui: maior distância de fluxo
    r0, c0 = divmod(k, W); lon_lat = _T.from_crs(31983, 4326, always_xy=True).transform(X0 + (c0 + .5) * PX, Y1 - (r0 + .5) * PX)
    geom = unary_union([shape(g) for g, v in features.shapes((rid.reshape(H, W) == n).astype("uint8"), mask=(rid.reshape(H, W) == n), transform=tr) if v == 1]).buffer(0).simplify(25)
    subs.append(dict(id=n, area_km2=round(area, 2), foz_lonlat=[round(lon_lat[0], 5), round(lon_lat[1], 5)], cota_min_m=round(float(np.nanmin(zf[idx])), 0), cota_max_m=round(float(np.nanmax(zf[idx])), 0), geom=geom))
for s_ in subs: print("  sub-bacia %d: %.2f km² | cotas %d–%d m | foz %s" % (s_["id"], s_["area_km2"], s_["cota_min_m"], s_["cota_max_m"], s_["foz_lonlat"]))

# 7) rotas do coletor sobre as bacias
def amostra(linha, n=400):
    out = []
    for k in range(n):
        p = linha.interpolate((k + .5) * linha.length / n); c, r = int((p.x - X0) / PX), int((Y1 - p.y) / PX)
        out.append(0 if not (0 <= r < H and 0 <= c < W) else (int(rid[r * W + c]) if rotulo[r, c] == 1 and rid[r * W + c] > 0 else (99 if rotulo[r, c] == 1 else -int(rotulo[r, c]))))
    return collections.Counter(out), n
import collections
rotas = {}
for nome in ("A", "B"):
    g = G[nome]; g = linemerge(g) if g.geom_type == "MultiLineString" else g; cnt, n = amostra(g)
    rotas[nome] = {("fora da bacia da lagoa" if k <= 0 else ("entorno imediato da lagoa" if k == 99 else f"sub-bacia {k}")): round(100 * v / n, 1) for k, v in sorted(cnt.items())}
    print("rota", nome, rotas[nome])
def onde(pt): c, r = int((pt[0] - X0) / PX), int((Y1 - pt[1]) / PX); return int(rid[r * W + c]) if rotulo[r, c] == 1 else -1
pv_b, ete_b = onde(G["pv"]), onde(G["ete"]); print("PV-01 em sub-bacia", pv_b, "| ETE em sub-bacia", ete_b)

# 8) controles de qualidade: declividade (unidades coerentes), concentração do preenchimento dentro da bacia
dz_dy, dz_dx = np.gradient(np.nan_to_num(land, nan=0.0), PX); decl = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy))); decl[~terra] = np.nan
print("declividade na bacia: média %.1f° | p99 %.1f° | máx %.1f°" % (np.nanmean(decl[lag_cells]), np.nanpercentile(decl[lag_cells], 99), np.nanmax(decl[lag_cells])))
fb = fill[lag_cells]; print("preenchimento dentro da bacia: máx %.1f m | p99 %.2f m | > 2 m em %.2f%% das células" % (fb.max(), np.percentile(fb, 99), 100 * (fb > 2).mean()))
res = dict(fonte_dem="Copernicus GLO-30 (DSM, 30 m, EGM2008), recorte reprojetado para SIRGAS 2000 / UTM 23S (EPSG:31983), células de 30 m",
           metodo="Priority-Flood com epsilon (Barnes et al., 2014): depressões preenchidas só até o transbordo; lagoa de Itaipu, mar e demais corpos d'água como saídas; fluxo D8",
           bacia_lagoa_km2=round(lag_cells.sum() * PX * PX / 1e6, 2), limiar_rios_celulas=T0, limiar_rios_km2=round(T0 * PX * PX / 1e6, 3),
           varredura_limiar=[dict(celulas=int(t), rios_km=round(l / 1000, 1)) for t, l in varredura], mapa6_dentro_da_bacia_km=round(L_ref / 1000, 1), rios_modelados_km=round(rios.length / 1000, 1),
           concordancia_90m=dict(modelado_sobre_mapa6_pct=round(100 * prec), mapa6_sobre_modelado_pct=round(100 * rec)),
           subbacias=[{k: v for k, v in s_.items() if k != "geom"} for s_ in subs], rotas_pct=rotas, pv01_subbacia=pv_b, ete_subbacia=ete_b,
           qualidade=dict(preenchimento_max_m=round(float(fb.max()), 1), preenchimento_p99_m=round(float(np.percentile(fb, 99)), 2), decl_media_graus=round(float(np.nanmean(decl[lag_cells])), 1), decl_p99_graus=round(float(np.nanpercentile(decl[lag_cells], 99)), 1)))
json.dump(res, open(SAI / "bacias-itaipu.json", "w"), ensure_ascii=False, indent=1)
pickle.dump(dict(subs=subs, rios=rios, lag_poly=lag_poly, rid=rid.reshape(H, W), land=land, lagoa=lagoa, mar=mar, tr=tr, T0=T0), open(SAI / "_bacias.pkl", "wb"))
