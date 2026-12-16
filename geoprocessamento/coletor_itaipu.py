"""Estudo de alternativa locacional (demanda fictícia de portfólio):
coletor-tronco de esgoto da Estr. Francisco da Cruz Nunes até a ETE Itaipu, em Niterói.

Dados reais: ruas do Overture Maps (AWS, licença ODbL), hidrografia e lagoas do Mapa 6 do
Plano Diretor de Niterói (2019). Os dois pontos extremos (PV-01 e ETE) são ASSUMIDOS para o exercício.
Alt. A: menor caminho pelas ruas. Alt. B: menor caminho que evita a faixa de APP.
APP (premissa): 30 m em cada margem dos cursos d'água do mapa e 30 m ao redor das lagoas
(zona urbana, Lei 12.651/2012 art. 4º; confira a lei municipal e a Lei 14.285/2021 antes de uso real).
Uso:  python coletor_itaipu.py SAIDA_DIR
"""
import sys, json, pickle, pathlib, heapq, math
import numpy as np
import networkx as nx
from pyproj import Transformer
from shapely import wkb
from shapely.geometry import LineString, Point, Polygon, MultiLineString, shape
import warnings; warnings.filterwarnings('ignore')
from shapely.ops import unary_union, transform, linemerge

RAIZ = pathlib.Path(__file__).resolve().parent
SAIDA = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
BBOX = (-43.075, -22.972, -43.015, -22.930)  # oeste, sul, leste, norte
PV01 = (-22.94060, -43.05618)    # assumido
ETE = (-22.96089, -43.03190)     # assumido
FAIXA_APP = 30.0
LARG_OBRA = 6.0                  # faixa de obra assumida (m), só para estimar área
CLASSES = {"secondary", "tertiary", "residential", "unclassified", "service", "living_street", "primary", "trunk"}
to_utm = Transformer.from_crs(4326, 31983, always_xy=True).transform
to_ll = Transformer.from_crs(31983, 4326, always_xy=True).transform

def baixar_vias():
    cache = SAIDA / "vias_overture.pkl"
    if cache.exists():
        return pickle.load(open(cache, "rb"))
    import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2")
    d = ds.dataset("overturemaps-us-west-2/release/2026-11-18.0/theme=transportation/type=segment/", filesystem=s3, format="parquet")
    f = (pc.field("bbox", "xmin") > BBOX[0]) & (pc.field("bbox", "xmax") < BBOX[2]) & (pc.field("bbox", "ymin") > BBOX[1]) & (pc.field("bbox", "ymax") < BBOX[3])
    tb = d.to_table(columns=["id", "names", "class", "subtype", "geometry"], filter=f)
    rows = [(r["id"], (r["names"] or {}).get("primary"), r["class"], r["subtype"], r["geometry"]) for r in tb.to_pylist()]
    pickle.dump(rows, open(cache, "wb")); return rows

def baixar_agua():
    cache = SAIDA / "agua_overture.pkl"
    if cache.exists():
        return pickle.load(open(cache, "rb"))
    import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2")
    d = ds.dataset("overturemaps-us-west-2/release/2026-11-18.0/theme=base/type=water/", filesystem=s3, format="parquet")
    f = (pc.field("bbox", "xmin") > BBOX[0] - .02) & (pc.field("bbox", "xmax") < BBOX[2] + .02) & (pc.field("bbox", "ymin") > BBOX[1] - .02) & (pc.field("bbox", "ymax") < BBOX[3] + .02)
    tb = d.to_table(columns=["id", "names", "subtype", "class", "geometry"], filter=f)
    rows = [(r["id"], (r["names"] or {}).get("primary"), r["subtype"], r["class"], r["geometry"]) for r in tb.to_pylist()]
    pickle.dump(rows, open(cache, "wb")); return rows

