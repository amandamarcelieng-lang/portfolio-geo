"""Pré-dimensionamento da rota C (triagem) com a população distribuída pelas ruas.

Uso:
  pip install geopandas networkx rasterio scipy pandas matplotlib ezdxf openpyxl
  python dimensiona_coletor_C.py --cnefe 3303302_NITEROI.csv \
      --faces 3303302_faces_de_logradouros_2022.shp --mdt mdt_niteroi_2m.tif --saida saida

Downloads (públicos):
  CNEFE 2022 Niterói: ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/CSV/Municipio/33_RJ/
  Faces de logradouros RJ 2022: geoftp.ibge.gov.br/recortes_para_fins_estatisticos/malha_de_setores_censitarios/censo_2022/base_de_faces_de_logradouros_versao_2022_censo_demografico/shp/
  MDT 2 m Niterói (CC BY 4.0): zenodo.org/records/15608807
"""
import argparse, csv, math, os
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, networkx as nx, rasterio
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import ezdxf, openpyxl
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point

REPO = Path(__file__).resolve().parent.parent
EST = REPO / "estudos" / "coletor-itaipu"
ap = argparse.ArgumentParser()
ap.add_argument("--cnefe", required=True); ap.add_argument("--faces", required=True)
ap.add_argument("--mdt", required=True); ap.add_argument("--saida", default="saida")
ap.add_argument("--prof-max", type=float, default=5.5, help="profundidade máxima da vala (m)")
ap.add_argument("--peso-subida", type=float, default=100.0, help="metros de desvio por metro de subida evitado")
ap.add_argument("--rota", default="C", choices=["A", "B", "C"])
ap.add_argument("--q", type=float, default=183.95, help="consumo per capita (L/hab.dia), PMSB Niterói")
ap.add_argument("--taxa", type=float, default=0.0162, help="crescimento anual 2010-2022 da Região Oceânica")
ap.add_argument("--ano-ini", type=int, default=2027); ap.add_argument("--ano-fim", type=int, default=2046)
ap.add_argument("--rede-km", type=float, default=154.0, help="extensão da rede a montante, para a infiltração")
arg = ap.parse_args()
OUT = Path(arg.saida); OUT.mkdir(exist_ok=True)
Q_HAB = arg.q * 0.8 / 86400   # L/s por habitante
CRS = 31983
N_MANNING = 0.013
DNS = [150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800]
TAXA_INF = 0.1      # L/s por km (PMSB Niterói)

# 1. rota, cotas e setores
rota = gpd.read_file(REPO / f"geoprocessamento/dados/alternativa_{arg.rota}.geojson").geometry.iloc[0]
num = lambda v: float(str(v).replace(",", "."))
with open(EST / "cotas_rotas_ABC_20m.csv", encoding="utf-8-sig") as f:
    cot = [r for r in csv.DictReader(f, delimiter=";") if r["rota"] == arg.rota]
X = [num(r["dist_pv01_m"]) for r in cot]; Z = [num(r["cota_terreno_m"]) for r in cot]; L = X[-1]
terreno = lambda x: float(np.interp(x, X, Z))
with open(EST / "setores_area_contribuicao.csv", encoding="utf-8-sig") as f:
    setores = {r["codigo_setor"]: num(r["habitantes"]) for r in csv.DictReader(f, delimiter=";") if r["incluido"] == "sim"}
P = sum(setores.values())

# 2. população por endereço (domicílios do CNEFE)
a = pd.read_csv(arg.cnefe, sep=";", usecols=["COD_SETOR", "LATITUDE", "LONGITUDE", "COD_ESPECIE"], dtype={"COD_SETOR": str})
a["cd"] = a.COD_SETOR.str[:15]
a = a[a.cd.isin(setores) & a.COD_ESPECIE.isin([1, 2])].copy()
a["hab"] = a.cd.map(setores) / a.cd.map(a.cd.value_counts())
g = gpd.points_from_xy(a.LONGITUDE, a.LATITUDE, crs=4674).to_crs(CRS)
enderecos = np.c_[g.x, g.y]

# 3. grafo das ruas
faces = gpd.read_file(arg.faces).to_crs(CRS).explode(index_parts=False).cx[695000:709000, 7457000:7467000]
seg = []
for geo in faces.geometry:
    c = [(p[0], p[1]) for p in geo.segmentize(20).coords]; seg += list(zip(c, c[1:]))
pr = [(p[0], p[1]) for p in rota.segmentize(20).coords]
pts = np.array([p for s in seg for p in s] + pr)
pai = list(range(len(pts)))
def raiz(i):
    while pai[i] != i: pai[i] = pai[pai[i]]; i = pai[i]
    return i
