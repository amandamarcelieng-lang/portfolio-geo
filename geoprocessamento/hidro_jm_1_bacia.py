# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: delimitação pelo MDT (GRASS) e morfometria.

Uso (dentro do GRASS):
  grass85.bat --tmp-project EPSG:31983 --exec python hidro_jm_1_bacia.py MDT_2M.tif PASTA_RECORTES
MDT: Prefeitura de Niterói, 2019, https://zenodo.org/records/15608807 (CC BY 4.0).
Grava estudos/hidrologia-joao-mendes/qgis/dados/ e geoprocessamento/dados/hidro_jm_resultados.json.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import grass.script as gs
from osgeo import gdal, ogr, osr

gdal.UseExceptions(); ogr.UseExceptions()
MDT, REC = sys.argv[1], Path(sys.argv[2])
RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "estudos/hidrologia-joao-mendes/qgis/dados"
DADOS.mkdir(parents=True, exist_ok=True)
TMP = REC / "trabalho"
TMP.mkdir(exist_ok=True)
SAIDA = RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json"
PX = 5.0
QUEIMA = 5.0            # m rebaixados sobre a hidrografia oficial, para atravessar pontes e bueiros
LIMIAR_KM2 = 0.05       # área mínima de contribuição para um trecho virar canal
SRS = osr.SpatialReference(); SRS.ImportFromEPSG(31983)


def ler(caminho):
    ds = ogr.Open(str(caminho))
    camada = ds.GetLayer(0)
    return [(f.items(), f.geometry().Clone()) for f in camada if f.geometry() is not None]


oficial = next(g for a, g in ler(REC / "sigeo/sub_bacias_sigeo.geojson") if "Mendes" in a["BACIAS"])
oficial.FlattenTo2D()
hidro = ler(REC / "sigeo/hidrografia_sigeo.geojson")
x0, x1, y0, y1 = oficial.GetEnvelope()
cx = (math.floor((x0 - 1200) / PX) * PX, math.floor((y0 - 1200) / PX) * PX,
      math.ceil((x1 + 1200) / PX) * PX, math.ceil((y1 + 1200) / PX) * PX)

# ------------------------------------------------------------ relevo a 5 m
mdt5 = str(TMP / "mdt_5m.tif")
gdal.Warp(mdt5, MDT, outputBounds=cx, xRes=PX, yRes=PX, resampleAlg="average", dstNodata=-9999,
          outputType=gdal.GDT_Float32, creationOptions=["COMPRESS=DEFLATE"])
ds = gdal.Open(mdt5)
GT, NY, NX = ds.GetGeoTransform(), ds.RasterYSize, ds.RasterXSize
Z = ds.ReadAsArray().astype("float64")
Z[Z == -9999] = np.nan


def mascara(geometrias):
    m = gdal.GetDriverByName("MEM").Create("", NX, NY, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT); m.SetProjection(SRS.ExportToWkt())
    v = ogr.GetDriverByName("MEM").CreateDataSource("v")
    camada = v.CreateLayer("g", SRS)
    for g in geometrias:
        f = ogr.Feature(camada.GetLayerDefn()); f.SetGeometry(g); camada.CreateFeature(f)
    gdal.RasterizeLayer(m, [1], camada, burn_values=[1], options=["ALL_TOUCHED=TRUE"])
    return m.ReadAsArray().astype(bool)


def gravar(nome, matriz, tipo=gdal.GDT_Float32, nd=-9999):
    caminho = str(nome)
    d = gdal.GetDriverByName("GTiff").Create(caminho, NX, NY, 1, tipo, ["COMPRESS=DEFLATE"])
    d.SetGeoTransform(GT); d.SetProjection(SRS.ExportToWkt())
    b = d.GetRasterBand(1); b.SetNoDataValue(nd)
    b.WriteArray(np.where(np.isfinite(matriz), matriz, nd))
    d.SetMetadata({"FONTE": "Prefeitura de Niteroi - MDT 2019 (Zenodo 15608807), CC BY 4.0; reamostrado a 5 m"})
    return caminho


rios_mask = mascara([g for _, g in hidro])
gravar(TMP / "mdt_queimado.tif", np.where(rios_mask, Z - QUEIMA, Z))

gs.run_command("r.in.gdal", input=mdt5, output="mdt", quiet=True, flags="o")
gs.run_command("r.in.gdal", input=str(TMP / "mdt_queimado.tif"), output="mdtq", quiet=True, flags="o")
gs.run_command("g.region", raster="mdt")