def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    vias = []
    for i, nome, cl, sub, g in baixar_vias():
        if sub != "road" or cl not in CLASSES: continue
        geom = transform(to_utm, wkb.loads(bytes(g)))
        if geom.geom_type == "LineString": vias.append((nome, cl, geom))
    # hidrografia e lagoas
    hid = json.load(open(RAIZ / "dados/hidrografia_niteroi_31983.geojson"))
    caixa = Polygon([to_utm(BBOX[0], BBOX[1]), to_utm(BBOX[2], BBOX[1]), to_utm(BBOX[2], BBOX[3]), to_utm(BBOX[0], BBOX[3])]).buffer(1500)
    rios = [shape(f["geometry"]) for f in hid["features"]]
    rios = [r for r in rios if r.intersects(caixa)]
    ctx = json.load(open(RAIZ / "dados/contexto_mar_e_vizinhos.json"))
    aneis = [Polygon(a) for a in ctx["mar"] if len(a) >= 4]
    aneis = [a.buffer(0) for a in aneis if a.is_valid or True]
    # lagoas e canais nomeados vêm do Overture (a lagoa de Itaipu e o Canal do Camboatá não estão no Mapa 6)
    lagoas, canais = [], []
    for _, nome, sub, cl, g in baixar_agua():
        geom = transform(to_utm, wkb.loads(bytes(g)))
        if cl == "lagoon" and geom.geom_type == "Polygon": lagoas.append(geom)
        elif nome and "Camboat" in nome and geom.geom_type == "LineString": canais.append(geom)
    rios = rios + canais
    app_rios = unary_union([r.buffer(FAIXA_APP) for r in rios])
    app_lagoas = unary_union([l.buffer(FAIXA_APP).difference(l) for l in lagoas]) if lagoas else Polygon()
    app = unary_union([app_rios, app_lagoas])
    if lagoas: app = app.difference(unary_union(lagoas))  # APP só em terra
    # grafo
    G = nx.Graph(); key = lambda p: (round(p[0], 0), round(p[1], 0))
    for nome, cl, g in vias:
        a, b = key(g.coords[0]), key(g.coords[-1])
        if a == b: continue
        L = g.length; Lapp = g.intersection(app).length
        G.add_edge(a, b, geom=g, nome=nome, cl=cl, L=L, Lapp=Lapp)
    maior = max(nx.connected_components(G), key=len); G = G.subgraph(maior).copy()
    nos = np.array(list(G.nodes))
    def nearest(lat, lon, rua=None):
        x, y = to_utm(lon, lat)
        cand = nos
        if rua:  # só nós de trechos com esse nome
            ns = {n for u, v, d in G.edges(data=True) if d["nome"] and rua in d["nome"] for n in (u, v)}
            if ns: cand = np.array(list(ns))
        i = np.argmin((cand[:, 0] - x) ** 2 + (cand[:, 1] - y) ** 2)
        return tuple(cand[i]), math.hypot(cand[i][0] - x, cand[i][1] - y)
    nA, dA = nearest(*PV01, rua="Francisco da Cruz Nunes"); nB, dB = nearest(*ETE)
    def rota(peso):
        p = nx.shortest_path(G, nA, nB, weight=peso)
        trechos = [G[u][v] for u, v in zip(p[:-1], p[1:])]
        linha = unary_union([t["geom"] for t in trechos]); 
        L = sum(t["L"] for t in trechos); La = sum(t["Lapp"] for t in trechos)
        cruz_rio = sum(1 for r in rios if r.intersects(linha))
        # trechos em APP contínuos (interferências)
        em_app = linha.intersection(app)
        n_int = len(em_app.geoms) if hasattr(em_app, "geoms") else (0 if em_app.is_empty else 1)
        nomes = []
        for t in trechos:
            if t["nome"] and (not nomes or nomes[-1] != t["nome"]): nomes.append(t["nome"])
        return dict(L=L, Lapp=La, n_int=n_int, cruz=cruz_rio, area_ha=La * LARG_OBRA / 1e4, geom=linha, nomes=nomes, n_trechos=len(trechos))
    A = rota(lambda u, v, d: d["L"])
    B = rota(lambda u, v, d: d["L"] + 12 * d["Lapp"])
    out = {"canais_nomeados": len(canais), "pv01_encaixe_m": round(dA, 1), "ete_encaixe_m": round(dB, 1), "faixa_app_m": FAIXA_APP, "largura_obra_m": LARG_OBRA,
           "n_vias": len(vias), "n_lagoas": len(lagoas), "n_rios": len(rios)}
    for nome, r in (("A", A), ("B", B)):
        out[nome] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k != "geom"}
        out[nome]["geojson_ll"] = json.loads(json.dumps(transform(to_ll, r["geom"]).__geo_interface__))
    out["mesmo_tracado"] = A["geom"].symmetric_difference(B["geom"]).length < 1
    pickle.dump(dict(canais=canais, mar=[Polygon(a) for a in ctx["mar"] if len(a) >= 4], A=A["geom"], B=B["geom"], app=app, rios=rios, lagoas=lagoas, vias=[g for _, _, g in vias], pv=to_utm(PV01[1], PV01[0]), ete=to_utm(ETE[1], ETE[0])), open(SAIDA / "geom.pkl", "wb"))
    json.dump(out, open(SAIDA / "resultados.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("A", "B")}, ensure_ascii=False))
    for n in "AB": print(n, {k: v for k, v in out[n].items() if k != "geojson_ll"})
    print("mesmo traçado:", out["mesmo_tracado"])
main()