for i, j in cKDTree(pts).query_pairs(3.0): pai[raiz(i)] = raiz(j)
ids = np.array([raiz(i) for i in range(len(pts))])
dist = lambda u, v: float(np.hypot(*(pts[u] - pts[v])))
G = nx.Graph()
for k in range(len(seg)):
    u, v = ids[2*k], ids[2*k+1]
    if u != v: G.add_edge(u, v, l=dist(u, v))
origem = {}
for i, p in zip(ids[2*len(seg):], pr):
    if i in G: origem.setdefault(i, rota.project(Point(p)))
NN = np.array(list(G.nodes)); tn = cKDTree(pts[NN])
# pontas soltas ligam a tudo num raio de 25 m
for i in [n for n in G.nodes if G.degree(n) == 1]:
    for k in tn.query_ball_point(pts[i], 25.0):
        if NN[k] != i: G.add_edge(i, NN[k], l=dist(i, NN[k]))
# a base do IBGE tem os dois lados de cada rua: liga um lado ao outro (até 22 m)
for i, k in tn.query_pairs(22.0):
    u, v = NN[i], NN[k]
    if not G.has_edge(u, v): G.add_edge(u, v, l=dist(u, v))
# falhas restantes: menor ligação entre componentes, até 40 m
uf = nx.utils.UnionFind()
for c in nx.connected_components(G): uf.union(*c)
for d_, u, v in sorted((dist(NN[i], NN[j]), NN[i], NN[j]) for i, j in tn.query_pairs(40.0)):
    if uf[u] != uf[v]: uf.union(u, v); G.add_edge(u, v, l=d_)

# 4. caminho de cada endereço até a rota, evitando subidas
with rasterio.open(arg.mdt) as r:
    z = {i: float(v[0]) for i, v in zip(G.nodes, r.sample([tuple(pts[i]) for i in G.nodes]))}
z = {i: (v if -5 < v < 500 else 0.0) for i, v in z.items()}
D = nx.DiGraph()
for u, v, d_ in G.edges(data=True):
    for x, y in ((u, v), (v, u)):   # a busca parte da rota; o esgoto corre de y para x
        D.add_edge(x, y, w=d_["l"] + arg.peso_subida * max(0, z[x] - z[y]))
_, cam = nx.multi_source_dijkstra(D, set(origem), weight="w")
alc = np.array(list(cam)); _, j = cKDTree(pts[alc]).query(enderecos); no = alc[j]
ch = np.array([origem[cam[n][0]] for n in no]); hab = a.hab.values
acum = {}
for n, h in zip(no, hab):
    p = cam[n]
    for u, v in zip(p, p[1:]): acum[(u, v)] = acum.get((u, v), 0) + h

# 5. dimensionamento
def geom(y, D_):
    t = 2*math.acos(1 - 2*y); A = D_*D_/8*(t - math.sin(t)); return A, A/(D_*t/2)
def vazao(y, D_, i):
    A, R = geom(y, D_); return A*R**(2/3)*i**.5/N_MANNING
def lamina(Q, D_, i):
    lo, hi = 1e-4, 0.938
    for _ in range(60):
        m = (lo + hi)/2
        lo, hi = (m, hi) if vazao(m, D_, i) < Q else (lo, m)
    return m
# poços de visita: em toda curva acima de 15° e, entre elas, a no máximo 80 m
c_ = np.array(rota.simplify(3).coords); v_ = np.diff(c_, axis=0); ang = np.degrees(np.arctan2(v_[:, 1], v_[:, 0]))
curvas = sorted(rota.project(Point(p)) for p in c_[1:-1][np.abs((np.diff(ang) + 180) % 360 - 180) > 15])
fixos = [0.0]
for s_ in curvas:
    if s_ - fixos[-1] >= 10 and L - s_ >= 10: fixos.append(s_)
fixos.append(L)
pv = [0.0]
for a_, b_ in zip(fixos, fixos[1:]):
    pv += list(np.linspace(a_, b_, math.ceil((b_ - a_) / 80 - 1e-9) + 1))[1:]