# ------------------------------------------------------------ foz: extremo de jusante do rio João Mendes
pontas = []
for a, g in hidro:
    if a["NOME"] != "Rio João Mendes":
        continue
    partes = [g] if g.GetGeometryName() == "LINESTRING" else [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())]
    for p in partes:
        pontas += [p.GetPoint_2D(0), p.GetPoint_2D(p.GetPointCount() - 1)]
agua = [g for a, g in ler(REC / "sigeo/uso_solo_sigeo.geojson") if a["Uso_do_Sol"] == "Corpo hídrico" and g.GetArea() > 5e5]


def dist_agua(p):
    pt = ogr.Geometry(ogr.wkbPoint); pt.AddPoint_2D(*p)
    return min(pt.Distance(g) for g in agua)


foz_rio = min(pontas, key=dist_agua)
dist_foz = dist_agua(foz_rio)


def delimitar(elev, sufixo):
    """D8 (r.watershed, busca A*, sem preencher depressões) e bacia a montante da foz."""
    gs.run_command("r.watershed", flags="sa", elevation=elev, accumulation="acc" + sufixo,
                   drainage="dir" + sufixo, threshold=1000, memory=2000, quiet=True)
    gs.run_command("r.out.gdal", input="acc" + sufixo, output=str(TMP / f"acc{sufixo}.tif"), format="GTiff",
                   createopt="COMPRESS=DEFLATE", type="Float64", flags="cf", quiet=True, overwrite=True)
    acc = gdal.Open(str(TMP / f"acc{sufixo}.tif")).ReadAsArray()
    # encaixa o exutório na célula de maior acumulação a até 40 m do extremo do rio
    c, r = int((foz_rio[0] - GT[0]) / PX), int((GT[3] - foz_rio[1]) / PX)
    j = 8
    janela = acc[r - j:r + j + 1, c - j:c + j + 1]
    dr, dc = np.unravel_index(np.nanargmax(janela), janela.shape)
    x = GT[0] + (c - j + dc + 0.5) * PX
    y = GT[3] - (r - j + dr + 0.5) * PX
    gs.run_command("r.water.outlet", input="dir" + sufixo, output="bac" + sufixo, coordinates=(x, y), quiet=True)
    gs.run_command("r.out.gdal", input="bac" + sufixo, output=str(TMP / f"bac{sufixo}.tif"), format="GTiff",
                   createopt="COMPRESS=DEFLATE", type="Int16", nodata=0, flags="f", quiet=True, overwrite=True)
    b = gdal.Open(str(TMP / f"bac{sufixo}.tif")).ReadAsArray() == 1
    return b, acc, (x, y)


bacia, acc, exutorio = delimitar("mdtq", "q")
bacia_sem, _, _ = delimitar("mdt", "s")
of_mask = mascara([oficial]) & np.isfinite(Z)


def comparar(b):
    inter = (b & of_mask).sum()
    return dict(area_km2=round(float(b.sum()) * PX * PX / 1e6, 3),
                sobreposicao_iou=round(float(inter / (b | of_mask).sum()), 3),
                dentro_do_oficial_pct=round(float(100 * inter / b.sum()), 1),
                oficial_coberto_pct=round(float(100 * inter / of_mask.sum()), 1))


cmp_q, cmp_s = comparar(bacia), comparar(bacia_sem)
print("com hidrografia gravada:", cmp_q)
print("sem gravar:", cmp_s)
print("oficial (geometria):", round(oficial.GetArea() / 1e6, 3))


def vetorizar(matriz_bool, arquivo, camada):
    m = gdal.GetDriverByName("MEM").Create("", NX, NY, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT); m.SetProjection(SRS.ExportToWkt())
    m.GetRasterBand(1).WriteArray(matriz_bool.astype("uint8"))
    mem = ogr.GetDriverByName("MEM").CreateDataSource("v")
    lyr = mem.CreateLayer("p", SRS, ogr.wkbPolygon)
    gdal.Polygonize(m.GetRasterBand(1), m.GetRasterBand(1), lyr, -1)
    maior = max((f.geometry().Clone() for f in lyr), key=lambda g: g.GetArea())
    escrever(arquivo, camada, ogr.wkbPolygon, [(maior, {})])
    return maior


def escrever(arquivo, camada, tipo, feicoes, campos=()):
    caminho = DADOS / arquivo
    if caminho.exists():
        caminho.unlink()
    d = ogr.GetDriverByName("GPKG").CreateDataSource(str(caminho))
    l = d.CreateLayer(camada, SRS, tipo)
    for nome, t in campos:
        l.CreateField(ogr.FieldDefn(nome, t))
    for g, atr in feicoes:
        f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(g)
        for k, v in atr.items():
            f.SetField(k, v)
        l.CreateFeature(f)
    d = None


