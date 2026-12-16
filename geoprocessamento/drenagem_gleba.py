"""Pré-dimensionamento da drenagem pluvial da gleba (nível de triagem): método racional, galerias em ruas longitudinais, Manning.
Uso: python drenagem_gleba.py _parc.pkl _mc.pkl SAIDA_SEM_EXTENSAO _land.npy _grade.json"""
import sys, json, pickle, math, pathlib
import numpy as np
from shapely.geometry import box, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
P = pickle.load(open(sys.argv[1], "rb")); M = pickle.load(open(sys.argv[2], "rb")); OUT = sys.argv[3]
G, APP, ruas, lotes, verde, sobras, res = (P[k] for k in ("G", "APP", "ruas", "lotes", "verde", "sobras", "res"))
theta, c0, eixo_u, eixo_v, passo_u, passo_v, LV = (P[k] for k in ("theta", "c0", "eixo_u", "eixo_v", "passo_u", "passo_v", "LV"))
_T = lambda g: affinity.affine_transform(g, [0, 1, 1, 0, 0, 0])          # troca u<->v
R0 = lambda g: affinity.rotate(g, -theta, origin=c0); Ri0 = lambda g: affinity.rotate(g, theta, origin=c0)
rio = P["rio"]
_A = np.load(sys.argv[4]); _gj = json.load(open(sys.argv[5])); _ox, _oy, _px = _gj["origem"][0], _gj["origem"][1], _gj["px"]
def cota(x, y):  # média 3x3 de células de 30 m (modelo de superfície): resolução limita o greide a nível de triagem
    c, r = int((x - _ox) / _px), int((_oy - y) / _px); return float(np.nanmean(_A[r - 1:r + 2, c - 1:c + 2]))
S_MAX = 0.04
_u0, _v0, _u1, _v1 = R0(G).bounds; _cu, _cv = (_u0 + _u1) / 2, (_v0 + _v1) / 2
def _zr(u, v): p = Ri0(Point(u, v)); return cota(p.x, p.y)
SWAP = abs(_zr(_cu, _v0 + 10) - _zr(_cu, _v1 - 10)) > abs(_zr(_u0 + 10, _cv) - _zr(_u1 - 10, _cv))   # galerias seguem o eixo de maior queda do terreno
if SWAP:
    R = lambda g: _T(R0(g)); Ri = lambda g: Ri0(_T(g)); eixo_u, eixo_v, passo_u, passo_v = eixo_v, eixo_u, passo_v, passo_u
else:
    R, Ri = R0, Ri0
# ---- parâmetros adotados (a substituir pelos oficiais) ----
TR = 10; TC0 = 10.0                                    # anos; minutos de entrada
# IDF oficial de Niterói (SGB/CPRM, 2013, estação Horto Florestal 02243236, válida para TR até 100 anos; 5 min a 1 h):
# i = {[(a·ln T + b)·ln(t + δ/60)] + c·ln T + d} / t   com i em mm/h, T em anos e t em horas
IDF = dict(a=6.5985, b=10.0027, c=14.5338, d=22.0042, delta=7)
CF = dict(lote=0.60, rua=0.90, verde=0.20, app=0.15, resto=0.30); N = 0.013; S_MIN = 0.005; COB_MIN = 1.00
DN_COM = [0.4, 0.5, 0.6, 0.8, 1.0, 1.2, 1.5]
def idf(t_min):
    t = t_min / 60.0; T = math.log(TR)
    return (((IDF['a'] * T + IDF['b']) * math.log(t + IDF['delta'] / 60.0)) + IDF['c'] * T + IDF['d']) / t
Gr = R(G); ux0, vy0, ux1, vy1 = Gr.bounds
# sentido do escoamento: para o lado do curso d'água (em coordenadas da grade)
rp = R(rio).centroid if not rio.is_empty else Point((ux0 + ux1) / 2, vy0)
sentido = 1 if rp.x > Gr.centroid.x else -1
layers = [(unary_union(lotes), "lote"), (ruas, "rua"), (verde, "verde"), (APP, "app"), (unary_union(sobras) if sobras else Point(0, 0).buffer(0), "resto")]
layers = [(R(g), k) for g, k in layers if not g.is_empty]
def area_C(poly):
    A = 0; AC = 0
    for g, k in layers:
        a = g.intersection(poly).area; A += a; AC += a * CF[k]
    return A, (AC / A if A > 0 else 0)