inv = None; dn = 150; trechos = []; eee = []
for x0, x1 in zip(pv, pv[1:]):
    l = x1 - x0; pop = P*hab[ch <= x0 + 40].sum()/hab.sum()
    pop_ini = pop*(1+arg.taxa)**(arg.ano_ini-2022); pop_fim = pop*(1+arg.taxa)**(arg.ano_fim-2022)
    inf = TAXA_INF*(arg.rede_km*pop/P + x1/1000)/1000   # m3/s
    Qf = max(1.8*pop_fim*Q_HAB/1000 + inf, 0.0015)   # m3/s
    Qi = max(1.5*pop_ini*Q_HAB/1000 + inf, 0.0015)
    imin = 0.0055*(Qi*1000)**-0.47
    for k in DNS:
        if k < dn: continue
        A, R = geom(.75, k/1000); nec = (Qf*N_MANNING/(A*R**(2/3)))**2
        if nec <= max(imin, 0.001): break
    dn = k; Dm = k/1000; i0 = max(imin, nec, 0.001)
    topo = lambda t: t - 1.20 - Dm
    mont = topo(terreno(x0)) if inv is None else min(inv, topo(terreno(x0)))
    def greide(m):
        ir = max(i0, min((m - topo(terreno(x1)))/l, 0.05)); return ir, m - ir*l
    ir, jus = greide(mont); bomba = False
    if terreno(x1) - jus > arg.prof_max:
        bomba = True; eee.append(x0); mont = topo(terreno(x0)); ir, jus = greide(mont)
    if trechos and not bomba and dn > trechos[-1]["dn"]:   # nível d'água não sobe na troca de diâmetro
        u = trechos[-1]; nivel = u["jus"] + u["yD"]*u["dn"]/1000
        for _ in range(4):
            sobe = mont + lamina(Qf, Dm, ir)*Dm - nivel
            if sobe > 0.001: mont -= sobe; ir, jus = greide(mont)
        if terreno(x1) - jus > arg.prof_max:
            bomba = True; eee.append(x0); mont = topo(terreno(x0)); ir, jus = greide(mont)
    y = lamina(Qf, Dm, ir); A, R = geom(y, Dm); _, Ri = geom(lamina(Qi, Dm, ir), Dm)
    trechos.append(dict(a=x0, b=x1, pop=pop, Qf=Qf*1000, Qi=Qi*1000, dn=dn, i=ir, yD=y, v=Qf/A,
                        tau=9810*Ri*ir, z=terreno(x1), mont=mont, jus=jus, H=terreno(x1) - jus, eee=bomba))
    inv = jus

# 6. saídas: CSV
br = lambda v, c=2: f"{v:.{c}f}".replace(".", ",")
with open(OUT/f"dimensionamento_rota_{arg.rota}.csv", "w", encoding="utf-8-sig") as f:
    f.write("de_m;ate_m;pop_acumulada;Q_fim_Ls;Q_ini_Ls;DN;decliv_m_por_m;y_D;veloc_ms;tensao_Pa;cota_terreno_jus_m;cota_fundo_jus_m;prof_jus_m;EEE_no_inicio\n")
    for t in trechos:
        f.write(";".join([br(t["a"], 0), br(t["b"], 0), br(t["pop"], 0), br(t["Qf"]), br(t["Qi"]), str(t["dn"]), br(t["i"], 5),
                          br(t["yD"]), br(t["v"]), br(t["tau"]), br(t["z"]), br(t["jus"]), br(t["H"]), "sim" if t["eee"] else ""]) + "\n")

# 7. GeoPackage para o QGIS
linhas = [dict(dn=t["dn"], de_m=round(t["a"]), ate_m=round(t["b"]), pop=round(t["pop"]), q_fim=round(t["Qf"], 2),
               decliv=round(t["i"], 5), prof_m=round(t["H"], 2),
               geometry=LineString([rota.interpolate(s) for s in np.arange(t["a"], t["b"], 5).tolist() + [t["b"]]])) for t in trechos]
gpkg = OUT/f"coletor_{arg.rota}.gpkg"; gpkg.unlink(missing_ok=True)
gpd.GeoDataFrame(linhas, crs=CRS).to_file(gpkg, layer=f"trechos_rota_{arg.rota}", driver="GPKG")
pvs = [dict(pv=f"PV-{k+1:02d}", dist_m=round(s), terreno=round(terreno(s), 2), geometry=rota.interpolate(s)) for k, s in enumerate(pv)]
gpd.GeoDataFrame(pvs, crs=CRS).to_file(gpkg, layer="pocos_de_visita", driver="GPKG")
if eee:
    gpd.GeoDataFrame([dict(nome="EEE", dist_m=round(s), geometry=rota.interpolate(s)) for s in eee], crs=CRS).to_file(gpkg, layer="elevatorias", driver="GPKG")
gpd.GeoDataFrame([dict(pop=round(h*P/hab.sum(), 1), geometry=LineString([pts[v], pts[u]])) for (u, v), h in acum.items()], crs=CRS
                 ).to_file(gpkg, layer="fluxo_nas_ruas", driver="GPKG")

