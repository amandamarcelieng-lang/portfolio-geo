"""Sensibilidade da comparação A x B à largura da faixa de APP/FMP.
Cenários (base legal: Código Florestal, Decreto Estadual 42.356/2010 e Lei 14.285/2021; ver relatório):
  30 m = Código Florestal | 15 m = mínimo da FMP em área urbana consolidada (Decreto 42.356, art. 4º §1º) | 1,5 m = faixa non aedificandi de curso de pequeno porte.
A lagoa mantém 30 m em todos os cenários (não há flexibilização igual para ela neste exercício).
Uso: python sensibilidade_app.py PASTA_COLETOR SAIDA.json"""
import sys, json, pickle, pathlib, collections, networkx as nx
from shapely.ops import unary_union
from shapely.geometry import Polygon, Point
ENT, SAI = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
g = pickle.load(open(ENT / "geom.pkl", "rb")); LARG = 6.0
rios, lagoas, vias, A0, B0 = g["rios"], g["lagoas"], g["vias"], g["A"], g["B"]
key = lambda p: (round(p[0], 0), round(p[1], 0))
def pontas(geom):
    c = collections.Counter()
    for l in (geom.geoms if hasattr(geom, "geoms") else [geom]): c[key(l.coords[0])] += 1; c[key(l.coords[-1])] += 1
    return [k for k, v in c.items() if v == 1]
ext = pontas(A0); assert len(ext) == 2, ext
lag_u = unary_union(lagoas)
def cenario(w):
    app = unary_union([unary_union([r.buffer(w) for r in rios]), unary_union([l.buffer(30).difference(l) for l in lagoas])]).difference(lag_u)
    G = nx.Graph()
    for geom in vias:
        a, b = key(geom.coords[0]), key(geom.coords[-1])
        if a == b: continue
        G.add_edge(a, b, geom=geom, L=geom.length, Lapp=geom.intersection(app).length)
    G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    def medir(linha):
        L = linha.length; La = linha.intersection(app).length; ei = linha.intersection(app)
        return dict(L=round(L), Lapp=round(La), pct_app=round(100 * La / L), n_int=(len(ei.geoms) if hasattr(ei, "geoms") else (0 if ei.is_empty else 1)), area_ha=round(La * LARG / 1e4, 2))
    def rota(peso):
        p = nx.shortest_path(G, ext[0], ext[1], weight=peso); return unary_union([G[u][v]["geom"] for u, v in zip(p[:-1], p[1:])])
    A = rota(lambda u, v, d: d["L"]); B = rota(lambda u, v, d: d["L"] + 12 * d["Lapp"])
    return dict(faixa_m=w, A=medir(A), B_original=medir(B0), B_reotimizada=medir(B), B_muda=bool(B.symmetric_difference(B0).length > 1))
res = [cenario(w) for w in (30.0, 15.0, 1.5)]
for r in res: print(r)
json.dump(dict(cenarios=res, nota="A lagoa mantém 30 m. Cruzamentos de curso d'água independem da largura (5 na B e 9 na A, ver resultados.json)."), open(SAI, "w"), ensure_ascii=False, indent=1)