poli = vetorizar(bacia, "bacia_mdt.gpkg", "bacia")
poli_of = oficial.Clone()
escrever("bacia_oficial_sigeo.gpkg", "bacia_oficial", ogr.wkbUnknown, [(poli_of, {})])
pt = ogr.Geometry(ogr.wkbPoint); pt.AddPoint_2D(*exutorio)
escrever("exutorio.gpkg", "exutorio", ogr.wkbPoint, [(pt, {})])

# ------------------------------------------------------------ morfometria
area = float(bacia.sum()) * PX * PX / 1e6
borda = poli.GetGeometryRef(0)
# perímetro depende da resolução: o contorno é generalizado em 30 m antes de medir
perim = poli.SimplifyPreserveTopology(30).GetGeometryRef(0).Length() / 1000


def hidro_dentro(alvo, nome=None):
    total, geoms = 0.0, []
    for a, g in hidro:
        if nome and a["NOME"] != nome:
            continue
        i = g.Intersection(alvo)
        if i and not i.IsEmpty():
            total += i.Length(); geoms.append((i, {"nome": a["NOME"].strip()}))
    return total / 1000, geoms


folga = poli.Buffer(10)
l_hidro, g_hidro = hidro_dentro(folga)
escrever("hidrografia_bacia.gpkg", "hidrografia", ogr.wkbUnknown, g_hidro, [("nome", ogr.OFTString)])
l_jm = hidro_dentro(folga, "Rio João Mendes")[0]

# declividade (Horn) e sombreado
gravar(DADOS / "mdt_bacia_5m.tif", np.where(bacia, Z, np.nan))
gravar(TMP / "mdt_contexto.tif", Z)
gdal.DEMProcessing(str(TMP / "decl.tif"), str(TMP / "mdt_contexto.tif"), "slope", slopeFormat="percent", computeEdges=True)
S = gdal.Open(str(TMP / "decl.tif")).ReadAsArray().astype("float64")
S[S < 0] = np.nan
gravar(DADOS / "declividade_pct.tif", np.where(bacia, S, np.nan))
gdal.DEMProcessing(str(DADOS / "sombreado.tif"), str(TMP / "mdt_contexto.tif"), "hillshade", computeEdges=True,
                   zFactor=2.0, multiDirectional=True, creationOptions=["COMPRESS=DEFLATE"])

z = Z[bacia & np.isfinite(Z)]
s = S[bacia & np.isfinite(S)]
classes = [("0–3 (plano)", 0, 3), ("3–8 (suave ondulado)", 3, 8), ("8–20 (ondulado)", 8, 20),
           ("20–45 (forte ondulado)", 20, 45), ("45–75 (montanhoso)", 45, 75), ("> 75 (escarpado)", 75, 1e9)]
decl_classes = [dict(classe=n, pct=round(float(100 * ((s >= a) & (s < b)).mean()), 1)) for n, a, b in classes]
niveis = np.linspace(0, 1, 21)
hipso = [dict(area_acima_pct=round(float(100 * (z > np.percentile(z, 0) + f * (z.max() - z.min())).mean()), 1),
              altura_relativa=round(float(f), 2)) for f in niveis]

# ------------------------------------------------------------ talvegue: caminho D8 mais longo até o exutório
gs.run_command("r.out.gdal", input="dirq", output=str(TMP / "dirq.tif"), format="GTiff", type="Int16",
               nodata=-32768, createopt="COMPRESS=DEFLATE", flags="f", quiet=True, overwrite=True)
D = gdal.Open(str(TMP / "dirq.tif")).ReadAsArray()
# r.watershed: 1 = NE, 2 = N, ... sentido anti-horário, 8 = L
PASSO = {1: (-1, 1), 2: (-1, 0), 3: (-1, -1), 4: (0, -1), 5: (1, -1), 6: (1, 0), 7: (1, 1), 8: (0, 1)}
idx = np.flatnonzero(bacia.ravel())
jus = {}
for i in idx:
    r, c = divmod(int(i), NX)
    d = abs(int(D[r, c]))
    if d in PASSO:
        rr, cc = r + PASSO[d][0], c + PASSO[d][1]
        if 0 <= rr < NY and 0 <= cc < NX and bacia[rr, cc]:
            jus[int(i)] = rr * NX + cc
ce, le = int((exutorio[0] - GT[0]) / PX), int((GT[3] - exutorio[1]) / PX)
saida_i = le * NX + ce
jus.pop(saida_i, None)
mont = {}
for a, b in jus.items():
    mont.setdefault(b, []).append(a)