# 8. DXF: planta (coordenadas UTM) e perfil (x = distância, y = cota x 20)
doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.M; ms = doc.modelspace()
cores = {150: 3, 200: 4, 250: 5, 300: 6, 350: 30, 400: 40, 450: 1, 500: 10, 600: 10, 700: 7}
def camada(n, cor):
    if n not in doc.layers: doc.layers.add(n, color=cor)
    return {"layer": n}
def texto(s, p, h=8, lay="TEXTO", rot=0):
    ms.add_text(s, height=h, dxfattribs={**camada(lay, 7), "rotation": rot}).set_placement(p)
for t, ln in zip(trechos, linhas):
    ms.add_lwpolyline([(p[0], p[1]) for p in ln["geometry"].coords], dxfattribs=camada(f"REDE_DN{t['dn']}", cores.get(t["dn"], 7)))
for p in pvs:
    q = p["geometry"]; ms.add_circle((q.x, q.y), 3, dxfattribs=camada("PV", 2)); texto(p["pv"], (q.x+5, q.y+5), 5)
for s in eee:
    q = rota.interpolate(s); ms.add_circle((q.x, q.y), 20, dxfattribs=camada("EEE", 1)); texto("EEE", (q.x+25, q.y), 25, "EEE")
ex = 20; ox, oy = rota.bounds[0], rota.bounds[1] - 900
ms.add_lwpolyline([(ox+x, oy+zz*ex) for x, zz in zip(X, Z)], dxfattribs=camada("PERFIL_TERRENO", 8))
ant = None
for t in trechos:
    ms.add_line((ox+t["a"], oy+t["mont"]*ex), (ox+t["b"], oy+t["jus"]*ex), dxfattribs=camada("PERFIL_FUNDO", 5))
    if t["dn"] != ant: texto(f"DN {t['dn']}", (ox+t["a"], oy-110), 20, "PERFIL_TEXTO", 90); ant = t["dn"]
    if t["eee"]:
        ms.add_line((ox+t["a"], oy-60), (ox+t["a"], oy+200), dxfattribs=camada("PERFIL_EEE", 1)); texto("EEE", (ox+t["a"]+10, oy+200), 20, "PERFIL_EEE")
for c in range(-4, 11, 2):
    ms.add_line((ox, oy+c*ex), (ox+L, oy+c*ex), dxfattribs=camada("PERFIL_GRADE", 9)); texto(f"{c} m", (ox-70, oy+c*ex-6), 12, "PERFIL_TEXTO")
for x in range(0, int(L), 500):
    texto(f"{x} m", (ox+x, oy-140), 12, "PERFIL_TEXTO")
texto(f"PERFIL DA ROTA {arg.rota} - escala vertical exagerada 20x", (ox, oy+260), 25, "PERFIL_TEXTO")
doc.saveas(OUT/f"coletor_{arg.rota}.dxf")

# 9. planilha de conferência com fórmulas
wb = openpyxl.Workbook(); w = wb.active; w.title = "Conferencia"
w.append(["de (m)", "até (m)", "população 2022", "DN (mm)", "declividade (m/m)", "infiltração Q (L/s)", "Q fim (L/s)", "Q ini (L/s)",
          "decliv. mínima", "capacidade y/D=0,75 (L/s)", "confere?", "terreno jus. (m)", "fundo mont. (m)", "fundo jus. (m)", "profundidade (m)"])
th = "(2*ACOS(1-2*0.75))"
for k, t in enumerate(trechos, start=2):
    A_ = f"((D{k}/1000)^2/8*({th}-SIN({th})))"; R_ = f"({A_}/((D{k}/1000)*{th}/2))"
    w.append([round(t["a"]), round(t["b"]), round(t["pop"]), t["dn"], round(t["i"], 6), f"={TAXA_INF}*({arg.rede_km}*C{k}/{P}+B{k}/1000)",
              f"=MAX(1.8*C{k}*(1+{arg.taxa})^{arg.ano_fim-2022}*{arg.q}*0.8/86400+F{k},1.5)", f"=MAX(1.5*C{k}*(1+{arg.taxa})^{arg.ano_ini-2022}*{arg.q}*0.8/86400+F{k},1.5)", f"=MAX(0.0055*H{k}^-0.47,0.001)",
              f"={A_}*{R_}^(2/3)*SQRT(E{k})/{N_MANNING}*1000",
              f'=IF(AND(E{k}>=I{k}-0.000002,G{k}<=J{k}*1.001),"OK","REVER")',
              round(t["z"], 2), round(t["mont"], 3), f"=M{k}-E{k}*(B{k}-A{k})", f"=L{k}-N{k}"])
    for col, fmt in zip("EFGHIJLMNO", ["0.00000", "0.00", "0.00", "0.00", "0.00000", "0.00", "0.00", "0.00", "0.00", "0.00"]):
        w[f"{col}{k}"].number_format = fmt