def manning_full(D, s): return (1 / N) * (math.pi * D ** 2 / 4) * (D / 4) ** (2 / 3) * math.sqrt(s)
def y_sobre_D(Q, D, s):
    lo, hi = 0.01, 1.0
    for _ in range(60):
        y = (lo + hi) / 2; th = 2 * math.acos(1 - 2 * y); A = D ** 2 / 8 * (th - math.sin(th)); Rh = D / 4 * (1 - math.sin(th) / th)
        q = (1 / N) * A * Rh ** (2 / 3) * math.sqrt(s)
        lo, hi = (y, hi) if q < Q else (lo, y)
    th = 2 * math.acos(1 - 2 * y); A = D ** 2 / 8 * (th - math.sin(th)); return y, Q / A
galerias = []; trechos = []
for gi, v0 in enumerate(eixo_v):
    faixa = box(ux0 - 20, v0 - passo_v / 2, ux1 + 20, v0 + passo_v / 2).intersection(Gr)
    if faixa.is_empty: continue
    eixo = LineString([(ux0 - 20, v0), (ux1 + 20, v0)]).intersection(Gr.buffer(0))
    if eixo.is_empty or eixo.length < 40: continue
    segs = [eixo] if eixo.geom_type == "LineString" else list(eixo.geoms)
    eixo = max(segs, key=lambda g: g.length)
    ua, ub = sorted([eixo.coords[0][0], eixo.coords[-1][0]])
    nos = [ua] + [u for u in sorted(eixo_u) if ua + 15 < u < ub - 15] + [ub]                   # PVs nas esquinas
    if sentido < 0: nos = nos[::-1]                                                                  # montante → jusante
    pa, pb = Ri(Point(nos[0], v0)).coords[0], Ri(Point(nos[-1], v0)).coords[0]
    z_a, z_b = cota(*pa), cota(*pb); Lg = abs(nos[-1] - nos[0]); s_terr = (z_a - z_b) / Lg
    s_gal = min(S_MAX, max(S_MIN, s_terr))
    tt = TC0; acc_t = 0.0; trs = []
    for k in range(len(nos) - 1):
        uA, uB = nos[k], nos[k + 1]; L = abs(uB - uA)
        # área contribuinte acumulada: tudo a montante da seção de jusante, dentro da faixa da galeria
        lim = (min(nos) - 5, uB) if sentido > 0 else (uB, max(nos) + 5)
        mont = faixa.intersection(box(lim[0] - 30, v0 - passo_v, lim[1] + (0 if sentido > 0 else 30), v0 + passo_v))
        if sentido > 0: mont = faixa.intersection(box(ux0 - 30, v0 - passo_v, uB, v0 + passo_v))
        else: mont = faixa.intersection(box(uB, v0 - passo_v, ux1 + 30, v0 + passo_v))
        A, Cc = area_C(mont); tc = TC0 + acc_t; i = idf(tc); Q = Cc * i * (A / 1e4) / 360.0
        s = s_gal
        D = next((d for d in DN_COM if manning_full(d, s) >= Q), None)
        if D is None: D = DN_COM[-1]
        yD, v = y_sobre_D(Q, D, s)
        vfull = manning_full(D, s) / (math.pi * D ** 2 / 4)
        trs.append(dict(galeria=gi + 1, id=f"G{gi+1}-T{k+1}", L=round(L, 1), A_ha=round(A / 1e4, 3), C=round(Cc, 2), tc_min=round(tc, 1), i_mmh=round(i, 1), Q_Ls=round(Q * 1000, 1), s_pct=s * 100, DN_mm=int(D * 1000), yD=round(yD, 2), v_ms=round(v, 2), vfull_ms=round(vfull, 2),
                        ok=bool(0.75 <= v <= 5.0 and yD <= 0.85), a=(uA, v0), b=(uB, v0)))
        acc_t += L / max(vfull, 0.75) / 60
    n_ = len(trs); desnivel = sum(t["L"] * t["s_pct"] / 100 for t in trs)
    galerias.append(dict(z_montante_m=round(z_a, 2), z_jusante_m=round(z_b, 2), s_terreno_pct=round(s_terr * 100, 2), s_adotada_pct=round(s_gal * 100, 2), prof_exutorio_m=round(COB_MIN + max(t['DN_mm'] for t in trs) / 1000 + max(0.0, desnivel - (z_a - z_b)), 2), id=f"G{gi+1}", L=round(sum(t["L"] for t in trs), 1), n_trechos=n_, desnivel_m=round(desnivel, 2), DN_max_mm=max(t["DN_mm"] for t in trs), exutorio=Ri(Point(nos[-1], v0)).coords[0]))
    trechos += trs
