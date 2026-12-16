"""Análise multicritério (MCDA) das rotas do coletor-tronco, seguindo o protocolo: estrutura (critérios x restrições), padronização
com direção explícita, pesos por AHP com razão de consistência, agregação linear ponderada por trecho, rota de menor custo composto,
e sensibilidade (um-por-vez ±20%, cenários e Monte Carlo com Dirichlet).
Uso: python multicriterio_coletor.py PASTA_COLETOR PASTA_BACIAS EDIFICACOES.pkl SAIDA_JSON SAIDA_PKL
Critérios (todos de CUSTO: menor é melhor), medidos por trecho de rua no sentido do fluxo (PV-01 -> ETE):
  ext   extensão (m)                                    proxy de custo de obra e de material
  app   metros dentro da faixa de APP de 30 m           licenciamento ambiental
  trav  travessias de curso d'água                      método não destrutivo / obra de arte
  traf  metros ponderados pela hierarquia viária        impacto no tráfego e recomposição do pavimento (secundária 3, terciária 2, local 1, serviço 0,5)
  sub   subida acumulada contra o fluxo (m)             vala mais funda ou elevatória
  baixa metros em cota <= 5 m (modelo de superfície)    proxy de lençol raso e alagamento (restinga)
  edif  edificações a até 12 m do eixo                   proxy de conflito e desapropriação
Restrição binária (não é fator): trechos dentro de lagoa ou mar ficam proibidos."""
import sys, json, pickle, pathlib, math, collections, warnings
warnings.filterwarnings("ignore")
import numpy as np, networkx as nx
from pyproj import Transformer
from shapely import wkb
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, transform
from shapely.strtree import STRtree
from scipy.ndimage import map_coordinates
from ahp_weights import ahp_weights
ENT, BAC, EDI, SJ, SP = map(pathlib.Path, sys.argv[1:6])
to_utm = Transformer.from_crs(4326, 31983, always_xy=True).transform; to_ll = Transformer.from_crs(31983, 4326, always_xy=True).transform
g = pickle.load(open(ENT / "geom.pkl", "rb")); A0, B0, rios, lagoas, app = g["A"], g["B"], g["rios"], g["lagoas"], g["app"]
CLASSES = {"secondary", "tertiary", "residential", "unclassified", "service", "living_street", "primary", "trunk"}
PESO_VIA = {"primary": 3, "trunk": 3, "secondary": 3, "tertiary": 2, "residential": 1, "unclassified": 1, "living_street": 0.5, "service": 0.5}
CRIT = ["ext", "app", "trav", "traf", "sub", "baixa", "edif"]
ROT = {"ext": "Extensão", "app": "Trecho em APP (30 m)", "trav": "Travessias de curso d'água", "traf": "Impacto no tráfego (m ponderados)", "sub": "Subida contra o fluxo", "baixa": "Trecho em cota baixa (≤ 5 m)", "edif": "Edificações a até 12 m do eixo"}
# --- relevo (Copernicus GLO-30 já reprojetado em _land.npy; água = 0 m)
gr = json.load(open(BAC / "_grade.json")); X0, Y1, PX = gr["origem"][0], gr["origem"][1], gr["px"]
Z = np.nan_to_num(np.load(BAC / "_land.npy"), nan=0.0)
def cota(x, y): return map_coordinates(Z, [[(Y1 - y) / PX - .5], [(x - X0) / PX - .5]], order=1, mode="nearest")[0]
# --- grafo (mesmas vias e regra do estudo A/B)
vias = []
for _, nome, cl, sub, geo in pickle.load(open(ENT / "vias_overture.pkl", "rb")):
    if sub != "road" or cl not in CLASSES: continue
    gm = transform(to_utm, wkb.loads(bytes(geo)))
    if gm.geom_type == "LineString": vias.append((nome, cl, gm))
key = lambda p: (round(p[0], 0), round(p[1], 0))
U = nx.Graph()
for nome, cl, gm in vias:
    a, b = key(gm.coords[0]), key(gm.coords[-1])
    if a == b: continue
    U.add_edge(a, b, geom=gm, nome=nome, cl=cl)
