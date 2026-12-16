"""Pré-projeto de parcelamento de uma gleba hipotética (nível de triagem): poligonal, memorial, APP, arruamento, lotes, quadro de áreas, DXF e prancha A3.
Uso: python parcelamento_gleba.py MC.pkl EDIFICACOES.pkl PASTA_SAIDA _land.npy _grade.json   (MC.pkl: saída de multicriterio_coletor.py; usa rios, vias, lagoas)"""
import sys, json, pickle, math, pathlib
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, ezdxf
from matplotlib.patches import Rectangle
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
from shapely import affinity, wkb
M = pickle.load(open(sys.argv[1], "rb")); B = pickle.load(open(sys.argv[2], "rb")); OUT = pathlib.Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
AZ, TEAL, ROSA, AMBAR, CINZA, INK = "#0a84ff", "#0f9a6b", "#e0245e", "#ff9f0a", "#c9d1da", "#33424f"
# ---------- 1. poligonal (coordenadas UTM 23S, SIRGAS 2000, arredondadas ao centímetro) ----------
_V0 = [(699870.00, 7460640.00), (700040.00, 7460676.00), (700150.00, 7460700.00), (700185.00, 7460860.00), (700090.00, 7460930.00), (699930.00, 7460915.00), (699860.00, 7460800.00)]
_c0 = Polygon(_V0).centroid; CENTRO = (701880.0, 7458130.0)   # terreno livre mais alto (cota média ~12,8 m, declividade ~3,5 %, via a ~26 m e rio a ~26 m no modelo de 30 m); a antiga várzea (cota 0,5-3 m) foi descartada: galerias abaixo do nível do mar
V = [(round(CENTRO[0] + 0.8 * (x - _c0.x), 2), round(CENTRO[1] + 0.8 * (y - _c0.y), 2)) for x, y in _V0]
G = Polygon(V)
rios = M["rios"]; vias = [v[2] if isinstance(v, tuple) else v for v in M["vias"]]; lag = unary_union(M["lagoas"])
edif = [wkb.loads(t[1]) for t in B]
assert G.is_valid and not G.intersects(lag) and not any(e.intersects(G) for e in edif if e.distance(G) < 1), "gleba invade lagoa/edificação"
assert not any(v.intersects(G) for v in vias), "via cruza a gleba"
def dms(a):
    d = int(a); m = int((a - d) * 60); s = round(((a - d) * 60 - m) * 60)
    if s == 60: s, m = 0, m + 1
    if m == 60: m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""
lados = []
for i in range(len(V)):
    (x0, y0), (x1, y1) = V[i], V[(i + 1) % len(V)]
    az = math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360; L = math.hypot(x1 - x0, y1 - y0)
    lados.append(dict(de=f"V{i+1}", ate=f"V{(i+1)%len(V)+1}", az=az, az_dms=dms(az), L=round(L, 2)))
