# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: baixa os recortes de dados públicos.

Uso (Python do QGIS): python-qgis-ltr.bat -P -s hidro_jm_0_baixar.py PASTA_DESTINO
Grava PASTA_DESTINO/{sigeo,embrapa,mapbiomas}/ e PASTA_DESTINO/consulta.json (URL e data de cada arquivo).
"""
import datetime, json, sys, urllib.parse, urllib.request
from pathlib import Path
from osgeo import gdal

gdal.UseExceptions()
DEST = Path(sys.argv[1])
SIGEO = "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer"
EMBRAPA = "https://geoinfo.dados.embrapa.br/geoserver/ows"
MAPBIOMAS = ("https://storage.googleapis.com/mapbiomas-public/initiatives/brasil/collection11/lulc/coverage/"
             "brazil_coverage/brazil_coverage-col11_{ano}.tif")
REGISTRO = []


def pasta(nome):
    p = DEST / nome
    p.mkdir(parents=True, exist_ok=True)
    return p


def pegar(url, params):
    u = url + "?" + urllib.parse.urlencode(params)
    pedido = urllib.request.Request(u, headers={"User-Agent": "estudo-academico-gis"})
    with urllib.request.urlopen(pedido, timeout=300) as r:
        return json.loads(r.read().decode("utf-8")), u


def anotar(arquivo, url, orgao):
    REGISTRO.append(dict(arquivo=str(arquivo.relative_to(DEST)).replace("\\", "/"), url=url, orgao=orgao,
                         consulta=datetime.date.today().isoformat(), bytes=arquivo.stat().st_size))
    print(f"{arquivo.name}: {arquivo.stat().st_size / 1e6:.2f} MB")


def sigeo(camada, arquivo, campos, caixa=None, onde="1=1"):
    feicoes, inicio, url0 = [], 0, None
    while True:
        p = dict(where=onde, outFields=campos, outSR=31983, f="geojson", resultOffset=inicio, resultRecordCount=1000)
        if caixa:
            p.update(geometry=",".join(f"{v:.0f}" for v in caixa), geometryType="esriGeometryEnvelope", inSR=31983,
                     spatialRel="esriSpatialRelIntersects")
        d, u = pegar(f"{SIGEO}/{camada}/query", p)
        url0 = url0 or u
        lote = d.get("features", [])
        feicoes += lote
        if not lote or not (d.get("exceededTransferLimit") or d.get("properties", {}).get("exceededTransferLimit")):
            break
        inicio += len(lote)
    destino = pasta("sigeo") / arquivo
    destino.write_text(json.dumps({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::31983"}},
                                   "features": feicoes}, ensure_ascii=False), encoding="utf-8")
    anotar(destino, url0, "Prefeitura de Niterói (SIGeo)")
    print("  feições:", len(feicoes))
    return feicoes


subs = sigeo(5, "sub_bacias_sigeo.geojson", "BACIAS,MACRO_BACI,AREA_KM2")
xs, ys = [], []


def pontos(c):
    if isinstance(c[0], (int, float)):
        xs.append(c[0]); ys.append(c[1])
    else:
        for i in c:
            pontos(i)


for f in subs:
    if "Mendes" in (f["properties"]["BACIAS"] or ""):
        pontos(f["geometry"]["coordinates"])
# caixa de trabalho: a bacia oficial com folga para a delimitação própria e para a lagoa
CAIXA = (min(xs) - 1500, min(ys) - 1500, max(xs) + 1500, max(ys) + 1500)
print("caixa de trabalho (EPSG:31983):", [round(v) for v in CAIXA])
sigeo(25, "hidrografia_sigeo.geojson", "Name,NOME", CAIXA)
sigeo(175, "uso_solo_sigeo.geojson", "Uso_do_Sol,OBS,Observacao", CAIXA)

# caixa em graus para os serviços da Embrapa e do MapBiomas
from osgeo import osr
utm, geo = osr.SpatialReference(), osr.SpatialReference()
utm.ImportFromEPSG(31983); geo.ImportFromEPSG(4326)
for s in (utm, geo):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
t = osr.CoordinateTransformation(utm, geo)
cantos = [t.TransformPoint(x, y) for x in CAIXA[0::2] for y in CAIXA[1::2]]
W, S, E, N = min(c[0] for c in cantos), min(c[1] for c in cantos), max(c[0] for c in cantos), max(c[1] for c in cantos)

d, u = pegar(EMBRAPA, dict(service="WFS", version="1.0.0", request="GetFeature", outputFormat="application/json",
                           typeName="geonode:solos_rj_lat_long_wgs84_1", bbox=f"{W:.4f},{S:.4f},{E:.4f},{N:.4f}"))
destino = pasta("embrapa") / "solos_embrapa.geojson"
destino.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
anotar(destino, u, "Embrapa Solos (GeoInfo)")
print("  feições:", len(d["features"]))

for ano in (1985, 2024):
    url = MAPBIOMAS.format(ano=ano)
    destino = pasta("mapbiomas") / f"mapbiomas_col11_{ano}.tif"
    try:
        gdal.Translate(str(destino), "/vsicurl/" + url, projWin=[W, N, E, S], creationOptions=["COMPRESS=DEFLATE"])
        anotar(destino, url, "MapBiomas Brasil, Coleção 11")
    except RuntimeError as erro:
        # em 01/01/2027 este endereço respondia 403; os recortes usados vêm de hidro_jm_0b_mapbiomas.py
        print(f"MapBiomas {ano} indisponível: {erro}")

(DEST / "consulta.json").write_text(json.dumps(REGISTRO, ensure_ascii=False, indent=1), encoding="utf-8")
print("pronto")