U = U.subgraph(max(nx.connected_components(U), key=len)).copy()
lag_u = unary_union(lagoas); rios_u = unary_union(rios)
arv = STRtree([wkb.loads(bytes(b)) if False else transform(to_utm, wkb.loads(bytes(b))) for _, b in pickle.load(open(EDI, "rb"))])
print("vias", len(vias), "arestas", U.number_of_edges(), "edificações", len(arv.geometries))
def passos(gm, d=10.0): n = max(2, int(gm.length // d) + 1); return [gm.interpolate(i * gm.length / (n - 1)) for i in range(n)]
for u, v, d in U.edges(data=True):
    gm = d["geom"]; L = gm.length; d["L"] = L
    d["app"] = gm.intersection(app).length
    d["trav"] = sum(1 for r in rios if gm.intersects(r))
    d["traf"] = L * PESO_VIA.get(d["cl"], 1)
    ps = passos(gm); zs = np.array([cota(p.x, p.y) for p in ps]); d["baixa"] = float((zs <= 5.0).mean() * L)
    d["edif"] = len(arv.query(gm.buffer(12), predicate="intersects"))
    d["zi"] = {key(gm.coords[0]): float(zs[0]), key(gm.coords[-1]): float(zs[-1])}
    d["proibido"] = gm.intersects(lag_u)
# --- grafo dirigido (sentido do fluxo) com a subida em cada sentido
D = nx.DiGraph()
for u, v, d in U.edges(data=True):
    for a, b in ((u, v), (v, u)):
        e = {k: d[k] for k in ("geom", "nome", "cl", "L", "app", "trav", "traf", "baixa", "edif", "proibido")}
        e["ext"] = d["L"]; e["sub"] = max(0.0, d["zi"][b] - d["zi"][a]); D.add_edge(a, b, **e)
pts = [p for ln in (A0.geoms if hasattr(A0, "geoms") else [A0]) for p in (ln.coords[0], ln.coords[-1])]
cnt = collections.Counter(key(p) for p in pts); ext = [k for k, v in cnt.items() if v == 1]; assert len(ext) == 2
ini = min(ext, key=lambda k: (k[0] - g["pv"][0]) ** 2 + (k[1] - g["pv"][1]) ** 2); fim = [k for k in ext if k != ini][0]
def caminho(wf): return nx.shortest_path(D, ini, fim, weight=wf)
def soma(p, c): return sum(D[u][v][c] for u, v in zip(p[:-1], p[1:]))
def metricas(p):
    ln = unary_union([D[u][v]["geom"] for u, v in zip(p[:-1], p[1:])]); m = {c: soma(p, c) for c in CRIT}
    m["trav_unicas"] = sum(1 for r in rios if ln.intersects(r)); ei = ln.intersection(app); m["n_int"] = len(ei.geoms) if hasattr(ei, "geoms") else (0 if ei.is_empty else 1)
    m["geom"] = ln; m["nos"] = p; return m
def peso_unico(c): return lambda u, v, d: d[c] + 1e-3 * d["ext"] + (1e9 if d["proibido"] else 0)
pA = caminho(lambda u, v, d: d["ext"] if not d["proibido"] else 1e9); refA = metricas(pA)
print("A reproduz o estudo:", round(refA["ext"]), round(refA["app"]))
# padronização por tabela de payoff: ideal = melhor valor de cada critério (rota que o otimiza sozinho); anti-ideal = pior valor entre essas rotas
payoff = {c: metricas(caminho(peso_unico(c))) for c in CRIT}
IDEAL = {c: min(payoff[k][c] for k in CRIT) for c in CRIT}; NADIR = {c: max(payoff[k][c] for k in CRIT) for c in CRIT}
S = {c: max(NADIR[c] - IDEAL[c], 1e-6) for c in CRIT}
print("ideal:", {c: round(IDEAL[c], 1) for c in CRIT}); print("anti-ideal:", {c: round(NADIR[c], 1) for c in CRIT})
for u, v, d in D.edges(data=True): d["cv"] = np.array([d[c] / S[c] for c in CRIT]); d["bad"] = 1e9 if d["proibido"] else 0.0
def rota(w): w = np.asarray(w, float); return caminho(lambda u, v, d: float(d["cv"] @ w) + d["bad"] + 1e-9)
# --- pesos: AHP (julgamentos meus, a validar com especialista)
J = {("ext","app"):1/2,("ext","trav"):1,("ext","traf"):3,("ext","sub"):1,("ext","baixa"):2,("ext","edif"):2,("app","trav"):2,("app","traf"):5,("app","sub"):2,("app","baixa"):3,("app","edif"):3,
     ("trav","traf"):3,("trav","sub"):1,("trav","baixa"):2,("trav","edif"):2,("traf","sub"):1/3,("traf","baixa"):1/2,("traf","edif"):1/2,("sub","baixa"):2,("sub","edif"):2,("baixa","edif"):1}
M = np.ones((7, 7))
for (a, b), v in J.items(): i, j = CRIT.index(a), CRIT.index(b); M[i, j] = v; M[j, i] = 1 / v
W, CR = ahp_weights(M); print("AHP pesos", dict(zip(CRIT, np.round(W, 3))), "CR", round(float(CR), 3)); assert CR < 0.10
CEN = {"Menor caminho": dict(ext=1.0), "Ambiental": dict(app=.45, trav=.25, ext=.15, sub=.05, baixa=.04, edif=.03, traf=.03),
       "Obra e operação": dict(sub=.22, traf=.2, baixa=.2, edif=.2, ext=.1, app=.04, trav=.04), "Equilibrado (AHP)": dict(zip(CRIT, map(float, W)))}
vec = lambda d: np.array([d.get(c, 0.0) for c in CRIT]); res_c = {}
chave = lambda p: tuple(sorted({tuple(sorted((u, v))) for u, v in zip(p[:-1], p[1:])}))
for nm, d in CEN.items(): p = rota(vec(d)); res_c[nm] = p
pB = caminho(lambda u, v, d: d["ext"] + 12 * d["app"] + (1e9 if d["proibido"] else 0)); mB = metricas(pB)
print("B reproduz o estudo:", round(mB["ext"]), round(mB["app"]), "diferença de traçado (m):", round(mB["geom"].symmetric_difference(B0).length, 1))
# --- sensibilidade: um-por-vez ±20% e Monte Carlo (Dirichlet em torno do AHP)
base = rota(W); kb = chave(base); oat = []
for i, c in enumerate(CRIT):
    for f in (0.8, 1.2):
        w = W.copy(); w[i] *= f; w /= w.sum(); p = rota(w); oat.append(dict(criterio=c, fator=f, igual_base=chave(p) == kb, mudou_m=round(unary_union([D[u][v]["geom"] for u, v in zip(p[:-1], p[1:])]).symmetric_difference(metricas(base)["geom"]).length)))
rng = np.random.default_rng(42); N = 1000; kappa = 40.0; freq = collections.Counter(); uso = collections.Counter(); rotas = {}
for _ in range(N):
    w = rng.dirichlet(W * kappa); p = rota(w); k = chave(p); freq[k] += 1; rotas.setdefault(k, p)
    for e in k: uso[e] += 1
ord_ = freq.most_common(); print("rotas distintas no Monte Carlo:", len(freq), [round(100 * v / N, 1) for _, v in ord_[:5]])
mC = metricas(base)
def ficha(nm, m):
    idx = sum(W[i] * (m[c] - IDEAL[c]) / S[c] for i, c in enumerate(CRIT))
    return dict(nome=nm, **{c: round(m[c], 1) for c in CRIT}, trav_unicas=m["trav_unicas"], n_int=m["n_int"], indice=round(float(idx), 3), pct_app=round(100 * m["app"] / m["ext"]))
fichas = [ficha("A · menor caminho", refA), ficha("B · evita a APP", mB), ficha("C · multicritério (AHP)", mC)]
ped = [dict(freq_pct=round(100 * v / N, 1), **ficha("rota", metricas(rotas[k]))) for k, v in ord_[:6]]
cenarios = {nm: ficha(nm, metricas(p)) | dict(igual_a_C=chave(p) == kb) for nm, p in res_c.items()}
iguais = {nm: sum(1 for k in freq for _ in range(freq[k]) if False) for nm in []}
ped_nd = []  # Pareto entre as rotas distintas do Monte Carlo + A + B
cand = [("A", refA), ("B", mB)] + [(f"MC{i+1}", metricas(rotas[k])) for i, (k, _) in enumerate(ord_[:12])]
for nm, m in cand:
    dom = any(all(o[c] <= m[c] + 1e-9 for c in CRIT) and any(o[c] < m[c] - 1e-9 for c in CRIT) for n2, o in cand if n2 != nm)
    if not dom: ped_nd.append(nm)
out = dict(criterios={c: ROT[c] for c in CRIT}, padronizacao=dict(ideal={c: round(IDEAL[c], 2) for c in CRIT}, anti_ideal={c: round(NADIR[c], 2) for c in CRIT}, regra="linear entre ideal (0) e anti-ideal (1), do quadro de payoff: cada critério otimizado sozinho"), ahp=dict(matriz=M.round(3).tolist(), pesos=dict(zip(CRIT, map(lambda x: round(float(x), 3), W))), CR=round(float(CR), 3),
           nota="Julgamentos propostos pela autora, sem especialista; validar com projetista ou órgão ambiental."),
           rotas=fichas, cenarios=cenarios, oat=oat, monte_carlo=dict(n=N, kappa=kappa, rotas_distintas=len(freq), mais_frequentes=ped, freq_rota_C_pct=round(100 * freq[kb] / N, 1)), nao_dominadas=ped_nd,
           rota_C_igual_a_B=bool(chave(base) == chave(pB)), rota_C_geojson=json.loads(json.dumps(transform(to_ll, mC["geom"]).__geo_interface__)), ruas_C=[])
nm_prev = None
for u, v in zip(base[:-1], base[1:]):
    d = D[u][v]; nm = d["nome"] or "(sem nome)"
    if out["ruas_C"] and out["ruas_C"][-1]["rua"] == nm: out["ruas_C"][-1]["m"] += round(d["L"])
    else: out["ruas_C"].append(dict(rua=nm, m=round(d["L"])))
json.dump(out, open(SJ, "w"), ensure_ascii=False, indent=1)
pickle.dump(dict(A=refA["geom"], B=mB["geom"], C=mC["geom"], uso=uso, N=N, D=D, W=W, S=S, CRIT=CRIT, vias=vias, app=app, rios=rios, lagoas=lagoas, mar=g["mar"], pv=g["pv"], ete=g["ete"], mc_rotas=[(rotas[k], round(100 * v / N, 1)) for k, v in ord_[:6]]), open(SP, "wb"))
for f in fichas: print(f)
print("C == B?", out["rota_C_igual_a_B"], "| freq C no MC", out["monte_carlo"]["freq_rota_C_pct"], "%"); print("cenários:", {k: (v["ext"], v["app"], v["indice"], v["igual_a_C"]) for k, v in cenarios.items()}); print("OAT mudaram:", [o for o in oat if not o["igual_base"]]); print("não dominadas:", ped_nd)
