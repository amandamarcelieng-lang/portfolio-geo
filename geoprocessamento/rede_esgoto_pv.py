"""Rede coletora demonstrativa (PV-01 a PV-05) sobre a rota real da Alternativa B do estudo do coletor.
Entradas: geom.pkl e resultados.json gerados por coletor_itaipu.py. Cotas do terreno: AWS Terrain Tiles (SRTM 30 m).
Saídas: rede-esgoto-pv01-pv05.dxf, rede-esgoto-pv01-pv05.json, prancha A3 (PDF e PNG).
Projeto DEMONSTRATIVO: sem responsabilidade técnica; cotas de terreno aproximadas.
Uso: python rede_esgoto_pv.py PASTA_DO_ESTUDO PASTA_SAIDA"""
import sys, io, json, math, pickle, pathlib, urllib.request, warnings
warnings.filterwarnings("ignore")
import numpy as np
from PIL import Image
from pyproj import Transformer
from shapely.ops import linemerge, substring
from shapely.geometry import Point, LineString
ENT = pathlib.Path(sys.argv[1]); SAI = pathlib.Path(sys.argv[2]); SAI.mkdir(parents=True, exist_ok=True)
to_ll = Transformer.from_crs(31983, 4326, always_xy=True).transform
Z = 15; DN = 0.20; LARG = 0.80; LASTRO = 0.15; PROF_MIN = 1.20; H0 = 1.50; I_MIN = 0.005; N_PV = 5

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

G = pickle.load(open(ENT / "geom.pkl", "rb"))
B = G["B"]; B = linemerge(B) if B.geom_type == "MultiLineString" else B
if Point(G["pv"]).distance(Point(B.coords[0])) > Point(G["pv"]).distance(Point(B.coords[-1])): B = LineString(list(B.coords)[::-1])
# PVs: em mudanças de direção (> 25°) ou, no máximo, a cada 90 m
pts = list(B.coords); acum = [0.0]
for a, b in zip(pts[:-1], pts[1:]): acum.append(acum[-1] + math.dist(a, b))
def deflex(i):
    a, b, c = pts[i - 1], pts[i], pts[i + 1]
    v1 = (b[0] - a[0], b[1] - a[1]); v2 = (c[0] - b[0], c[1] - b[1])
    return abs(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])))
est = [0.0]
while len(est) < N_PV:
    s0 = est[-1]; cand = [acum[i] for i in range(1, len(pts) - 1) if 35 <= acum[i] - s0 <= 90 and deflex(i) > 25]
    est.append(cand[0] if cand else s0 + 80)
