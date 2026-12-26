# -*- coding: utf-8 -*-
"""Estudo "Lote em encosta": relevo, declividade, casa, vagas e água da chuva com o MDT de 2 m (2019).

Rodar com o Python do QGIS:
    python-qgis-ltr.bat lote_analise_mdt2m.py [--mdt mdt_niteroi_2m.tif]

Sem --mdt, usa o recorte já salvo em estudos/restricoes-lote/qgis/dados/.
Fonte do relevo: Prefeitura Municipal de Niterói, "Modelo Digital de Terreno para Niterói, 2019",
https://zenodo.org/records/15608807 (CC BY 4.0).

Saídas: camadas em qgis/dados/ e todos os números em geoprocessamento/dados/lote_resultados.json,
que alimenta o DXF, as pranchas, o memorial e a página.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "estudos/restricoes-lote/qgis/dados"
SAIDA_JSON = RAIZ / "geoprocessamento/dados/lote_resultados.json"
RECORTE = DADOS / "mdt2019_2m_recorte.tif"
JANELA = (696170, 696380, 7466660, 7466820)          # xmin, xmax, ymin, ymax (EPSG:31983)

# ---------------------------------------------------------------- decisões de projeto
CASA = dict(cx=696275.0, cy=7466748.5, larg=12.0, prof=8.0, ang=-3.0, cota=129.5, pe_direito=3.0, pav=2)
VAGAS = dict(t=6.0, afast=3.0, lado=5.0, cota=133.0)  # t = distância de V1 ao longo da divisa V1-V2
PASSARELA_LARG = 1.2
RESERVATORIO_L = 2000
# posição anterior da casa (estudo com relevo de 30 m), para o antes x depois
CASA_ANTES = [(696263.78, 7466730.25), (696289.55, 7466726.80), (696290.89, 7466736.75), (696265.12, 7466740.20)]

ap = argparse.ArgumentParser()
ap.add_argument("--mdt")
arg = ap.parse_args()

if arg.mdt:
    d = gdal.Open(arg.mdt)
    gt = d.GetGeoTransform()
    c0 = int((JANELA[0] - gt[0]) // 2); c1 = int(math.ceil((JANELA[1] - gt[0]) / 2))
    r0 = int((gt[3] - JANELA[3]) // 2); r1 = int(math.ceil((gt[3] - JANELA[2]) / 2))
    gdal.Translate(str(RECORTE), d, srcWin=[c0, r0, c1 - c0, r1 - r0], creationOptions=["COMPRESS=DEFLATE"],
                   metadataOptions=["FONTE=Prefeitura Municipal de Niteroi - Modelo Digital de Terreno para Niteroi, 2019 (recorte)",
                                    "URL=https://zenodo.org/records/15608807", "LICENCA=CC BY 4.0"])

ds = gdal.Open(str(RECORTE))
GT = ds.GetGeoTransform()
Z = ds.ReadAsArray().astype(float)
gdal.DEMProcessing(str(DADOS / "declividade_pct.tif"), ds, "slope", slopeFormat="percent", computeEdges=True,
                   creationOptions=["COMPRESS=DEFLATE"])
gdal.DEMProcessing(str(DADOS / "sombreado.tif"), ds, "hillshade", computeEdges=True, zFactor=1.0,
                   creationOptions=["COMPRESS=DEFLATE"])
S = gdal.Open(str(DADOS / "declividade_pct.tif")).ReadAsArray()


# ---------------------------------------------------------------- utilidades
def ler(nome):
    fonte = ogr.Open(str(DADOS / f"{nome}.gpkg"))
    camada = fonte.GetLayer(0)
    return [f.GetGeometryRef().Clone() for f in camada]


def uniao(geoms):
    u = geoms[0].Clone()
    for g in geoms[1:]:
        u = u.Union(g)
    return u


def poligono(pts):
    anel = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in list(pts) + [pts[0]]:
        anel.AddPoint_2D(float(x), float(y))
    p = ogr.Geometry(ogr.wkbPolygon)
    p.AddGeometry(anel)
    return p


def ponto(x, y):
    p = ogr.Geometry(ogr.wkbPoint)
    p.AddPoint_2D(float(x), float(y))
    return p


def partes(g):
    if g is None or g.IsEmpty():
        return []
    if g.GetGeometryName() == "POLYGON":
        return [g]
    res = []
    for k in range(g.GetGeometryCount()):
        res += partes(g.GetGeometryRef(k).Clone())
    return res


def aneis(g):
    return [[[round(p[0], 3), round(p[1], 3)] for p in q.GetGeometryRef(k).GetPoints()]
            for q in partes(g) for k in range(q.GetGeometryCount())]


def poligonos_json(g):
    return [[[[round(p[0], 3), round(p[1], 3)] for p in q.GetGeometryRef(k).GetPoints()]
             for k in range(q.GetGeometryCount())] for q in partes(g) if q.GetArea() > 0.05]


def linhas_json(g):
    if g.IsEmpty():
        return []
    if g.GetGeometryCount() == 0:
        return [[[round(p[0], 3), round(p[1], 3)] for p in g.GetPoints()]]
    res = []
    for k in range(g.GetGeometryCount()):
        res += linhas_json(g.GetGeometryRef(k))
    return res


def celulas(mask, gt, raio=((696225, 696325), (7466705, 7466775))):
    """União dos pixels verdadeiros (quadrados exatos, sem suavizar)."""
    u = ogr.Geometry(ogr.wkbMultiPolygon)
    for i, j in np.argwhere(mask):
        x = gt[0] + j * gt[1]; y = gt[3] + i * gt[5]
        if raio[0][0] <= x <= raio[0][1] and raio[1][0] <= y <= raio[1][1]:
            u.AddGeometry(poligono([(x, y), (x + gt[1], y), (x + gt[1], y + gt[5]), (x, y + gt[5])]))
    return u.UnionCascaded()


def zt(x, y):
    """Cota do terreno (interpolação bilinear entre os centros dos pixels de 2 m)."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    fx = (x - GT[0]) / GT[1] - .5; fy = (y - GT[3]) / GT[5] - .5
    j = np.floor(fx).astype(int); i = np.floor(fy).astype(int); u = fx - j; v = fy - i
    return Z[i, j] * (1 - u) * (1 - v) + Z[i, j + 1] * u * (1 - v) + Z[i + 1, j] * (1 - u) * v + Z[i + 1, j + 1] * u * v