shoelace = abs(sum(V[i][0] * V[(i + 1) % len(V)][1] - V[(i + 1) % len(V)][0] * V[i][1] for i in range(len(V)))) / 2
assert abs(shoelace - G.area) < 0.01
perim = sum(l["L"] for l in lados)
import json as _j
_A = np.load(sys.argv[4]); _g = _j.load(open(sys.argv[5])); _ox, _oy, _px = _g["origem"][0], _g["origem"][1], _g["px"]
_gy, _gx = np.gradient(_A, _px); _sl = np.hypot(_gx, _gy) * 100
_c0_, _c1_ = int((G.bounds[0] - _ox) / _px), int((G.bounds[2] - _ox) / _px) + 1; _r0_, _r1_ = int((_oy - G.bounds[3]) / _px), int((_oy - G.bounds[1]) / _px) + 1
_z = _A[_r0_:_r1_, _c0_:_c1_]; _s = _sl[_r0_:_r1_, _c0_:_c1_]
TOPO = dict(fonte="Copernicus GLO-30 (modelo de superfície, 30 m)", declividade_media_pct=round(float(np.nanmean(_s)), 1), cota_min_m=round(float(np.nanmin(_z)), 1), cota_max_m=round(float(np.nanmax(_z)), 1), celulas=int(_z.size))
assert TOPO["declividade_media_pct"] < 8, "gleba em encosta"
# ---------- 2. APP (triagem: 30 m do eixo dos cursos d'água) e restrições ----------
rio = unary_union([r for r in rios if r.distance(G) < 200])
def app_scn(w): return G.intersection(rio.buffer(w))
APP = app_scn(30); APP15 = app_scn(15)
util = G.difference(APP)
# ---------- 3. arruamento e lotes em grade girada ----------
mrr = G.minimum_rotated_rectangle; cs = list(mrr.exterior.coords)
e1 = math.hypot(cs[1][0] - cs[0][0], cs[1][1] - cs[0][1]); e2 = math.hypot(cs[2][0] - cs[1][0], cs[2][1] - cs[1][1])
(a, b) = ((cs[0], cs[1]) if e1 >= e2 else (cs[1], cs[2]))
theta = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
c0 = mrr.centroid.coords[0]
R = lambda g: affinity.rotate(g, -theta, origin=c0)          # para o referencial da grade
Ri = lambda g: affinity.rotate(g, theta, origin=c0)          # de volta
Gr = R(G); ux0, vy0, ux1, vy1 = Gr.bounds
LV, PROF, FRENTE, QLEN = 12.0, 25.0, 10.0, 100.0           # largura da via, profundidade do lote, testada, comprimento da quadra
passo_v = 2 * PROF + LV; passo_u = QLEN + LV
vias_r = []; eixo_v = []; eixo_u = []
v = vy0 + 12
while v < vy1:                                               # ruas longitudinais
    vias_r.append(box(ux0 - 5, v - LV / 2, ux1 + 5, v + LV / 2)); eixo_v.append(v); v += passo_v
u = ux0 + 18
while u < ux1:                                               # ruas transversais
    vias_r.append(box(u - LV / 2, vy0 - 5, u + LV / 2, vy1 + 5)); eixo_u.append(u); u += passo_u
ruas = Ri(unary_union(vias_r)).intersection(G).difference(APP)
ruas = unary_union([g for g in (ruas.geoms if hasattr(ruas, "geoms") else [ruas]) if g.geom_type == "Polygon" and g.area > 150])
quad = util.difference(ruas)
quad = [g for g in (quad.geoms if hasattr(quad, "geoms") else [quad]) if g.geom_type == "Polygon" and g.area > 100]
lotes, sobras = [], []
for q in quad:
    qr = R(q); qx0, qy0, qx1, qy1 = qr.bounds; ym = None
    # linha de fundo: meio da quadra em v (lotes costas com costas)
    k = 0
    for gy0 in np.arange(vy0 - 1, vy1 + 1, passo_v):
        pass
    x = qx0
    strips = []
    while x < qx1:
        strips.append(box(x, qy0 - 1, x + FRENTE, qy1 + 1)); x += FRENTE
    # cortar em duas fiadas por quadra de largura (v) da grade
    for s in strips:
        piece = qr.intersection(s)
        for part in (piece.geoms if hasattr(piece, "geoms") else [piece]):
            if part.geom_type != "Polygon" or part.is_empty: continue
            px0, py0, px1, py1 = part.bounds
            # separar por fiada: cada fiada tem no máximo PROF de profundidade
            ymid = (py0 + py1) / 2
            if (py1 - py0) > PROF * 1.45:
                for h in (box(px0 - 1, py0 - 1, px1 + 1, ymid), box(px0 - 1, ymid, px1 + 1, py1 + 1)):
                    sub = part.intersection(h)
                    (lotes if sub.geom_type == "Polygon" and sub.area >= 125 and sub.area / sub.minimum_rotated_rectangle.area > .6 and min(sub.bounds[2] - sub.bounds[0], sub.bounds[3] - sub.bounds[1]) >= 5 else sobras).append(sub)
            else:
                (lotes if part.area >= 125 and part.area / part.minimum_rotated_rectangle.area > .6 and min(px1 - px0, py1 - py0) >= 5 else sobras).append(part)