pvs = [B.interpolate(s) for s in est]
# tubulação segue o eixo da rua entre PVs
trechos = [substring(B, a, b) for a, b in zip(est[:-1], est[1:])]
Ltr = [t.length for t in trechos]
# terreno: amostra a cada 5 m, média móvel de 60 m (SRTM 30 m tem ruído)
S = np.arange(0, est[-1] + 0.1, 5.0); zb = np.array([cota(*B.interpolate(s).coords[0]) for s in S])
k = 13; zs = np.convolve(np.pad(zb, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")
ct = [float(np.interp(s, S, zs)) for s in est]
# greide: declividade do terreno suavizada, entre 0,5% e 5%, profundidade mínima 1,20 m
cf = [ct[0] - H0]; idec = []
for j, L in enumerate(Ltr):
    it = (ct[j] - ct[j + 1]) / L; i = min(0.05, max(I_MIN, it)); idec.append(i)
    cf.append(cf[-1] - i * L)
    if ct[j + 1] - cf[-1] < PROF_MIN: cf[-1] = ct[j + 1] - PROF_MIN; idec[-1] = (cf[-2] - cf[-1]) / L
H = [c - f for c, f in zip(ct, cf)]
q = []
for j, L in enumerate(Ltr):
    hm = (H[j] + H[j + 1]) / 2; esc = L * LARG * (hm + LASTRO); las = L * LARG * LASTRO; tubo = L * math.pi * (DN / 2) ** 2
    q.append(dict(de=f"PV-0{j+1}", ate=f"PV-0{j+2}", L=round(L, 2), i=round(idec[j], 4), esc=round(esc, 2), las=round(las, 2), rea=round(esc - las - tubo, 2)))

# ---- verificação hidráulica demonstrativa (Manning, tubo circular parcialmente cheio) ----
N_MAN = 0.013; POP = 2500; QPC = 150; COEF_R = 0.8; K1, K2 = 1.2, 1.5; INF = 0.1; QMIN = 1.5   # hab, L/hab.dia, -, -, L/s.km, L/s
Q_FIM = POP * QPC * COEF_R * K1 * K2 / 86400 + INF * sum(Ltr) / 1000     # L/s (vazão máxima de fim de plano, adotada em todos os trechos: conservador)
def _geo(th, D=DN):  # th = ângulo central (rad)
    A = D * D / 8 * (th - math.sin(th)); P = D * th / 2; return A, A / P
def _Q(yD, i, D=DN):
    th = 2 * math.acos(1 - 2 * yD); A, R = _geo(th, D); return 1000 * A * R ** (2 / 3) * math.sqrt(i) / N_MAN, A, R
def _yD(Q, i):
    lo_, hi_ = 1e-4, 1.0
    for _ in range(80):
        m = (lo_ + hi_) / 2
        if _Q(m, i)[0] < Q: lo_ = m
        else: hi_ = m
    return (lo_ + hi_) / 2
hid = []
for j, t in enumerate(q):
    i = idec[j]; yD = _yD(Q_FIM, i); _, A, R = _Q(yD, i); v = Q_FIM / 1000 / A
    yD0 = _yD(QMIN, i); _, A0, R0 = _Q(yD0, i); tau = 10000 * R0 * i   # tensão trativa com a vazão inicial mínima (N/m² = Pa)
    ok = yD <= 0.75 and tau >= 1.0 and v <= 5.0
    hid.append(dict(trecho=f"{t['de']} → {t['ate']}", yD=round(yD, 3), v=round(v, 2), tau=round(tau, 2), ok=bool(ok)))
    t.update(yD=round(yD, 3), v=round(v, 2), tau=round(tau, 2), ok=bool(ok))
# ---- conferência independente dos volumes (integração a cada 1 m) ----
_esc = 0.0
for j, L in enumerate(Ltr):
    for k in range(int(round(L))):
        h = H[j] + (H[j + 1] - H[j]) * (k + .5) / L; _esc += 1.0 * (L / round(L)) * LARG * (h + LASTRO)
CONF = dict(esc_integrada=round(_esc, 2), dif_pct=round(100 * abs(_esc - sum(x["esc"] for x in q)) / _esc, 3))

# ---- nomes das ruas do entorno ----
# 1) names.primary dos segmentos (Overture); 2) segmento sem nome recebe o nome mais frequente entre os pontos de endereço
#    colados nele (Overture addresses, campo street), exigindo >= 2 endereços e >= 60% de maioria. Um rótulo por rua.
import unicodedata as _ud, collections as _co
import pyarrow.dataset as _ds, pyarrow.fs as _fs, pyarrow.compute as _pc
from shapely import wkb as _wkb
from shapely.ops import linemerge, transform as _tr
from shapely.strtree import STRtree as _ST
from shapely.geometry import LineString as _LS, Point
from pyproj import Transformer as _T
_pj = _T.from_crs(4326, 31983, always_xy=True).transform
_win = _LS([(p.x, p.y) for p in pvs]).buffer(130)
def _chave(t): return "".join(c for c in _ud.normalize("NFD", t.lower()) if _ud.category(c) != "Mn")
def _bonito(t):
    p = {"da", "de", "do", "das", "dos", "e"}; return " ".join(w.lower() if i and w.lower() in p else w.capitalize() for i, w in enumerate(t.split()))
_seg = []   # (linha em UTM, nome ou None)
for _id, _nome, _cl, _st, _g in pickle.load(open(ENT / "vias_overture.pkl", "rb")):
    _l = _tr(_pj, _wkb.loads(bytes(_g)))
    if _l.intersects(_win.buffer(60)): _seg.append((_l, _nome))
_bx = _win.buffer(60).bounds; _x0, _y0 = _T.from_crs(31983, 4326, always_xy=True).transform(_bx[0], _bx[1]); _x1, _y1 = _T.from_crs(31983, 4326, always_xy=True).transform(_bx[2], _bx[3])
_vz = _fs.S3FileSystem(anonymous=True, region="us-west-2")
_ad = _ds.dataset(_vz_path := "overturemaps-us-west-2/release/2026-11-18.0/theme=addresses/type=address/", filesystem=_vz, format="parquet")
_t = _ad.to_table(columns=["street", "geometry"], filter=(_pc.field("bbox", "xmin") > _x0) & (_pc.field("bbox", "xmax") < _x1) & (_pc.field("bbox", "ymin") > _y0) & (_pc.field("bbox", "ymax") < _y1))
_tree = _ST([g for g, _ in _seg]); _votos = _co.defaultdict(_co.Counter)
for _st_, _gw in zip(_t.column("street").to_pylist(), _t.column("geometry").to_pylist()):
    if not _st_: continue
    _pt = _tr(_pj, _wkb.loads(bytes(_gw))); _k = int(_tree.nearest(_pt))
    if _seg[_k][0].distance(_pt) <= 30: _votos[_k][_st_.strip()] += 1
_por = {}; _inferidos = 0
for _k, (_l, _nome) in enumerate(_seg):
    _inf = False
    if not _nome and _votos[_k]:
        _top, _n = _votos[_k].most_common(1)[0]
        if _n >= 2 and _n / sum(_votos[_k].values()) >= 0.6: _nome = _bonito(_top); _inf = True; _inferidos += 1
    if _nome and _l.intersects(_win): _por.setdefault(_chave(_nome), (_nome, []))[1].append(_l.intersection(_win))
nomes = []
for _c, (_nome, _ls) in _por.items():
    _m = linemerge([g for x in _ls for g in (x.geoms if hasattr(x, "geoms") else [x]) if g.geom_type == "LineString"])
    for _p in (_m.geoms if hasattr(_m, "geoms") else [_m]):
        if _p.length < 30: continue
        fr = 0.4 if _p.distance(B) < 10 else 0.5   # na rua da rede o rótulo sai do meio, para não cair em cima de um PV
        a, b = _p.interpolate(max(0, _p.length * fr - 8)), _p.interpolate(min(_p.length, _p.length * fr + 8))
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        c = _p.interpolate(_p.length * fr)
        if c.distance(B) < 10:   # rua por onde passa a rede: rótulo ao lado do traçado, não por cima
            c = Point(c.x - 6 * math.sin(math.radians(ang)), c.y + 6 * math.cos(math.radians(ang)))
        nomes.append(dict(nome=_nome, x=c.x, y=c.y, ang=ang, L=_p.length))
_vis = {}
for n in nomes:
    if _chave(n["nome"]) not in _vis or n["L"] > _vis[_chave(n["nome"])]["L"]: _vis[_chave(n["nome"])] = n
nomes = list(_vis.values())   # um rótulo por rua (o trecho mais longo)
print("trechos nomeados por endereço:", _inferidos)
print("ruas nomeadas no entorno:", sorted({n["nome"] for n in nomes}))
tot = dict(L=round(sum(Ltr), 2), esc=round(sum(x["esc"] for x in q), 2), las=round(sum(x["las"] for x in q), 2), rea=round(sum(x["rea"] for x in q), 2))
res = dict(est=[round(e, 2) for e in est], pv=[(round(p.x, 2), round(p.y, 2)) for p in pvs], ct=[round(c, 2) for c in ct], cf=[round(c, 2) for c in cf], H=[round(h, 2) for h in H], trechos=q, total=tot, hidraulica=dict(vazao_fim_plano_Ls=round(Q_FIM, 2), vazao_inicial_Ls=QMIN, n_manning=N_MAN, populacao_fictícia=POP, per_capita=QPC, coef_retorno=COEF_R, k1=K1, k2=K2, infiltracao_Ls_km=INF, criterios="lâmina ≤ 75% · tensão trativa ≥ 1 Pa · velocidade ≤ 5 m/s", trechos=hid), conferencia=CONF,
           premissas=dict(DN=DN, largura_vala=LARG, lastro=LASTRO, prof_min=PROF_MIN, H0=H0, i_min=I_MIN, fonte_relevo="AWS Terrain Tiles / SRTM 30 m, média móvel de 60 m"))
json.dump(res, open(SAI / "rede-esgoto-pv01-pv05.json", "w"), ensure_ascii=False, indent=1)
pickle.dump(dict(B=B, trechos=trechos, pvs=pvs, est=est, ct=ct, cf=cf, H=H, S=S, zs=zs, zb=zb, nomes=nomes, q=q, tot=tot, idec=idec, G=G), open(SAI / "_rede.pkl", "wb"))
print(json.dumps(dict(est=res["est"], ct=res["ct"], cf=res["cf"], H=res["H"], i=[x["i"] for x in q], total=tot), ensure_ascii=False))

# ---- dados para a vista 3D da página (relevo SRTM, ruas, hidrografia, tubo e PVs), coordenadas relativas ao canto SW ----
from shapely.geometry import box as _box
_xs = [p.x for p in pvs]; _ys = [p.y for p in pvs]; _M = 110; _STEP = 8.0
_ox, _oy = min(_xs) - _M, min(_ys) - _M; _nx = int((max(_xs) + _M - _ox) / _STEP) + 1; _ny = int((max(_ys) + _M - _oy) / _STEP) + 1
_grade = [[round(float(cota(_ox + i * _STEP, _oy + j * _STEP)), 2) for i in range(_nx)] for j in range(_ny)]
_jan = _box(_ox, _oy, _ox + (_nx - 1) * _STEP, _oy + (_ny - 1) * _STEP)
def _drape(g, passo=8.0):
    out = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type != "LineString" or p.length < 6: continue
        n = max(2, int(p.length / passo) + 1)
        out.append([[round(c.x - _ox, 1), round(c.y - _oy, 1), round(float(cota(c.x, c.y)), 2)] for c in (p.interpolate(k * p.length / (n - 1)) for k in range(n))])
    return out
_vias = [l for v in G["vias"] if v.intersects(_jan) for l in _drape(v.intersection(_jan))]
_rios = [l for r in G["rios"] if r.intersects(_jan) for l in _drape(r.intersection(_jan))]
_tr_all = linemerge([t for t in trechos]) if len(trechos) > 1 else trechos[0]
_rede3d = []
for _s in sorted(set([float(x) for x in np.arange(0, est[-1] + 0.1, 8.0)] + [float(e) for e in est])):
    _c = _tr_all.interpolate(_s); _zf = float(np.interp(_s, est, cf)); _zt = float(np.interp(_s, est, ct))
    _rede3d.append([round(_c.x - _ox, 1), round(_c.y - _oy, 1), round(_zt, 2), round(_zf, 2)])
_nm3 = [[n["nome"], round(n["x"] - _ox, 1), round(n["y"] - _oy, 1), round(float(cota(n["x"], n["y"])), 2)] for n in nomes if 0 < n["x"] - _ox < (_nx - 1) * _STEP and 0 < n["y"] - _oy < (_ny - 1) * _STEP]
_d3 = dict(nomes=_nm3, nx=_nx, ny=_ny, passo=_STEP, origem=[round(_ox, 1), round(_oy, 1)], z=_grade, vias=_vias, rios=_rios, rede=_rede3d,
           pvs=[[round(p.x - _ox, 1), round(p.y - _oy, 1), round(ct[j], 2), round(cf[j], 2)] for j, p in enumerate(pvs)], fonte="relevo SRTM 30 m (AWS Terrain Tiles), ruas Overture Maps, hidrografia Prefeitura de Niterói (Mapa 6)")
json.dump(_d3, open(SAI / "rede-3d.json", "w"), separators=(",", ":"))
print("3D:", _nx, "x", _ny, "| vias", len(_vias), "| rios", len(_rios), "| zmin/zmax", min(map(min, _grade)), max(map(max, _grade)))
