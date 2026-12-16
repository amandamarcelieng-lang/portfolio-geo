"""Dados da vista 3D da rota inteira do coletor-tronco (PV-01 -> ETE Itaipu): relevo SRTM 30 m, água, ruas, Alternativas A e B e nomes das ruas.
Uso: python coletor_3d.py PASTA_DO_ESTUDO RUAS_DA_ROTA.json SAIDA.json   (ruas-da-rota.json vem de ruas_da_rota.py)"""
import sys, io, json, math, pickle, pathlib, urllib.request, warnings
warnings.filterwarnings("ignore")
import numpy as np
from PIL import Image
from pyproj import Transformer
from shapely.ops import linemerge
from shapely.geometry import box, Point
from shapely.prepared import prep
ENT, RUAS, SAI = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
to_ll = Transformer.from_crs(31983, 4326, always_xy=True).transform
Z = 15; PASSO = 25.0
G = pickle.load(open(ENT / "geom.pkl", "rb")); A, B = G["A"], G["B"]
A = linemerge(A) if A.geom_type == "MultiLineString" else A; B = linemerge(B) if B.geom_type == "MultiLineString" else B
_tiles = {}
def tile(x, y):
    if (x, y) not in _tiles:
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png"
        im = np.array(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=60).read())).convert("RGB"), dtype=float)
        _tiles[(x, y)] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
    return _tiles[(x, y)]
def cota(e, n):
    lon, lat = to_ll(e, n); N = 2 ** Z
    fx = (lon + 180) / 360 * N; fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * N
    tx, ty = int(fx), int(fy); a = tile(tx, ty); px, py = (fx - tx) * 256 - .5, (fy - ty) * 256 - .5
    x0, y0 = int(max(0, min(254, math.floor(px)))), int(max(0, min(254, math.floor(py)))); dx, dy = px - x0, py - y0
    return a[y0, x0] * (1 - dx) * (1 - dy) + a[y0, x0 + 1] * dx * (1 - dy) + a[y0 + 1, x0] * (1 - dx) * dy + a[y0 + 1, x0 + 1] * dx * dy
bb = A.union(B).buffer(160).bounds; ox, oy = bb[0], bb[1]
nx = int((bb[2] - ox) / PASSO) + 1; ny = int((bb[3] - oy) / PASSO) + 1
agua = prep(G["lagoas"][0].buffer(0) if len(G["lagoas"]) == 1 else __import__("shapely.ops", fromlist=["unary_union"]).unary_union(G["lagoas"]))
mar = prep(__import__("shapely.ops", fromlist=["unary_union"]).unary_union(G["mar"])) if G.get("mar") else None
z = []; fl = []
for j in range(ny):
    zl = []; fr = ""
    for i in range(nx):
        e, n = ox + i * PASSO, oy + j * PASSO; p = Point(e, n)
        a = agua.contains(p) or (mar is not None and mar.contains(p)); fr += "1" if a else "0"
        zl.append(0.0 if a else round(float(cota(e, n)), 1))
    z.append(zl); fl.append(fr)
jan = box(ox, oy, ox + (nx - 1) * PASSO, oy + (ny - 1) * PASSO)
def drape(g, passo=25.0, tol=4.0):
    out = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type != "LineString" or p.length < 20: continue
        p = p.simplify(tol); n = max(2, int(p.length / passo) + 1)
        out.append([[round(c.x - ox), round(c.y - oy), round(float(cota(c.x, c.y)), 1)] for c in (p.interpolate(k * p.length / (n - 1)) for k in range(n))])
    return out
perto = A.union(B).buffer(450)
vias = [l for v in G["vias"] if v.intersects(perto) for l in drape(v.intersection(perto).intersection(jan))]
def rota(g):
    n = max(2, int(g.length / 20) + 1); return [[round(c.x - ox, 1), round(c.y - oy, 1), round(float(cota(c.x, c.y)), 1)] for c in (g.interpolate(k * g.length / (n - 1)) for k in range(n))]
ruas = json.load(open(RUAS, encoding="utf8")); nomes = []
for k in ("B", "A"):
    for s_ in ruas[k]:
        if s_["m"] < 250 or s_["rua"].startswith("("): continue
        if any(n[0] == s_["rua"] and math.hypot(n[1] + ox - s_["x"], n[2] + oy - s_["y"]) < 1100 for n in nomes): continue   # no máximo um rótulo por rua a cada 1,1 km
        nomes.append([s_["rua"], round(s_["x"] - ox, 1), round(s_["y"] - oy, 1), round(float(cota(s_["x"], s_["y"])), 1)])
d = dict(nx=nx, ny=ny, passo=PASSO, origem=[round(ox, 1), round(oy, 1)], z=z, agua=fl, vias=vias, rotas=[dict(nome="Alternativa A · menor caminho pelas ruas", cor="#e0245e", tracejada=True, pts=rota(A)), dict(nome="Alternativa B · evita APP", cor="#0f9a6b", tracejada=False, pts=rota(B))],
         marcos=[dict(nome="PV-01", pt=[round(G["pv"][0] - ox + 0.0, 1), round(G["pv"][1] - oy, 1), round(float(cota(*G["pv"])), 1)]), dict(nome="ETE Itaipu", pt=[round(G["ete"][0] - ox, 1), round(G["ete"][1] - oy, 1), round(float(cota(*G["ete"])), 1)])],
         nomes=nomes, fonte="relevo SRTM 30 m (AWS Terrain Tiles), ruas e endereços Overture Maps, hidrografia e lagoa Prefeitura de Niterói / Overture")
json.dump(d, open(SAI, "w"), separators=(",", ":"))
print("3D completo:", nx, "x", ny, "| vias", len(vias), "| nomes", [n[0] for n in d["nomes"]], "| zmax", max(map(max, z)), "|", round(SAI.stat().st_size / 1024), "KB")