lotes = [Ri(l) for l in lotes if l.geom_type == "Polygon"]
sobras = [Ri(s) for s in sobras if not s.is_empty]
# reserva de área verde/lazer: a quadra mais próxima do rio com cerca de 3.000 a 5.000 m²
qid = lambda l: next((i for i, q in enumerate(quad) if q.buffer(.5).contains(l.representative_point())), -1)
ids = [qid(l) for l in lotes]
cand = sorted({i for i in ids if i >= 0}, key=lambda i: (abs(quad[i].area - 4000) > 1800, quad[i].distance(rio)))
verde_q = cand[0]; verde = unary_union([l for l, i in zip(lotes, ids) if i == verde_q] + [s for s in sobras if qid(s) == verde_q] + [quad[verde_q]]).buffer(0)
verde = quad[verde_q]
lotes = [l for l, i in zip(lotes, ids) if i != verde_q]; sobras = [s for s in sobras if qid(s) != verde_q]
# ordena os lotes por quadra e posição
lotes.sort(key=lambda g: (round(g.centroid.y / 60), g.centroid.x)); 
areas_lotes = [l.area for l in lotes]
a_gleba = G.area; a_vias = ruas.area; a_lotes = sum(areas_lotes); a_app = APP.area; a_verde = verde.area
a_rest = a_gleba - a_vias - a_lotes - a_app - a_verde
pub = a_vias + a_verde + max(a_rest, 0)
res = dict(
    gleba=dict(vertices=[dict(id=f"V{i+1}", E=x, N=y) for i, (x, y) in enumerate(V)], lados=lados, area_m2=round(a_gleba, 2), area_ha=round(a_gleba / 1e4, 4), perimetro_m=round(perim, 2)),
    app=dict(faixa_m=30, area_m2=round(a_app, 1), pct=round(100 * a_app / a_gleba, 1), faixa15_area_m2=round(APP15.area, 1), faixa15_pct=round(100 * APP15.area / a_gleba, 1)),
    arruamento=dict(largura_via_m=LV, extensao_eixo_m=round(a_vias / LV)),
    lotes=dict(n=len(lotes), area_media_m2=round(float(np.mean(areas_lotes)), 1), area_min_m2=round(min(areas_lotes), 1), area_max_m2=round(max(areas_lotes), 1), testada_m=FRENTE, profundidade_m=PROF),
    quadro_areas=dict(verde_m2=round(a_verde, 1), verde_pct=round(100 * a_verde / a_gleba, 1), vias_m2=round(a_vias, 1), lotes_m2=round(a_lotes, 1), app_m2=round(a_app, 1), remanescente_m2=round(a_rest, 1),
                      vias_pct=round(100 * a_vias / a_gleba, 1), lotes_pct=round(100 * a_lotes / a_gleba, 1), app_pct=round(100 * a_app / a_gleba, 1), remanescente_pct=round(100 * a_rest / a_gleba, 1), publicas_pct=round(100 * pub / a_gleba, 1)),
    topografia_triagem=TOPO, angulo_grade_deg=round(theta, 1), distancia_via_existente_m=round(min(v.distance(G) for v in vias), 1), distancia_rio_m=round(rio.distance(G), 1))
json.dump(res, open(OUT / "parcelamento-gleba.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: res[k] for k in ("app", "lotes", "quadro_areas", "arruamento")}, ensure_ascii=False))
pickle.dump(dict(theta=theta, c0=c0, eixo_u=eixo_u, eixo_v=eixo_v, passo_u=passo_u, passo_v=passo_v, LV=LV, verde=verde, G=G, APP=APP, APP15=APP15, ruas=ruas, lotes=lotes, sobras=sobras, V=V, lados=lados, rio=rio, res=res), open(OUT / "_parc.pkl", "wb"))