comp = {saida_i: 0.0}
pilha = [saida_i]
while pilha:
    i = pilha.pop()
    for m in mont.get(i, []):
        diag = (abs(m // NX - i // NX) == 1) and (abs(m % NX - i % NX) == 1)
        comp[m] = comp[i] + PX * (math.sqrt(2) if diag else 1.0)
        pilha.append(m)
print("células que chegam ao exutório:", len(comp), "de", len(idx))
topo = max(comp, key=comp.get)
caminho = [topo]
while caminho[-1] != saida_i:
    caminho.append(jus[caminho[-1]])


def xy(i):
    r, c = divmod(i, NX)
    return GT[0] + (c + 0.5) * PX, GT[3] - (r + 0.5) * PX


linha = ogr.Geometry(ogr.wkbLineString)
for i in caminho:
    linha.AddPoint_2D(*xy(i))
linha = linha.Simplify(6)
escrever("talvegue.gpkg", "talvegue", ogr.wkbLineString, [(linha, {})])
L = comp[topo] / 1000
dist = np.array([comp[i] for i in caminho])[::-1]          # do exutório para a cabeceira
cota = np.array([Z[divmod(i, NX)] for i in caminho])[::-1]
cota = np.maximum.accumulate(np.where(np.isfinite(cota), cota, 0.0))   # perfil sem contradeclive
z10, z85 = np.interp([0.10 * dist[-1], 0.85 * dist[-1]], dist, cota)
s1085 = (z85 - z10) / (0.75 * dist[-1])
s_media = (cota[-1] - cota[0]) / dist[-1]
perfil = [[round(float(d) / 1000, 3), round(float(c), 2)] for d, c in zip(dist[::10], cota[::10])]
perfil.append([round(float(dist[-1]) / 1000, 3), round(float(cota[-1]), 2)])

# ------------------------------------------------------------ rede extraída do MDT
gs.run_command("r.stream.extract", elevation="mdtq", threshold=int(LIMIAR_KM2 * 1e6 / (PX * PX)), stream_raster="canais",
               stream_vector="canais_v", memory=2000, quiet=True)
gs.run_command("v.out.ogr", input="canais_v", output=str(TMP / "canais.gpkg"), format="GPKG", type="line",
               flags="s", quiet=True, overwrite=True)
canais = [(g.Intersection(folga), {}) for _, g in ler(TMP / "canais.gpkg")]
canais = [(g, a) for g, a in canais if g and not g.IsEmpty()]
escrever("canais_mdt.gpkg", "canais", ogr.wkbUnknown, canais)
l_canais = sum(g.Length() for g, _ in canais) / 1000

# ------------------------------------------------------------ tempo de concentração (sem CN; SCS lag entra no passo 3)
A, Lm, S_ = area, L * 1000, s1085
tc = {
    "Kirpich": 0.0195 * Lm ** 0.77 * S_ ** -0.385 / 60,
    "Ventura": 0.127 * math.sqrt(A / S_),
    "Dooge": 21.88 * A ** 0.41 * S_ ** -0.17 / 60,
}

res = dict(
    mdt=dict(celula_m=PX, queima_m=QUEIMA, limiar_canais_km2=LIMIAR_KM2),
    oficial=dict(area_geometria_km2=round(oficial.GetArea() / 1e6, 3), area_atributo_km2=14.86),
    delimitacao=dict(com_hidrografia=cmp_q, sem_hidrografia=cmp_s, exutorio=[round(v, 1) for v in exutorio],
                     distancia_rio_lagoa_m=round(dist_foz, 1)),
    morfometria=dict(
        area_km2=round(area, 2), perimetro_km=round(perim, 2),
        kc=round(0.282 * perim / math.sqrt(area), 2), kf=round(area / L ** 2, 2),
        cota_min_m=round(float(z.min()), 1), cota_max_m=round(float(z.max()), 1),
        cota_media_m=round(float(z.mean()), 1), cota_mediana_m=round(float(np.median(z)), 1),
        decl_media_pct=round(float(s.mean()), 1), decl_mediana_pct=round(float(np.median(s)), 1),
        talvegue_km=round(L, 2), decl_talvegue_media_m_m=round(float(s_media), 4), decl_talvegue_1085_m_m=round(float(s1085), 4),
        hidrografia_sigeo_km=round(l_hidro, 2), rio_joao_mendes_km=round(l_jm, 2),
        dd_sigeo_km_km2=round(l_hidro / area, 2), canais_mdt_km=round(l_canais, 2), dd_mdt_km_km2=round(l_canais / area, 2),
    ),
    declividade_classes=decl_classes, hipsometria=hipso, perfil=perfil,
    tc_h={k: round(float(v), 2) for k, v in tc.items()},
)
SAIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res["morfometria"], ensure_ascii=False, indent=1))
print("tc (h):", res["tc_h"])
print("foz do rio a", res["delimitacao"]["distancia_rio_lagoa_m"], "m da lagoa")