def decl(x, y):
    return S[((y - GT[3]) // GT[5]).astype(int), ((x - GT[0]) // GT[1]).astype(int)]


def retangulo(cx, cy, larg, prof, ang):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(cx + u * c - v * s, cy + u * s + v * c)
            for u, v in [(-larg / 2, -prof / 2), (larg / 2, -prof / 2), (larg / 2, prof / 2), (-larg / 2, prof / 2)]]


def amostras(cx, cy, larg, prof, ang, passo=0.25):
    U, V = np.meshgrid(np.arange(-larg / 2, larg / 2 + 1e-6, passo), np.arange(-prof / 2, prof / 2 + 1e-6, passo))
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return cx + U * c - V * s, cy + U * s + V * c


def terraplenagem(X, Y, cota, area):
    zz = zt(X, Y)
    dz = zz - cota
    return dict(corte_max=round(float(max(dz.max(), 0)), 2), aterro_max=round(float(max(-dz.min(), 0)), 2),
                corte_m3=round(float(np.clip(dz, 0, None).mean() * area)), aterro_m3=round(float(np.clip(-dz, 0, None).mean() * area)),
                terreno_min=round(float(zz.min()), 2), terreno_max=round(float(zz.max()), 2))


def salvar_gpkg(nome, tipo, campos, feicoes):
    caminho = DADOS / f"{nome}.gpkg"
    drv = ogr.GetDriverByName("GPKG")
    if caminho.exists():
        drv.DeleteDataSource(str(caminho))
    out = drv.CreateDataSource(str(caminho))
    srs = osr.SpatialReference(); srs.ImportFromEPSG(31983)
    camada = out.CreateLayer(nome, srs, tipo)
    for c, t in campos:
        camada.CreateField(ogr.FieldDefn(c, t))
    for attrs, g in feicoes:
        f = ogr.Feature(camada.GetLayerDefn())
        for k, v in attrs.items():
            f.SetField(k, v)
        f.SetGeometry(g)
        camada.CreateFeature(f)
    out = None


# ---------------------------------------------------------------- lote e restrições
lote = ler("lote")[0]
envelope = ler("envelope")[0]
app_total = uniao(ler("app_declividade"))
app = app_total.Intersection(lote)
edificavel = envelope.Difference(app)
recuos = lote.Difference(envelope).Difference(app)
baixa = celulas(S < 30, GT).Intersection(edificavel)
alta = edificavel.Difference(baixa)
VERT = [(696243, 7466756), (696252, 7466735), (696267, 7466724), (696306, 7466724), (696306, 7466756)]

A = lote.GetArea()
quadro = [("Edificável, declividade < 30%", baixa), ("Edificável, declividade >= 30%", alta),
          ("Recuos obrigatórios", recuos), ("APP de declividade", app)]
salvar_gpkg("quadro_areas", ogr.wkbMultiPolygon,
            [("classe", ogr.OFTString), ("area_m2", ogr.OFTInteger), ("pct", ogr.OFTReal)],
            [({"classe": n, "area_m2": int(round(g.GetArea())), "pct": round(100 * g.GetArea() / A, 1)},
              ogr.ForceToMultiPolygon(g.Clone())) for n, g in quadro])

# estatística dentro do lote (pontos de 0,5 m)
xs, ys = np.meshgrid(np.arange(696243.25, 696306, .5), np.arange(7466724.25, 7466756, .5))
dentro = np.array([lote.Contains(ponto(x, y)) for x, y in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)
zl, sl = zt(xs[dentro], ys[dentro]), decl(xs[dentro], ys[dentro])
graus25, graus45 = 100 * math.tan(math.radians(25)), 100.0
g25 = celulas(S >= graus25, GT).Intersection(lote)
g45 = celulas(S >= graus45, GT).Intersection(lote)


# sensibilidade da área < 30% ao método de cálculo (mesmo MDT)
def variante(res, alg):
    base = ds
    if res != 2:
        base = gdal.Warp("", ds, format="MEM", xRes=1, yRes=1, resampleAlg=res, outputBounds=[696190, 7466680, 696360, 7466800],
                         outputType=gdal.GDT_Float32)
    r = gdal.DEMProcessing("", base, "slope", format="MEM", slopeFormat="percent", computeEdges=True, alg=alg)
    m = celulas(r.ReadAsArray() < 30, r.GetGeoTransform()).Intersection(edificavel)
    ps = sorted((q.GetArea() for q in partes(m)), reverse=True)
    return m.GetArea(), ps[0] if ps else 0


variantes = [variante(2, "Horn"), variante(2, "ZevenbergenThorne"), variante("bilinear", "Horn"),
             variante("cubic", "Horn"), variante("cubicspline", "Horn")]
maiores = sorted((q.GetArea() for q in partes(baixa)), reverse=True)

# ---------------------------------------------------------------- casa
cantos = retangulo(CASA["cx"], CASA["cy"], CASA["larg"], CASA["prof"], CASA["ang"])
casa_g = poligono(cantos)
area_pav = CASA["larg"] * CASA["prof"]
assert envelope.Buffer(0.01).Contains(casa_g) and not casa_g.Intersects(app_total), "casa fora dos recuos ou sobre APP"
X, Y = amostras(CASA["cx"], CASA["cy"], CASA["larg"], CASA["prof"], CASA["ang"])
casa_obra = terraplenagem(X, Y, CASA["cota"], area_pav)
dist_div = min(ponto(*p).Distance(lote.GetBoundary()) for p in cantos)
casa = dict(CASA, area_pav=round(area_pav), area_total=round(area_pav * CASA["pav"]), cantos=cantos,
            frac_menor30=round(float((decl(X, Y) < 30).mean()), 2), dist_divisas=round(float(dist_div), 1),
            dist_app=round(float(casa_g.Distance(app)), 1), decl_max=round(float(decl(X, Y).max())), **casa_obra)

# casa do estudo anterior medida no relevo novo
ant = poligono(CASA_ANTES)
gx, gy = np.meshgrid(np.arange(696263, 696292, .25), np.arange(7466726, 7466741, .25))
m = np.array([ant.Contains(ponto(x, y)) for x, y in zip(gx.ravel(), gy.ravel())]).reshape(gx.shape)
casa_antes = terraplenagem(gx[m], gy[m], 137.0, ant.GetArea())
casa_antes["frac_menor30"] = round(float((decl(gx[m], gy[m]) < 30).mean()), 2)

# ---------------------------------------------------------------- vagas, rampa e passarela
ruas = uniao(ler("ruas"))
v1, v2 = np.array(VERT[0], float), np.array(VERT[1], float)
u = (v2 - v1) / np.linalg.norm(v2 - v1)
n = np.array([-u[1], u[0]])
if np.dot(np.array([lote.Centroid().GetX(), lote.Centroid().GetY()]) - v1, n) < 0:
    n = -n
p0 = v1 + u * VAGAS["t"]
pc = p0 + n * VAGAS["afast"]
ang_v = math.degrees(math.atan2(u[1], u[0]))
L = VAGAS["lado"]
vagas_g = poligono(retangulo(pc[0], pc[1], L, L, ang_v))
assert lote.Buffer(0.05).Contains(vagas_g), "vagas fora do lote"
Xv, Yv = amostras(pc[0], pc[1], L, L, ang_v)
vagas_obra = terraplenagem(Xv, Yv, VAGAS["cota"], L * L)

# ponto do eixo da rua em frente à entrada
dist = ruas.Distance(ponto(*p0))
eixo = min(((p0[0] + dist * math.cos(a), p0[1] + dist * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 1440)),
           key=lambda q: ruas.Distance(ponto(*q)))
z_rua = float(zt(*eixo))
borda = pc - n * L / 2                       # borda das vagas voltada para a rua
rampa_comp = float(np.linalg.norm(borda - np.array(eixo)))
# rampa desenhada da calçada até o pátio (3 m de largura)
ini = p0 - n * 2.0
rampa_g = poligono([tuple(ini - u * 1.5), tuple(ini + u * 1.5), tuple(borda + u * 1.5), tuple(borda - u * 1.5)])

# passarela do pátio até o 1º pavimento
c, s = math.cos(math.radians(CASA["ang"])), math.sin(math.radians(CASA["ang"]))
chegada = np.array([CASA["cx"] - c * CASA["larg"] / 2, CASA["cy"] - s * CASA["larg"] / 2])
eixo_p = ogr.Geometry(ogr.wkbLineString)
eixo_p.AddPoint_2D(float(pc[0]), float(pc[1])); eixo_p.AddPoint_2D(float(chegada[0]), float(chegada[1]))
trecho = eixo_p.Difference(vagas_g)
pi = np.array(trecho.GetPoint_2D(0)); pf = np.array(trecho.GetPoint_2D(trecho.GetPointCount() - 1))
comp = float(np.linalg.norm(pf - pi))
d_ = (pf - pi) / comp; w = np.array([-d_[1], d_[0]]) * PASSARELA_LARG / 2
passarela_g = poligono([tuple(pi + w), tuple(pf + w), tuple(pf - w), tuple(pi - w)])
nivel_1pav = CASA["cota"] + CASA["pe_direito"]
ss = np.arange(0, comp + 1e-6, .25)
piso = VAGAS["cota"] + (nivel_1pav - VAGAS["cota"]) * ss / comp
terr = zt(pi[0] + d_[0] * ss, pi[1] + d_[1] * ss)
passarela = dict(comp=round(comp, 1), larg=PASSARELA_LARG, altura_max=round(float((piso - terr).max()), 1),
                 corte_max=round(float((terr - piso).max()), 1))

salvar_gpkg("acesso", ogr.wkbPolygon, [("parte", ogr.OFTString)],
            [({"parte": "Rampa"}, rampa_g), ({"parte": "Vagas (2)"}, vagas_g), ({"parte": "Passarela"}, passarela_g)])
salvar_gpkg("casa", ogr.wkbPolygon, [("rotulo", ogr.OFTString), ("cota", ogr.OFTReal)],
            [({"rotulo": f"Sobrado\n{area_pav:.0f} m² por andar", "cota": CASA["cota"]}, casa_g)])

# ---------------------------------------------------------------- corte A-A (sul -> norte, pelo centro da casa)
x_corte = CASA["cx"]
y_ini, y_fim = 7466718.0, 7466762.0
yy = np.arange(y_ini, y_fim + 1e-6, .5)
perfil = zt(np.full_like(yy, x_corte), yy)
linha = ogr.Geometry(ogr.wkbLineString)
linha.AddPoint_2D(x_corte, y_ini); linha.AddPoint_2D(x_corte, y_fim)
salvar_gpkg("corte_aa", ogr.wkbLineString, [("nome", ogr.OFTString)], [({"nome": "A-A"}, linha)])
dentro_casa = linha.Intersection(casa_g)
ya, yb = sorted([dentro_casa.GetPoint_2D(0)[1], dentro_casa.GetPoint_2D(1)[1]])
na_casa = zt(np.full(100, x_corte), np.linspace(ya, yb, 100))
divisas = linha.Intersection(lote)
dv = sorted([divisas.GetPoint_2D(0)[1], divisas.GetPoint_2D(1)[1]])
corte = dict(x=x_corte, y=[float(v) for v in yy], z=[round(float(v), 2) for v in perfil], casa_y=[ya, yb], divisas_y=dv,
             corte_linha=round(float(max(na_casa.max() - CASA["cota"], 0)), 2),
             aterro_linha=round(float(max(CASA["cota"] - na_casa.min(), 0)), 2),
             corte_m=None)

# ---------------------------------------------------------------- curvas de nível (2 m)
srs = osr.SpatialReference(); srs.ImportFromEPSG(31983)
drv = ogr.GetDriverByName("GPKG")
if (DADOS / "curvas.gpkg").exists():
    drv.DeleteDataSource(str(DADOS / "curvas.gpkg"))
cds = drv.CreateDataSource(str(DADOS / "curvas.gpkg"))
cl = cds.CreateLayer("curvas", srs, ogr.wkbLineString)
cl.CreateField(ogr.FieldDefn("id", ogr.OFTInteger)); cl.CreateField(ogr.FieldDefn("cota", ogr.OFTReal))
gdal.ContourGenerate(ds.GetRasterBand(1), 2.0, 0.0, [], 0, 0, cl, 0, 1)
curvas = [(f.GetField("cota"), f.GetGeometryRef().Clone()) for f in cl]
cds = None

# ---------------------------------------------------------------- água da chuva
ai = area_pav + L * L + comp * PASSARELA_LARG
agua = dict(k=0.15, h=0.07, ai_telhado=round(area_pav), v_telhado_m3=round(0.15 * area_pav * 0.07, 2),
            minimo_telhado_L=round(9 * area_pav), ai_tudo=round(ai), v_tudo_m3=round(0.15 * ai * 0.07, 2),
            minimo_tudo_L=round(9 * ai), adotado_L=RESERVATORIO_L)
assert RESERVATORIO_L >= max(agua["v_tudo_m3"] * 1000, agua["minimo_tudo_L"])

# ---------------------------------------------------------------- resultado
vizinhanca = poligono([(696200, 7466680), (696350, 7466680), (696350, 7466800), (696200, 7466800)])
resultado = dict(
    fonte=dict(nome="Modelo Digital de Terreno para Niterói, 2019", orgao="Prefeitura Municipal de Niterói",
               url="https://zenodo.org/records/15608807", licenca="CC BY 4.0", consulta="26/12/2026", pixel_m=2),
    lote=dict(area=round(A), z_min=round(float(zl.min()), 1), z_max=round(float(zl.max()), 1),
              decl_media=round(float(sl.mean())), decl_mediana=round(float(np.median(sl))), decl_max=round(float(sl.max()))),
    areas={k: round(g.GetArea()) for k, g in zip(["baixa", "alta", "recuos", "app"], [q[1] for q in quadro])},
    pct={k: round(100 * g.GetArea() / A, 1) for k, g in zip(["baixa", "alta", "recuos", "app"], [q[1] for q in quadro])},
    melhor=dict(maior_mancha=round(maiores[0]), manchas=len([a for a in maiores if a >= 20]),
                faixa_total=[round(min(v[0] for v in variantes)), round(max(v[0] for v in variantes))],
                faixa_maior=[round(min(v[1] for v in variantes)), round(max(v[1] for v in variantes))]),
    graus=dict(acima25_m2=round(g25.GetArea()), acima45_m2=round(g45.GetArea()),
               app_acima45_m2=round(g45.Intersection(app).GetArea()), app_acima25_m2=round(g25.Intersection(app).GetArea())),
    casa=casa, casa_antes_no_mdt=casa_antes,
    vagas=dict(cota=VAGAS["cota"], lado=L, centro=[float(pc[0]), float(pc[1])], ang=ang_v, z_rua=round(z_rua, 2),
               rampa_comp=round(rampa_comp, 1), rampa_pct=round(100 * (VAGAS["cota"] - z_rua) / rampa_comp), **vagas_obra),
    passarela=passarela, agua=agua, corte=corte,
    geo=dict(
        lote=VERT,
        quadro={k: poligonos_json(g) for k, g in zip(["baixa", "alta", "recuos", "app"], [q[1] for q in quadro])},
        envelope=poligonos_json(envelope),
        casa=poligonos_json(casa_g), vagas=poligonos_json(vagas_g), rampa=poligonos_json(rampa_g),
        passarela=poligonos_json(passarela_g),
        ruas_eixo=[l for g in ler("ruas") for l in linhas_json(g.Intersection(vizinhanca)) if len(l) > 1],
        ruas_faixa=[p for g in ler("ruas_faixa") for p in poligonos_json(g.Intersection(vizinhanca))],
        edificacoes=[p for g in ler("edificacoes") if g.Intersects(vizinhanca) for p in poligonos_json(g)],
        curvas=[dict(cota=c, pts=l) for c, g in curvas for l in linhas_json(g.Intersection(vizinhanca)) if len(l) > 1],
    ),
)
del resultado["corte"]["corte_m"]
SAIDA_JSON.parent.mkdir(parents=True, exist_ok=True)
SAIDA_JSON.write_text(json.dumps(resultado, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(json.dumps({k: v for k, v in resultado.items() if k not in ("geo", "corte")}, ensure_ascii=False, indent=1, default=str))
print("corte", {k: v for k, v in corte.items() if k not in ("y", "z")})
print("perfil", list(zip(corte["y"][::4], corte["z"][::4])))