def to_xy(p): g = Ri(Point(*p)); return (round(g.x, 2), round(g.y, 2))
for t in trechos: t["a_xy"] = to_xy(t.pop("a")); t["b_xy"] = to_xy(t.pop("b"))
# bocas de lobo: uma a cada 50 m, nos dois lados, ao longo das ruas longitudinais e transversais (estimativa)
ext_ruas = sum(g["L"] for g in galerias) + len(eixo_u) * (vy1 - vy0) * 0.9
n_bl = int(math.ceil(ext_ruas / 50) * 2)
dn_len = {}
for t in trechos: dn_len[t["DN_mm"]] = round(dn_len.get(t["DN_mm"], 0) + t["L"], 1)
topo = res["topografia_triagem"]
exu = [g["exutorio"] for g in galerias]
out = dict(
    premissas=dict(TR_anos=TR, tc_entrada_min=TC0, idf="i = {[(6,5985·ln T + 10,0027)·ln(t + 7/60)] + 14,5338·ln T + 22,0042} / t  [mm/h; T em anos; t em horas; 5 min a 1 h]", idf_fonte="SGB/CPRM, Equações Intensidade-Duração-Frequência, Niterói/RJ, estação Horto Florestal (02243236), 2013", i_10min_mmh=round(idf(10), 1), coef_escoamento=CF, manning_n=N, declividade_minima_pct=S_MIN * 100, declividade_maxima_pct=S_MAX * 100, greide="declividade do terreno entre os extremos de cada galeria (modelo de 30 m), limitada entre mínima e máxima", cobertura_minima_m=COB_MIN, sentido=("+u (para o curso d'água)" if sentido > 0 else "-u (para o curso d'água)")),
    galerias=[{k: v for k, v in g.items() if k != "exutorio"} | dict(exutorio_xy=[round(g["exutorio"][0], 2), round(g["exutorio"][1], 2)]) for g in galerias],
    trechos=trechos, quantitativos=dict(extensao_total_m=round(sum(g["L"] for g in galerias), 1), por_DN_m=dn_len, pv_aprox=len(trechos) + len(galerias), bocas_de_lobo_aprox=n_bl),
    verificacao=dict(todos_atendem=all(t["ok"] for t in trechos), n_trechos=len(trechos), reprovados=[t["id"] for t in trechos if not t["ok"]], vazao_maxima_Ls=max(t["Q_Ls"] for t in trechos)),
    terreno=dict(topo, relevo_m=round(topo["cota_max_m"] - topo["cota_min_m"], 1)),
    profundidade_exutorio_m=round(max(g["prof_exutorio_m"] for g in galerias), 2))
json.dump(out, open(OUT + ".json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("quantitativos", "verificacao", "terreno", "profundidade_exutorio_m")}, ensure_ascii=False))
print([ (t["id"], t["L"], t["A_ha"], t["Q_Ls"], t["DN_mm"], t["v_ms"], t["yD"], t["ok"]) for t in trechos][:14])
pickle.dump(dict(galerias=galerias, trechos=trechos, out=out), open(OUT + "_dren.pkl", "wb"))
