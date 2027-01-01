# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: cobertura, grupos hidrológicos de solo e número da curva (CN).

Uso (Python do QGIS): python-qgis-ltr.bat -P -s hidro_jm_2_cn.py PASTA_RECORTES WORLDCOVER.tif
Fontes: SIGeo Niterói (uso do solo, 2023), Embrapa Solos (1:250.000), ESA WorldCover 2021 v200 (CC BY 4.0),
MapBiomas Coleção 11, anos 1985 e 2024 (CC BY 4.0; recortes feitos por hidro_jm_0b_mapbiomas.py),
USDA NRCS TR-55 (1986) para o CN e Sartori et al. (2005) para o grupo hidrológico.
"""
import json, sys
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions(); ogr.UseExceptions()
REC, WC = Path(sys.argv[1]), sys.argv[2]
RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "estudos/hidrologia-joao-mendes/qgis/dados"
SAIDA = RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json"
res = json.loads(SAIDA.read_text(encoding="utf-8"))

base = gdal.Open(str(DADOS / "mdt_bacia_5m.tif"))
GT, NX, NY = base.GetGeoTransform(), base.RasterXSize, base.RasterYSize
PX = GT[1]
Z = base.ReadAsArray()
BACIA = Z != -9999
SRS = osr.SpatialReference(); SRS.ImportFromEPSG(31983)
CAIXA = (GT[0], GT[3] + GT[5] * NY, GT[0] + GT[1] * NX, GT[3])


def km2(m):
    return float(m.sum()) * PX * PX / 1e6


def memoria():
    m = gdal.GetDriverByName("MEM").Create("", NX, NY, 1, gdal.GDT_Byte)
    m.SetGeoTransform(GT); m.SetProjection(SRS.ExportToWkt())
    return m


def queimar(itens, reprojetar=None):
    """itens: lista de (valor, geometria), desenhados na ordem dada (o último prevalece)."""
    m = memoria()
    for valor, g in itens:
        v = ogr.GetDriverByName("MEM").CreateDataSource("v")
        l = v.CreateLayer("g", SRS)
        f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(g); l.CreateFeature(f)
        gdal.RasterizeLayer(m, [1], l, burn_values=[valor])
    return m.ReadAsArray()


def gravar(nome, matriz, nd, tipo=gdal.GDT_Byte, fonte=""):
    d = gdal.GetDriverByName("GTiff").Create(str(DADOS / nome), NX, NY, 1, tipo, ["COMPRESS=DEFLATE"])
    d.SetGeoTransform(GT); d.SetProjection(SRS.ExportToWkt())
    b = d.GetRasterBand(1); b.SetNoDataValue(nd)
    b.WriteArray(np.where(BACIA, matriz, nd))
    d.SetMetadata({"FONTE": fonte})


# ------------------------------------------------------------ WorldCover na mesma grade
wc_ds = gdal.Warp("", WC, format="MEM", outputBounds=CAIXA, xRes=PX, yRes=PX, dstSRS="EPSG:31983", resampleAlg="near")
WCv = wc_ds.ReadAsArray()
print("classes WorldCover na bacia:", {int(k): round(km2(BACIA & (WCv == k)), 2) for k in np.unique(WCv[BACIA])})
gravar("worldcover_2021.tif", WCv, 0, fonte="ESA WorldCover 2021 v200 (CC BY 4.0), recorte reamostrado a 5 m")

# ------------------------------------------------------------ uso do solo do SIGeo
GRUPOS = {  # classe do SIGeo -> código
    "Cobertura vegetal": 1, "Residencial": 2,
    "Comércio e serviço": 3, "Uso misto": 3, "Industrial": 3,
    "Favela": 4, "Ocupação desordenada": 4,
    "Educação": 5, "Institucional": 5, "Religioso": 5, "Saúde": 5, "Infraestrutura pública": 5, "Cemitério": 5,
    "Estacionamento": 3, "Transporte": 5, "Militar": 5,
    "Lazer": 6, "Agrícola": 6, "Sem informação": 6, "Praia": 6,
    "Não edificado": 7, " Não edificado": 7, "Subutilizado": 7,
    "Corpo hídrico": 8, "Afloramento rochoso": 9, "Rocha": 9, "Exploração mineral": 10,
}
ds = ogr.Open(str(REC / "sigeo/uso_solo_sigeo.geojson"))
itens, desconhecidas = [], set()
for f in ds.GetLayer(0):
    g = f.geometry()
    if g is None:
        continue
    g = g.Clone(); g.FlattenTo2D()
    c = GRUPOS.get(f["Uso_do_Sol"])
    if c is None:
        desconhecidas.add(f["Uso_do_Sol"]); continue
    itens.append((c, g))
assert not desconhecidas, desconhecidas
# ordem: vegetação por baixo; lotes edificados por cima
ordem = [1, 9, 6, 7, 8, 10, 5, 3, 4, 2]
itens.sort(key=lambda t: ordem.index(t[0]))
USO = queimar(itens)

# sem polígono no SIGeo (ruas e intervalos): classificados pelo WorldCover
sem = BACIA & (USO == 0)
dist = {int(k): round(float(100 * (WCv[sem] == k).mean()), 1) for k in np.unique(WCv[sem])}
print("sem polígono no SIGeo:", round(km2(sem), 2), "km2; WorldCover % nesses vazios:", dist)
USO[sem & np.isin(WCv, [10, 95])] = 1          # árvores
USO[sem & np.isin(WCv, [20, 30, 40, 90, 100])] = 11     # área aberta sem lote
USO[sem & np.isin(WCv, [50, 60, 0])] = 12      # vias e espaços construídos sem lote
USO[sem & (WCv == 80)] = 8
assert not (BACIA & (USO == 0)).any()

# fração "construída" do WorldCover dentro de cada classe: apoio à premissa de impermeabilização
construido = {}
for cod, nome in ((2, "Residencial"), (3, "Comércio, serviço, misto e industrial"), (4, "Ocupação desordenada e favela"), (5, "Institucional")):
    m = BACIA & (USO == cod)
    if m.any():
        construido[nome] = round(float(100 * (WCv[m] == 50).mean()), 1)
print("WorldCover 'construído' dentro das classes (%):", construido)

NOMES = {1: "Vegetação arbórea", 2: "Residencial", 3: "Comércio, serviço, misto e industrial", 4: "Ocupação desordenada e favela",
         5: "Institucional e equipamentos", 6: "Lazer, agrícola e sem informação", 7: "Não edificado ou subutilizado",
         8: "Água", 9: "Rocha", 10: "Exploração mineral", 11: "Área aberta sem lote", 12: "Vias e construído sem lote"}
gravar("cobertura_uso.tif", USO, 0, fonte="SIGeo Niteroi, uso do solo 2023; vazios classificados pelo ESA WorldCover 2021")

# ------------------------------------------------------------ solos
ds = ogr.Open(str(REC / "embrapa/solos_embrapa.geojson"))
geo = osr.SpatialReference(); geo.ImportFromEPSG(4326)
for s in (geo, SRS):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
t = osr.CoordinateTransformation(geo, SRS)
itens, unidades = [], []
for f in ds.GetLayer(0):
    g = f.geometry().Clone(); g.Transform(t)
    ordem1, sig = f["ordem_1"], f["sbcs"]
    cod = {"ARGISSOLO": 1, "GLEISSOLO": 2}.get(ordem1, 3 if sig == "Corpo de Agua" else 4)
    itens.append((cod, g))
    unidades.append(dict(cod=cod, sigla=sig, ordem=ordem1, subordem=f["subordem_1"], textura=f["textura_1"], relevo=f["relevo_1"], g=g))
SOLO = queimar(itens)
# vazios de borda entre polígonos de solo: recebem o vizinho mais próximo
for _ in range(60):
    falta = BACIA & (SOLO == 0)
    if not falta.any():
        break
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        v = np.roll(SOLO, (dy, dx), (0, 1))
        SOLO = np.where((SOLO == 0) & (v > 0), v, SOLO)
assert not (BACIA & ((SOLO == 0) | (SOLO == 4))).any(), "há solo sem classe dentro da bacia"
gravar("solos_ordem.tif", SOLO, 0, fonte="Embrapa Solos, mapa de reconhecimento 1:250.000 do RJ (GeoInfo)")

# polígonos de solo recortados pela bacia (para o mapa)
oficina = ogr.Open(str(DADOS / "bacia_mdt.gpkg"))
feicao_bacia = oficina.GetLayer(0).GetNextFeature()   # a geometria só vale enquanto a feição existir
bac = feicao_bacia.geometry().Clone()
destino = DADOS / "solos_bacia.gpkg"
if destino.exists():
    destino.unlink()
d = ogr.GetDriverByName("GPKG").CreateDataSource(str(destino))
l = d.CreateLayer("solos", SRS, ogr.wkbUnknown)
for nome in ("sigla", "ordem", "subordem", "textura", "relevo"):
    l.CreateField(ogr.FieldDefn(nome, ogr.OFTString))
tabela_solo = {}
for u in unidades:
    i = u["g"].Intersection(bac)
    if i is None or i.IsEmpty() or i.GetArea() < 1000:
        continue
    f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(i)
    for nome in ("sigla", "ordem", "subordem", "textura", "relevo"):
        f.SetField(nome, u[nome] or "")
    l.CreateFeature(f)
    tabela_solo.setdefault(u["sigla"], dict(sigla=u["sigla"], ordem=u["ordem"], subordem=u["subordem"], textura=u["textura"], area_km2=0.0))
    tabela_solo[u["sigla"]]["area_km2"] += i.GetArea() / 1e6
d = None
for u in tabela_solo.values():
    u["area_km2"] = round(u["area_km2"], 3)

# ------------------------------------------------------------ número da curva (TR-55, umidade antecedente II)
ABERTO = dict(A=39, B=61, C=74, D=80)    # gramado/área aberta em boa condição
REGULAR = dict(A=49, B=69, C=79, D=84)   # área aberta em condição regular (lote vago)
MATA = dict(A=30, B=55, C=70, D=77)      # mata em boa condição
TERRA = dict(A=72, B=82, C=87, D=89)     # via de terra
IMPERMEAVEL = 98
# fração impermeável adotada por classe (premissa declarada; testada com ±0,15)
# residencial: próxima dos 61,5% que o WorldCover marca como construídos dentro dos lotes residenciais
F_IMP = {2: 0.60, 3: 0.85, 4: 0.65, 5: 0.50, 6: 0.15, 12: 0.60}
# grupo hidrológico por unidade de solo, em três hipóteses (Sartori et al., 2005)
HIPOTESES = {"mais_permeavel": {1: "B", 2: "D"}, "provavel": {1: "C", 2: "D"}, "menos_permeavel": {1: "D", 2: "D"}}


def cn_matriz(uso, grupos, df=0.0, cobertura_wc=True):
    cn = np.zeros((NY, NX), dtype="float32")
    for cod_s, g in grupos.items():
        s = SOLO == cod_s
        cn[s & (uso == 1)] = MATA[g]
        arvore = np.isin(WCv, [10, 95])
        for c in (7,):                       # lote vago: a cobertura vem do WorldCover
            cn[s & (uso == c) & arvore] = MATA[g]
            cn[s & (uso == c) & ~arvore] = REGULAR[g]
        cn[s & (uso == 11)] = ABERTO[g]
        cn[s & (uso == 10)] = TERRA[g]
        for c, fi in F_IMP.items():
            f = min(max(fi + df, 0.0), 1.0)
            base = TERRA[g] if c == 12 else ABERTO[g]
            cn[s & (uso == c)] = f * IMPERMEAVEL + (1 - f) * base
    cn[uso == 9] = IMPERMEAVEL
    cn[(uso == 8) | (SOLO == 3)] = 100
    assert (cn[BACIA] > 0).all()
    return cn


# ------------------------------------------------------------ cobertura histórica: MapBiomas 1985 e 2024 na mesma grade
NOMES_MB = {3: "Formação florestal", 11: "Campo alagado e área pantanosa", 12: "Formação campestre", 15: "Pastagem",
            21: "Mosaico de usos", 24: "Área urbanizada", 25: "Outra área não vegetada", 33: "Rio, lago e oceano",
            49: "Restinga arbórea"}
LAVOURA = dict(A=67, B=78, C=85, D=89)    # lavoura em linha, boa condição (teste do mosaico de usos)
F_URB = 0.65                              # área urbanizada do MapBiomas: lotes de até 500 m² no TR-55, ruas incluídas
MB = {}
for ano in (1985, 2024):
    MB[ano] = gdal.Warp("", str(REC / f"mapbiomas/mapbiomas_{ano}.tif"), format="MEM", outputBounds=CAIXA, xRes=PX,
                        yRes=PX, dstSRS="EPSG:31983", resampleAlg="near", outputType=gdal.GDT_Byte).ReadAsArray()
    estranhas = set(np.unique(MB[ano][BACIA]).tolist()) - set(NOMES_MB)
    assert not estranhas, estranhas
    gravar(f"mapbiomas_{ano}.tif", MB[ano], 0, fonte=f"MapBiomas Colecao 11, cobertura {ano} (CC BY 4.0), reamostrado a 5 m")


def cn_mapbiomas(mb, grupos, f_urb=F_URB, mosaico=REGULAR):
    cn = np.zeros((NY, NX), dtype="float32")
    for cod_s, g in grupos.items():
        s = SOLO == cod_s
        cn[s & np.isin(mb, [3, 49])] = MATA[g]
        cn[s & np.isin(mb, [11, 12])] = ABERTO[g]
        cn[s & (mb == 15)] = REGULAR[g]
        cn[s & (mb == 21)] = mosaico[g]
        cn[s & (mb == 25)] = TERRA[g]
        cn[s & (mb == 24)] = f_urb * IMPERMEAVEL + (1 - f_urb) * ABERTO[g]
    cn[(mb == 33) | (SOLO == 3)] = 100
    assert (cn[BACIA] > 0).all()
    return cn


# cenários de cobertura atuais (SIGeo)
ADENS = np.where(USO == 7, 2, USO)                      # lotes vagos ou subutilizados viram residenciais
CENARIOS = {"atual": USO, "adensamento": ADENS}


def cn_worldcover(grupos):
    """Fonte alternativa de cobertura para o cenário atual (teste de sensibilidade)."""
    cn = np.zeros((NY, NX), dtype="float32")
    for cod_s, g in grupos.items():
        s = SOLO == cod_s
        cn[s & np.isin(WCv, [10, 95])] = MATA[g]
        cn[s & np.isin(WCv, [20, 30, 40, 90, 100])] = ABERTO[g]
        cn[s & (WCv == 60)] = TERRA[g]
        cn[s & (WCv == 50)] = 0.75 * IMPERMEAVEL + 0.25 * ABERTO[g]
    cn[(WCv == 80) | (SOLO == 3)] = 100
    assert (cn[BACIA] > 0).all()
    return cn


def composto(cn):
    return float(cn[BACIA].mean())


def por_classe(cn):
    """CN e área de cada combinação, para o teste sem CN composto."""
    v, n = np.unique(np.round(cn[BACIA], 2), return_counts=True)
    return [[float(a), float(b) / BACIA.sum()] for a, b in zip(v, n)]


cn_res = {}
for nome_h, grupos in HIPOTESES.items():
    cn_res[nome_h] = {f"mb{ano}": round(composto(cn_mapbiomas(MB[ano], grupos)), 2) for ano in MB}
    cn_res[nome_h].update({c: round(composto(cn_matriz(u, grupos)), 2) for c, u in CENARIOS.items()})
print("CN composto:", cn_res)
prov = HIPOTESES["provavel"]
sens = dict(
    imperm_menos=round(composto(cn_matriz(USO, prov, df=-0.15)), 2),
    imperm_mais=round(composto(cn_matriz(USO, prov, df=0.15)), 2),
    worldcover=round(composto(cn_worldcover(prov)), 2),
    # o Gleissolo entra no grupo D, mas é onde está a maior parte da cidade: testado também em C e em B
    gleissolo_c=round(composto(cn_matriz(USO, {1: "C", 2: "C"})), 2),
    gleissolo_b=round(composto(cn_matriz(USO, {1: "C", 2: "B"})), 2),
)
print("sensibilidade CN atual:", sens)
for c, u in CENARIOS.items():
    gravar(f"cn_{c}.tif", cn_matriz(u, prov), -9999, gdal.GDT_Float32,
           fonte=f"CN (TR-55), cenario {c}, hipotese provavel de solo")
classes = {c: por_classe(cn_matriz(u, prov)) for c, u in CENARIOS.items()}

# premissas que mais pesam na comparação 1985 x 2024
PREMISSAS_MB = {"Base (mosaico em condição regular, urbano 65% impermeável)": {},
                "Mosaico de usos como área aberta em boa condição": dict(mosaico=ABERTO),
                "Mosaico de usos como lavoura": dict(mosaico=LAVOURA),
                "Área urbanizada 15 pontos menos impermeável": dict(f_urb=F_URB - 0.15),
                "Área urbanizada 15 pontos mais impermeável": dict(f_urb=F_URB + 0.15),
                "Gleissolo no grupo C": dict(grupos={1: "C", 2: "C"}),
                "Gleissolo no grupo B": dict(grupos={1: "C", 2: "B"})}
sens_mb = {}
for n, kw in PREMISSAS_MB.items():
    kw = dict(kw)
    grupos = kw.pop("grupos", prov)
    sens_mb[n] = {f"mb{ano}": round(composto(cn_mapbiomas(MB[ano], grupos, **kw)), 2) for ano in MB}

# dado externo: 14% da bacia já urbanizada em 1976 (Leal, dissertação UERJ, resumo), contra 5% no MapBiomas de 1985.
# Leva 1985 a esses 14% convertendo parte das células que eram mosaico em 1985 e são urbanas em 2024.
ALVO_1976 = 0.14
virou = BACIA & (MB[1985] == 21) & (MB[2024] == 24)
base85 = cn_mapbiomas(MB[1985], prov)
cidade85 = cn_mapbiomas(np.where(virou, 24, MB[1985]), prov)
urbano85 = (BACIA & (MB[1985] == 24)).sum()
for nome, falta, novo in (("1985 com 14% da bacia urbanizada, como em 1976", ALVO_1976 * BACIA.sum() - urbano85, cidade85),
                          ("1985 com 14% da bacia toda impermeável", ALVO_1976 * BACIA.sum() - F_URB * urbano85,
                           np.full((NY, NX), IMPERMEAVEL, dtype="float32"))):
    assert 0 < falta <= virou.sum()
    sens_mb[nome] = dict(mb1985=round(composto(base85) + float((novo - base85)[virou].mean()) * float(falta) / BACIA.sum(), 2),
                         mb2024=round(composto(cn_mapbiomas(MB[2024], prov)), 2))
print("sensibilidade MapBiomas:", sens_mb)

# conferências com fontes que não dependem das premissas de CN
sig, urb = BACIA & np.isin(USO, [2, 3, 4, 5, 12]), BACIA & (MB[2024] == 24)
res["conferencias"] = dict(
    construido_sigeo_km2=round(km2(sig), 2), urbano_mapbiomas_km2=round(km2(urb), 2), em_comum_km2=round(km2(sig & urb), 2),
    concordancia_pct=round(100 * km2(sig & urb) / km2(sig | urb)),
    construido_no_gleissolo_km2=round(km2(sig & (SOLO == 2)), 2),
    impermeavel_hoje_km2=round(sum(f * km2(BACIA & (USO == c)) for c, f in F_IMP.items()), 2))
print("conferências:", res["conferencias"])
# números publicados por outros sobre a mesma bacia, para comparar
res["literatura"] = dict(
    leal_2019=dict(area_bacia_km2=14.30, edificado_km2=3.81, ano=2014,
                   url="https://revistacontinentes.com.br/index.php/continentes/article/view/194"),
    pmsb_2015=dict(area_km2=14.41, dd_km_km2=2.39, cota_max_m=360,
                   url="https://www.prosustentavel.niteroi.rj.gov.br/wp-content/uploads/2024/11/diagnostico_drenagem.pdf"))
for ano in MB:
    gravar(f"cn_mb{ano}.tif", cn_mapbiomas(MB[ano], prov), -9999, gdal.GDT_Float32,
           fonte=f"CN (TR-55), MapBiomas {ano}, hipotese provavel de solo")
pares, n = np.unique(np.stack([MB[1985][BACIA], MB[2024][BACIA]]), axis=1, return_counts=True)
transicoes = sorted((dict(de=NOMES_MB[int(a)], para=NOMES_MB[int(b)], area_km2=round(float(q) * PX * PX / 1e6, 3))
                     for (a, b), q in zip(pares.T, n)), key=lambda t: -t["area_km2"])


def areas(uso):
    return {NOMES[int(k)]: round(km2(BACIA & (uso == k)), 3) for k in np.unique(uso[BACIA])}


grupo_area = {NOMES_S: round(km2(BACIA & (SOLO == k)), 3) for k, NOMES_S in ((1, "Argissolo"), (2, "Gleissolo"), (3, "Água"))}
res.update(
    uso_area_km2={c: areas(u) for c, u in CENARIOS.items()},
    vazios_sigeo=dict(area_km2=round(km2(sem), 3), worldcover_pct=dist),
    worldcover_construido_pct=construido,
    solos=sorted(tabela_solo.values(), key=lambda u: -u["area_km2"]), solo_ordem_km2=grupo_area,
    fracao_impermeavel={NOMES[k]: v for k, v in F_IMP.items()},
    grupos_hidrologicos={h: dict(Argissolo=g[1], Gleissolo=g[2]) for h, g in HIPOTESES.items()},
    cn=cn_res, cn_sensibilidade=sens, cn_classes=classes, nomes_uso=NOMES,
    mapbiomas_area_km2={str(ano): {NOMES_MB[int(k)]: round(km2(BACIA & (MB[ano] == k)), 3) for k in np.unique(MB[ano][BACIA])} for ano in MB},
    mapbiomas_transicoes=transicoes, mapbiomas_sensibilidade_cn=sens_mb, mapbiomas_impermeavel_urbano=F_URB,
)
SAIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("áreas atual:", res["uso_area_km2"]["atual"])
print("solos:", res["solos"])
