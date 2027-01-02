# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: altura do terreno acima do leito (HAND), triagem não validada.

Uso (depois do hidro_jm_1 e do 0c, antes do 5): python-qgis-ltr.bat -P -s hidro_jm_4b_altura_leito.py PASTA_RECORTES
Lê o MDT de 5 m e as grades D8 de PASTA_RECORTES/trabalho, as vias e a hidrografia do SIGeo.
Grava os dados do modelo 3D (3d/dados.js), o resumo com o teste (geoprocessamento/dados/hidro_jm_altura_leito.json)
e as duas camadas do projeto QGIS (altura acima do leito e ruas citadas).
"""
import base64, json, math, sys
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions(); ogr.UseExceptions()
AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
REC = Path(sys.argv[1])
EST = RAIZ / "estudos/hidrologia-joao-mendes"
DADOS = EST / "qgis/dados"
TRAB = REC / "trabalho"
PX = 5.0
LIMIAR_KM2 = 0.5                  # área de contribuição a partir da qual a célula conta como leito
OUTROS_LIMIARES = (0.1, 1.0)      # só para medir a sensibilidade
H_MAX, PASSO_H = 5.0, 0.1


def ler(caminho):
    ds = gdal.Open(str(caminho))
    return ds.ReadAsArray(), ds.GetGeoTransform()


Z, GT = ler(TRAB / "mdt_5m.tif")
Z = Z.astype("float64"); Z[Z == -9999] = np.nan
D = np.abs(ler(TRAB / "dirq.tif")[0].astype("int32"))
ACC = np.abs(ler(TRAB / "accq.tif")[0])
BACIA = ler(TRAB / "bacq.tif")[0] == 1
NY, NX = Z.shape
assert D.shape == ACC.shape == BACIA.shape == Z.shape

# r.watershed: 1 = NE, 2 = N, ... sentido anti-horário, 8 = L
PASSO = {1: (-1, 1), 2: (-1, 0), 3: (-1, -1), 4: (0, -1), 5: (1, -1), 6: (1, 0), 7: (1, 1), 8: (0, 1)}
jus = np.full(NY * NX, -1, dtype=np.int64)
for d, (dr, dc) in PASSO.items():
    r, c = np.nonzero(D == d)
    rr, cc = r + dr, c + dc
    ok = (rr >= 0) & (rr < NY) & (cc >= 0) & (cc < NX)
    jus[r[ok] * NX + c[ok]] = rr[ok] * NX + cc[ok]


def hand(limiar_km2):
    """Cota da célula menos a cota da primeira célula de leito no caminho D8."""
    zf = Z.ravel()
    leito = ACC.ravel() >= limiar_km2 * 1e6 / (PX * PX)
    base = np.full(NY * NX, np.nan)
    feito = np.zeros(NY * NX, dtype=bool)
    base[leito] = zf[leito]; feito[leito] = True
    jl = jus.tolist()
    for i in np.flatnonzero(BACIA.ravel()).tolist():
        if feito[i]:
            continue
        caminho, j = [], i
        while j >= 0 and not feito[j]:
            caminho.append(j); feito[j] = True
            j = jl[j]
        v = base[j] if j >= 0 else np.nan
        base[caminho] = v
    h = np.clip(zf - base, 0, None).reshape(NY, NX)
    h[~BACIA] = np.nan
    return h


HAND = hand(LIMIAR_KM2)


def rasterizar(arquivo, toque=True):
    srs = osr.SpatialReference(); srs.ImportFromEPSG(31983)
    m = gdal.GetDriverByName("MEM").Create("", NX, NY, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT); m.SetProjection(srs.ExportToWkt())
    ds = ogr.Open(str(arquivo))
    gdal.RasterizeLayer(m, [1], ds.GetLayer(0), burn_values=[1], options=["ALL_TOUCHED=TRUE"] if toque else [])
    return m.ReadAsArray().astype(bool)


# km de vias: pontos a cada 2,5 m sobre os eixos, dentro da bacia
amostras_h, amostras_km = [], []
ds_vias = ogr.Open(str(REC / "sigeo/logradouros_sigeo.geojson"))
for f in ds_vias.GetLayer(0):
    g = f.geometry()
    if g is None:
        continue
    partes = [g] if g.GetGeometryCount() == 0 else [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())]
    for p in partes:
        pts = [p.GetPoint_2D(i) for i in range(p.GetPointCount())]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            comp = math.hypot(x2 - x1, y2 - y1)
            n = max(1, int(math.ceil(comp / 2.5)))
            for k in range(n):
                t = (k + 0.5) / n
                c = int((x1 + t * (x2 - x1) - GT[0]) // PX)
                r = int((GT[3] - (y1 + t * (y2 - y1))) // -GT[5])
                if 0 <= r < NY and 0 <= c < NX and BACIA[r, c]:
                    amostras_h.append(HAND[r, c]); amostras_km.append(comp / n / 1000)
amostras_h, amostras_km = np.array(amostras_h), np.array(amostras_km)

area_bacia = float(BACIA.sum()) * PX * PX / 1e6
niveis = [round(i * PASSO_H, 1) for i in range(int(H_MAX / PASSO_H) + 1)]
tabela = []
for h in niveis:
    a = float((HAND <= h).sum()) * PX * PX / 1e6 if h > 0 else 0.0
    km = float(amostras_km[amostras_h <= h].sum()) if h > 0 else 0.0
    tabela.append(dict(h=h, km2=round(a, 3), pct=round(100 * a / area_bacia, 1), vias_km=round(km, 1)))

sens = {}
for lim in (OUTROS_LIMIARES[0], LIMIAR_KM2, OUTROS_LIMIARES[1]):
    m = HAND if lim == LIMIAR_KM2 else hand(lim)
    sens[str(lim)] = {str(h): round(float((m <= h).sum()) * PX * PX / 1e6, 2) for h in (1.0, 2.0, 3.0)}

# ------------------------------------------------------------ recorte na bacia
linhas, colunas = np.nonzero(BACIA)
r0, r1, c0, c1 = linhas.min() - 2, linhas.max() + 3, colunas.min() - 2, colunas.max() + 3
z, b, h = Z[r0:r1, c0:c1], BACIA[r0:r1, c0:c1], HAND[r0:r1, c0:c1]
ny, nx = b.shape

# textura: hipsometria + sombreado + vias + rios
sombra = ler(DADOS / "sombreado.tif")[0]
assert sombra.shape == Z.shape
sombra = sombra[r0:r1, c0:c1].astype("float64") / 255
cotas = [0, 5, 20, 60, 150, 300, 450]
cores = [(112, 128, 104), (130, 146, 112), (122, 140, 100), (104, 120, 84), (132, 122, 92), (150, 134, 112), (190, 182, 170)]
zz = np.nan_to_num(z)
rgb = np.stack([np.interp(zz, cotas, [c[i] for c in cores]) for i in range(3)])
rgb *= 0.35 + 0.95 * sombra
vias = rasterizar(REC / "sigeo/logradouros_sigeo.geojson", toque=False)[r0:r1, c0:c1]
rios = rasterizar(REC / "sigeo/hidrografia_sigeo.geojson")[r0:r1, c0:c1]
for mascara, cor, peso in ((vias, (236, 232, 222), 0.55), (rios, (70, 190, 235), 0.9)):
    for i in range(3):
        rgb[i][mascara] = rgb[i][mascara] * (1 - peso) + cor[i] * peso
rgb = np.clip(rgb, 0, 255).astype("uint8")


def png(bandas):
    mem = gdal.GetDriverByName("MEM").Create("", bandas.shape[2], bandas.shape[1], bandas.shape[0], gdal.GDT_Byte)
    for i, banda in enumerate(bandas):
        mem.GetRasterBand(i + 1).WriteArray(banda)
    gdal.GetDriverByName("PNG").CreateCopy("/vsimem/t.png", mem)
    f = gdal.VSIFOpenL("/vsimem/t.png", "rb")
    dados = gdal.VSIFReadL(1, gdal.VSIStatL("/vsimem/t.png").size, f)
    gdal.VSIFCloseL(f); gdal.Unlink("/vsimem/t.png")
    return "data:image/png;base64," + base64.b64encode(bytes(dados)).decode()


# HAND em decímetros (255 = fora da bacia; 254 = 25,4 m ou mais). Arredonda para cima: cor = tabela.
hb = np.full(b.shape, 255, dtype="uint8")
val = b & np.isfinite(h)
hb[val] = np.minimum(np.ceil(h[val] * 10 - 1e-6), 254).astype("uint8")
hb[b & ~np.isfinite(h)] = 254

# malha a cada 10 m: cota em decímetros, 65535 = fora
zm, bm = z[::2, ::2], b[::2, ::2] & np.isfinite(z[::2, ::2])
cota = np.full(bm.shape, 65535, dtype="<u2")
cota[bm] = np.clip(np.round(zm[bm] * 10), 0, 65534).astype("uint16")

saida = dict(
    nx=nx, ny=ny, px=PX, mnx=int(bm.shape[1]), mny=int(bm.shape[0]), mpx=2 * PX,
    cota=base64.b64encode(cota.tobytes()).decode(),
    hand=png(hb[None, :, :]), textura=png(rgb),
    tabela=tabela, area_bacia_km2=round(area_bacia, 2), limiar_km2=LIMIAR_KM2, sensibilidade=sens,
)
# ------------------------------------------------------------ pontos registrados nas fontes (hidro_jm_0c)
maps = {lim: (HAND if lim == LIMIAR_KM2 else hand(lim)) for lim in (OUTROS_LIMIARES[0], LIMIAR_KM2, OUTROS_LIMIARES[1])}
vias_bacia = rasterizar(REC / "sigeo/logradouros_sigeo.geojson", toque=False) & BACIA
yy, xx = np.mgrid[0:BACIA.shape[0], 0:BACIA.shape[1]]
x_cel, y_cel = GT[0] + (xx + 0.5) * PX, GT[3] - (yy + 0.5) * PX

ds = ogr.Open(str(DADOS / "ocorrencias.gpkg"))
yy, xx = np.mgrid[0:BACIA.shape[0], 0:BACIA.shape[1]]
x_cel, y_cel = GT[0] + (xx + 0.5) * PX, GT[3] - (yy + 0.5) * PX

pontos = []
for f in ds.GetLayer(0):
    p = f.geometry()
    x, y = p.GetX(), p.GetY()
    c, r = int((x - GT[0]) // PX), int((GT[3] - y) // PX)
    viz = (np.hypot(x_cel - x, y_cel - y) <= 25) & BACIA
    reg = dict(codigo=f["codigo"], nome=f["nome"], col=c - int(c0), lin=r - int(r0), limiares={})
    for lim, h in maps.items():
        v = float(h[r, c])
        reg["limiares"][str(lim)] = dict(
            hand_m=round(v, 2),
            min25_m=round(float(np.nanmin(h[viz])), 2), max25_m=round(float(np.nanmax(h[viz])), 2),
            # quanto das ruas e da bacia fica tão baixo quanto o ponto (o que o acaso acertaria)
            ruas_ate_pct=round(float(100 * (h[vias_bacia] <= v).mean()), 1),
            bacia_ate_pct=round(float(100 * (h[BACIA] <= v).mean()), 1))
    pontos.append(reg)
    print(json.dumps(reg, ensure_ascii=False))


# ------------------------------------------------------------ ruas citadas como alagadas
# Regra, fixada antes de olhar o resultado:
#  - entra a rua que um veículo de imprensa ou documento oficial cita como alagada por chuva e que tem
#    pelo menos 100 m dentro da bacia (comentário de leitor e vazamento de adutora ficam de fora);
#  - a medida é a parte da extensão da rua com altura até 1, 2 e 3 m;
#  - o acaso é sorteado entre as ruas da bacia, e de novo só entre as ruas da planície (cota mediana < 20 m).
CITADAS = {
    ("Rua", "São Sebastião"): [
        ("Coluna do Gilson", "2016-01-18", "https://colunadogilson.com.br/engenho-do-mato-vira-um-rio-quando-chove-forte/"),
        ("Coluna do Gilson", "2023-01-06", "https://colunadogilson.com.br/chuva-inunda-ruas-de-niteroi-e-isola-bairros-da-regiao-oceanica/"),
        ("A Seguir Niterói", "2023-01-09", "https://aseguirniteroi.com.br/noticias/chuva-deixa-engenho-do-mato-na-lama-em-niteroi/")],
    ("Rua", "Bertha Motta Vieira"): [
        ("A Seguir Niterói", "2023-01-06", "https://aseguirniteroi.com.br/noticias/niteroi-sob-chuva/")],
    ("Avenida", "Irene Lopes Sodré"): [
        ("A Seguir Niterói", "2023-01-09", "https://aseguirniteroi.com.br/noticias/chuva-deixa-engenho-do-mato-na-lama-em-niteroi/")],
    ("Rua", "56"): [
        ("Folha do Leste (alagamento com esgoto)", "2023-10-26", "https://folhadoleste.com.br/esgotos-de-niteroi-emporcalham-rua-na-regiao-oceanica-2/")],
    # Maravista III: a fonte atribui o alagamento ao rio da Vala; só entra se a rua estiver dentro da bacia
    ("Rua", "Maria Izabel Bolckau"): [
        ("O Globo", "2016-05-19", "https://oglobo.globo.com/rio/bairros/contaminacao-alagamentos-constantes-no-maravista-em-itaipu-19338391"),
        ("Folha do Leste", "2023-10-30", "https://folhadoleste.com.br/regiao-oceanica-moradores-do-maravista-temem-alagamentos-no-verao-e-cobram-acoes/")],
    ("Rua", "Geremias de Mattos Fontes"): [("Folha do Leste", "2023-10-30", "idem")],
    ("Rua", "Mercedes Ayres Neves"): [("Folha do Leste", "2023-10-30", "idem")],
    ("Rua", "Doutor Cícero Barreto"): [("Folha do Leste", "2023-10-30", "idem")],
    ("Avenida", "Prefeito Altivo Mendes Linhares"): [("Folha do Leste", "2023-10-30", "idem")],
}
ALTURAS = (1.0, 2.0, 3.0)

# amostras a cada 2,5 m em todas as ruas
ruas = {}
ds = ogr.Open(str(REC / "sigeo/logradouros_sigeo.geojson"))
for f in ds.GetLayer(0):
    geo = f.geometry()
    if geo is None:
        continue
    r_ = ruas.setdefault((f["ST_TYPE"], f["ST_NO"]), dict(cel=[], km=[], total=0.0, linhas=[]))
    partes = [geo] if geo.GetGeometryCount() == 0 else [geo.GetGeometryRef(i) for i in range(geo.GetGeometryCount())]
    for p in partes:
        pts = [p.GetPoint_2D(i) for i in range(p.GetPointCount())]
        trecho = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            comp = math.hypot(x2 - x1, y2 - y1)
            n = max(1, int(math.ceil(comp / 2.5)))
            r_["total"] += comp / 1000
            for k in range(n):
                t = (k + 0.5) / n
                c = int((x1 + t * (x2 - x1) - GT[0]) // PX)
                r = int((GT[3] - (y1 + t * (y2 - y1))) // PX)
                if 0 <= r < BACIA.shape[0] and 0 <= c < BACIA.shape[1] and BACIA[r, c]:
                    r_["cel"].append((r, c)); r_["km"].append(comp / n / 1000)
                    trecho.append((c - int(c0), r - int(r0)))
                elif trecho:
                    r_["linhas"].append(trecho); trecho = []
        if trecho:
            r_["linhas"].append(trecho)

nomes = [k for k, v in ruas.items() if sum(v["km"]) >= 0.1]
km = np.array([sum(ruas[k]["km"]) for k in nomes])
cota_med = np.array([np.median([Z[c] for c in ruas[k]["cel"]]) for k in nomes])
planicie = cota_med < 20


def fracoes(mapa, h):
    return np.array([np.average([mapa[c] <= h for c in ruas[k]["cel"]], weights=ruas[k]["km"]) for k in nomes])


usadas = [k for k in CITADAS if k in nomes]
fora = [k for k in CITADAS if k not in nomes]
idx = [nomes.index(k) for k in usadas]
print("na bacia:", [k[1] for k in usadas])
print("fora do teste (menos de 100 m na bacia):", [(k[1], round(sum(ruas.get(k, {}).get("km", [])), 2)) for k in fora])
print("ruas no sorteio:", len(nomes), "| na planície:", int(planicie.sum()))

rng = np.random.default_rng(1)
result = dict(ruas=[], conjunto=[], fora=[k[1] for k in fora], n_ruas=len(nomes), n_planicie=int(planicie.sum()))
for lim, mapa in maps.items():
    for h in ALTURAS:
        fr = fracoes(mapa, h)
        obs = float(fr[idx].mean())
        linha = dict(limiar=lim, h=h, ruas_citadas_pct=round(100 * obs, 1))
        for rotulo, pool in (("bacia", np.arange(len(nomes))), ("planicie", np.flatnonzero(planicie))):
            sorteio = np.array([fr[rng.choice(pool, len(idx), replace=False)].mean() for _ in range(20000)])
            linha[rotulo] = dict(media_ruas_pct=round(100 * float(fr[pool].mean()), 1),
                                 sorteios_iguais_ou_maiores_pct=round(100 * float((sorteio >= obs - 1e-12).mean()), 1))
        result["conjunto"].append(linha)
        print(json.dumps(linha, ensure_ascii=False))

principal = LIMIAR_KM2
for k, i in zip(usadas, idx):
    reg = dict(tipo=k[0], nome=k[1], km_na_bacia=round(float(km[i]), 2), cota_mediana_m=round(float(cota_med[i]), 1),
               fontes=CITADAS[k])
    for h in ALTURAS:
        fr = fracoes(maps[principal], h)
        reg[f"ate_{h:.0f}m_pct"] = round(100 * float(fr[i]))
        reg[f"posicao_{h:.0f}m_planicie_pct"] = round(100 * float((fr[planicie] < fr[i]).mean()))
    result["ruas"].append(reg)
    print(json.dumps({a: b for a, b in reg.items() if a != "fontes"}, ensure_ascii=False))


# ------------------------------------------------------------ saídas
# linhas das ruas citadas, em colunas/linhas da grade de 5 m do recorte
saida["pontos"] = pontos
saida["ruas"] = [dict(nome=f"{k[0]} {k[1]}", linhas=[t[::4] + [t[-1]] for t in ruas[k]["linhas"] if len(t) > 1]) for k in usadas]
c2 = next(x for x in result["conjunto"] if x["limiar"] == principal and x["h"] == 2.0)
saida["teste"] = dict(n=len(usadas), citadas=c2["ruas_citadas_pct"], bacia=c2["bacia"]["media_ruas_pct"],
                      planicie=c2["planicie"]["media_ruas_pct"], sorteios=c2["planicie"]["sorteios_iguais_ou_maiores_pct"])
(EST / "3d/dados.js").write_text("window.DADOS=" + json.dumps(saida, separators=(",", ":")) + ";\n", encoding="utf-8")

resumo = dict(limiar_km2=LIMIAR_KM2, area_bacia_km2=saida["area_bacia_km2"], tabela=tabela, sensibilidade=sens,
              pontos=pontos, **result)
(AQUI / "dados/hidro_jm_altura_leito.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8",
                                                       newline="\n")

# camadas do projeto QGIS (o passo 5 só dá o estilo e monta a prancha)
srs = osr.SpatialReference(); srs.ImportFromEPSG(31983)
d = gdal.GetDriverByName("GTiff").Create(str(DADOS / "altura_acima_leito_hand_m.tif"), HAND.shape[1], HAND.shape[0], 1,
                                          gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
d.SetGeoTransform(GT); d.SetProjection(srs.ExportToWkt())
banda = d.GetRasterBand(1); banda.SetNoDataValue(-9999)
banda.WriteArray(np.where(np.isfinite(HAND), HAND, -9999))
d.SetMetadata({"METODO": f"HAND sobre D8 (GRASS); leito = area de drenagem >= {LIMIAR_KM2} km2. Triagem, nao validada.",
               "FONTE": "Prefeitura de Niteroi - MDT 2019 (Zenodo 15608807), CC BY 4.0; reamostrado a 5 m"})
d = None

ds_bacia = ogr.Open(str(DADOS / "bacia_mdt.gpkg"))
feicao = ds_bacia.GetLayer(0).GetNextFeature()
bacia_g = feicao.geometry().Clone()
destino = DADOS / "ruas_citadas_alagamento.gpkg"
if destino.exists():
    destino.unlink()
gpkg = ogr.GetDriverByName("GPKG").CreateDataSource(str(destino))
camada = gpkg.CreateLayer("ruas_citadas", srs, ogr.wkbUnknown)
for campo in ("nome", "fontes", "consulta"):
    camada.CreateField(ogr.FieldDefn(campo, ogr.OFTString))
ds_ruas = ogr.Open(str(REC / "sigeo/logradouros_sigeo.geojson"))
camada_vias = ds_ruas.GetLayer(0)
for rua in result["ruas"]:
    geoms = ogr.Geometry(ogr.wkbMultiLineString)
    camada_vias.ResetReading()
    for f in camada_vias:
        if (f["ST_TYPE"], f["ST_NO"]) == (rua["tipo"], rua["nome"]) and f.geometry() is not None:
            i = f.geometry().Intersection(bacia_g)
            if i is None or i.IsEmpty():
                continue
            i.FlattenTo2D()
            for p in ([i] if i.GetGeometryCount() == 0 else [i.GetGeometryRef(k) for k in range(i.GetGeometryCount())]):
                geoms.AddGeometry(p)
    f = ogr.Feature(camada.GetLayerDefn()); f.SetGeometry(geoms)
    f.SetField("nome", f"{rua['tipo']} {rua['nome']}")
    f.SetField("fontes", " | ".join(f"{v_}, {dt}: {u}" for v_, dt, u in rua["fontes"]))
    f.SetField("consulta", "2027-01-01")
    camada.CreateFeature(f)
gpkg = None
print("altura acima do leito: dados.js", round((EST / "3d/dados.js").stat().st_size / 1e6, 2), "MB")
