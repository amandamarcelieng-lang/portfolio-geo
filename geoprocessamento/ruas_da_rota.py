"""Lista, em ordem, as ruas por onde passam a Alternativa A, a Alternativa B e a rede PV-01 a PV-05.
Nome do segmento = names.primary (Overture); sem nome, vale a rua mais frequente nos endereços colados nele (>= 2 e >= 60%).
Uso: python ruas_da_rota.py PASTA_DO_ESTUDO PASTA_DA_REDE SAIDA.json"""
import sys, json, pickle, pathlib, collections, math
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc
from shapely import wkb
from shapely.ops import transform, linemerge
from shapely.strtree import STRtree
from shapely.geometry import Point
from pyproj import Transformer
ENT, RED, SAI = map(pathlib.Path, sys.argv[1:4])
pj = Transformer.from_crs(4326, 31983, always_xy=True).transform; ll = Transformer.from_crs(31983, 4326, always_xy=True).transform
G = pickle.load(open(ENT / "geom.pkl", "rb")); A, B = G["A"], G["B"]
A = linemerge(A) if A.geom_type == "MultiLineString" else A; B = linemerge(B) if B.geom_type == "MultiLineString" else B
Rr = pickle.load(open(RED / "_rede.pkl", "rb")); trechos = Rr["trechos"]; REDE = linemerge(trechos)
zona = A.buffer(80).union(B.buffer(80))
segs = []
for _id, nome, cl, st, g in pickle.load(open(ENT / "vias_overture.pkl", "rb")):
    l = transform(pj, wkb.loads(bytes(g)))
    if l.intersects(zona): segs.append((l, nome))
x0, y0, x1, y1 = zona.bounds; lo = ll(x0, y0); hi = ll(x1, y1)
d = ds.dataset("overturemaps-us-west-2/release/2026-11-18.0/theme=addresses/type=address/", filesystem=fs.S3FileSystem(anonymous=True, region="us-west-2"), format="parquet")
t = d.to_table(columns=["street", "geometry"], filter=(pc.field("bbox", "xmin") > lo[0]) & (pc.field("bbox", "xmax") < hi[0]) & (pc.field("bbox", "ymin") > lo[1]) & (pc.field("bbox", "ymax") < hi[1]))
tree = STRtree([s[0] for s in segs]); votos = collections.defaultdict(collections.Counter)
for rua, gw in zip(t.column("street").to_pylist(), t.column("geometry").to_pylist()):
    if not rua: continue
    p = transform(pj, wkb.loads(bytes(gw))); k = int(tree.nearest(p))
    if segs[k][0].distance(p) <= 30: votos[k][rua.strip()] += 1
def bonito(s):
    peq = {"da", "de", "do", "das", "dos", "e"}; return " ".join(w.lower() if i and w.lower() in peq else w.capitalize() for i, w in enumerate(s.split()))
nome_seg = []
for k, (l, n) in enumerate(segs):
    if n: nome_seg.append((n, "mapa"))
    elif votos[k] and votos[k].most_common(1)[0][1] >= 2 and votos[k].most_common(1)[0][1] / sum(votos[k].values()) >= .6: nome_seg.append((bonito(votos[k].most_common(1)[0][0]), "endereços"))
    else: nome_seg.append((None, None))
def sequencia(linha, passo=5.0):
    seq = []; n = max(2, int(linha.length / passo))
    for i in range(n):
        p = linha.interpolate((i + .5) * linha.length / n); k = int(tree.nearest(p))
        nome, fonte = nome_seg[k] if segs[k][0].distance(p) <= 12 else (None, None)
        nome = nome or "(sem nome no mapa)"
        if seq and seq[-1]["rua"] == nome: seq[-1]["m"] += linha.length / n
        else: seq.append(dict(rua=nome, m=linha.length / n, fonte=fonte))
    # junta pedaços curtos sem nome (< 25 m) à rua vizinha, para a lista não virar ruído
    out = []
    for s in seq:
        if out and (s["m"] < 25 or out[-1]["m"] < 25) and "(sem nome" not in s["rua"] and "(sem nome" in out[-1]["rua"] and out[-1]["m"] < 25: out[-1] = dict(s, m=s["m"] + out[-1]["m"])
        elif out and s["m"] < 25 and out[-1]["rua"] != s["rua"] and "(sem nome" in s["rua"]: out[-1]["m"] += s["m"]
        elif out and out[-1]["rua"] == s["rua"]: out[-1]["m"] += s["m"]
        else: out.append(s)
    for s in out: s["m"] = round(s["m"])
    return out
res = dict(A=sequencia(A), B=sequencia(B), rede=sequencia(REDE))
res["B_primeiros_320m"] = sequencia(__import__("shapely.ops", fromlist=["substring"]).substring(B, 0, 320))
for k in ("A", "B", "B_primeiros_320m", "rede"):
    print(f"\n{k}: ", " → ".join(f"{s['rua']} ({s['m']} m)" for s in res[k]))
json.dump(res, open(SAI, "w"), ensure_ascii=False, indent=1)