for c in "ABCDEFGHIJKLMNO": w.column_dimensions[c].width = 16
w.freeze_panes = "A2"; wb.save(OUT/f"conferencia_rota_{arg.rota}.xlsx")

# 10. gráfico
# cores do site: azul, verde e cinza claro, sem moldura
plt.rcParams.update({"text.color": "#14202b", "axes.labelcolor": "#6b7a88", "xtick.color": "#6b7a88", "ytick.color": "#6b7a88", "font.size": 11})
fig, ax = plt.subplots(figsize=(11, 4.2), dpi=160)
ax.plot(X, Z, color="#0f9a6b", lw=2, label="Terreno (MDT a laser 2019)")
for k, t in enumerate(trechos):
    ax.plot([t["a"], t["b"]], [t["mont"], t["jus"]], color="#0a84ff", lw=2.5, label="Fundo do tubo" if k == 0 else None)
for s in eee:
    ax.axvline(s, color="#c0392b", ls="--", label="Elevatória (EEE)" if s == eee[0] else None)
ymin = min(t["jus"] for t in trechos) - 1.6
ant = None
for t in trechos:
    if t["dn"] != ant: ax.text(t["a"], ymin + 0.2, f"DN {t['dn']}", fontsize=8, rotation=90, va="bottom"); ant = t["dn"]
ax.axhline(0, color="grey", lw=.8, label="Cota zero do MDT"); ax.set_ylim(ymin, max(Z) + 1); ax.grid(alpha=.25); ax.legend(loc="upper right")
ax.set_xlabel("Distância a partir do PV-01 (m)"); ax.set_ylabel("Cota (m)")
ax.set_title(f"Rota {arg.rota}: perfil preliminar do coletor-tronco (horizonte {arg.ano_fim})", loc="left", fontweight="bold")
ax.spines[:].set_visible(False); ax.tick_params(length=0); ax.get_legend().get_frame().set_linewidth(0)
ax.text(0, -0.17, "DN: diâmetro (mm) a partir do ponto marcado", transform=ax.transAxes, fontsize=9, color="#6b7a88")
plt.tight_layout(); plt.savefig(OUT/f"perfil_dimensionado_rota_{arg.rota}.png")

print("habitantes", round(P), "| EEE em", [round(s) for s in eee], "| Q fim", round(trechos[-1]["Qf"]), "L/s | H max", round(max(t["H"] for t in trechos), 2),
      "| H final", round(trechos[-1]["H"], 2), "| fundo final", round(trechos[-1]["jus"], 2))
m = {}
for t in trechos: m.setdefault(t["dn"], round(t["a"]))
print("DN a partir de (m):", m)
# 11. quantitativos para o orçamento
import json
larg = lambda dn: max(0.8, dn/1000 + 0.6)
q_ = dict(rota=arg.rota, ext=L, pop_fim=P*(1+arg.taxa)**(arg.ano_fim-2022), q_fim=trechos[-1]["Qf"], eee=[round(x) for x in eee],
          prof_max=max(t["H"] for t in trechos), prof_fim=trechos[-1]["H"], fundo_fim=trechos[-1]["jus"], dn={}, esc=0, escora=0, lastro=0, reat=0, pav=0, pv=[], eee_q=[], eee_h=[])
ant_ = None
for t in trechos:
    l = t["b"] - t["a"]; H = max(1.2, (terreno(t["a"]) - t["mont"] + t["H"])/2); w_ = larg(t["dn"]); de = t["dn"]/1000
    q_["dn"][t["dn"]] = q_["dn"].get(t["dn"], 0) + l
    q_["esc"] += w_*H*l; q_["escora"] += 2*H*l if H > 1.25 else 0; q_["lastro"] += 0.15*w_*l
    q_["reat"] += max(0, w_*H - 0.15*w_ - np.pi*de*de/4)*l; q_["pav"] += (w_ + 0.2)*l; q_["pv"].append(H)
    if t["eee"]:
        q_["eee_q"].append(ant_["Qf"] if ant_ else t["Qf"]); q_["eee_h"].append(t["mont"] - ant_["jus"] if ant_ else 2.0)
    ant_ = t
(OUT/"quantitativos.json").write_text(json.dumps(q_))
