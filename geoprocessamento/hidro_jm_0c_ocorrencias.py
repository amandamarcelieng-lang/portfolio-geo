# -*- coding: utf-8 -*-
"""Bacia do rio João Mendes: localiza o que já se sabe sobre alagamento no rio.

Uso (depois do hidro_jm_1): python-qgis-ltr.bat -P -s hidro_jm_0c_ocorrencias.py PASTA_RECORTES
Lê a camada de logradouros do SIGeo (camada 150) e grava qgis/dados/ocorrencias.gpkg.
Cada ponto leva a fonte e o quanto a posição é confiável. Só entra no mapa o que tem endereço na fonte
e rua correspondente na base da Prefeitura.
"""
import datetime, json, sys, unicodedata, urllib.parse, urllib.request
from pathlib import Path
from osgeo import ogr, osr

ogr.UseExceptions()
REC = Path(sys.argv[1])
RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "estudos/hidrologia-joao-mendes/qgis/dados"
SAIDA = RAIZ / "geoprocessamento/dados/hidro_jm_resultados.json"
res = json.loads(SAIDA.read_text(encoding="utf-8"))
SIGEO = "https://geo.niteroi.rj.gov.br/arcgis/rest/services/dadosabertos/SMARHS_SMDCG_SMS_SMU/MapServer/150/query"
PMSB = "https://www.prosustentavel.niteroi.rj.gov.br/wp-content/uploads/2024/11/diagnostico_drenagem.pdf"
PLANCON = "https://www.defesacivildeniteroi.com.br/static/Plancon.pdf"
UFF = "https://app.uff.br/riuff/handle/1/17277"


def sem_acento(s):
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()


# ------------------------------------------------------------ logradouros
destino = REC / "sigeo/logradouros_sigeo.geojson"
if not destino.exists():
    base = osr.SpatialReference(); base.ImportFromEPSG(31983)
    o = ogr.Open(str(DADOS / "bacia_mdt.gpkg"))
    x0, x1, y0, y1 = o.GetLayer(0).GetExtent()
    p = dict(where="1=1", outFields="ST_TYPE,ST_NO,NO_POP", outSR=31983, f="geojson", inSR=31983,
             geometry=f"{x0 - 1500:.0f},{y0 - 1500:.0f},{x1 + 1500:.0f},{y1 + 1500:.0f}",
             geometryType="esriGeometryEnvelope", spatialRel="esriSpatialRelIntersects")
    url = SIGEO + "?" + urllib.parse.urlencode(p)
    pedido = urllib.request.Request(url, headers={"User-Agent": "estudo-academico-gis"})
    with urllib.request.urlopen(pedido, timeout=300) as r:
        d = json.loads(r.read().decode("utf-8"))
    assert not d.get("exceededTransferLimit") and not d.get("properties", {}).get("exceededTransferLimit"), "paginar a consulta"
    d["consulta"] = dict(url=url, orgao="Prefeitura de Niterói (SIGeo)", data=datetime.date.today().isoformat())
    d["crs"] = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::31983"}}
    destino.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
ruas = json.loads(destino.read_text(encoding="utf-8"))


def unir(geoms):
    u = ogr.Geometry(ogr.wkbMultiLineString)
    for g in geoms:
        if g.GetGeometryName() == "LINESTRING":
            u.AddGeometry(g)
        else:
            for i in range(g.GetGeometryCount()):
                u.AddGeometry(g.GetGeometryRef(i))
    return u


def rua(nome):
    g = []
    for f in ruas["features"]:
        if sem_acento(nome) in sem_acento(f["properties"].get("ST_NO")) and f["geometry"]:      # ST_NO guarda o nome da rua
            geo = ogr.CreateGeometryFromJson(json.dumps(f["geometry"])); geo.FlattenTo2D(); g.append(geo)
    assert g, f"rua não encontrada: {nome}"
    return unir(g)


def cruzamentos(a, b):
    i = a.Intersection(b)
    if i.IsEmpty():
        return []
    if i.GetGeometryName() == "POINT":
        return [(i.GetX(), i.GetY())]
    pts = []
    for k in range(i.GetGeometryCount()):
        p = i.GetGeometryRef(k)
        pts.append((p.GetX(0), p.GetY(0)))
    return pts


def ponto(x, y):
    p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(x, y)
    return p


# ------------------------------------------------------------ rio e bacia
camada = lambda arq: ogr.Open(str(DADOS / arq))
o = camada("bacia_mdt.gpkg"); f = o.GetLayer(0).GetNextFeature(); BACIA = f.geometry().Clone()
o = camada("talvegue.gpkg"); talvegue = unir([x.geometry().Clone() for x in o.GetLayer(0)])
o = camada("hidrografia_bacia.gpkg"); rios = unir([x.geometry().Clone() for x in o.GetLayer(0)])
o = camada("exutorio.gpkg"); f = o.GetLayer(0).GetNextFeature(); EXUTORIO = f.geometry().Clone()

# ------------------------------------------------------------ o que as fontes citam
pontos = []


def incluir(codigo, nome, fonte, ano, url, precisao, xy):
    g = ponto(*xy)
    dist_rio = g.Distance(rios)
    pontos.append(dict(codigo=codigo, nome=nome, fonte=fonte, ano=ano, url=url, precisao=precisao,
                       na_bacia=int(BACIA.Contains(g)), dist_rio_m=round(dist_rio), x=round(xy[0], 1), y=round(xy[1], 1)))


# ponto 6 do PMSB: "ruas Dr. Mario Picanço com Ezequio Araujo" (na base da Prefeitura, Dr. Macário Picanço e Ezíquio de Araújo)
c = cruzamentos(rua("Macario Picanco"), rua("quio de Araujo"))
assert c, "as ruas do ponto 6 não se cruzam na base"
incluir("6", "Rua Dr. Macário Picanço com Rua Ezíquio de Araújo", "PMSB, ponto crítico 6", 2015, PMSB,
        "cruzamento na base de logradouros; o texto do PMSB escreve Dr. Mario Picanço", c[0])

# sensor de nível da Defesa Civil: "Avenida Irene Lopes Sodré, Engenho do Mato"
c = cruzamentos(rua("Irene Lopes Sodre"), rios)
assert c, "a avenida não cruza a hidrografia"
# entre as travessias da avenida, fica a do rio principal (mais perto do talvegue)
melhor = min(c, key=lambda p: ponto(*p).Distance(talvegue))
incluir("S", "Sensor de nível do rio (Av. Irene Lopes Sodré)", "Defesa Civil de Niterói, Plano de Contingência 2025-2026",
        2025, PLANCON, "aproximada: travessia da avenida sobre o rio, a fonte não dá coordenada", melhor)

# travessia da Estrada Francisco da Cruz Nunes, onde a galeria foi trocada em 2005 (Galvão, 2010)
c = cruzamentos(rua("Francisco da Cruz Nunes"), talvegue)
if c:
    p0 = min(c, key=lambda p: ponto(*p).Distance(EXUTORIO))
    incluir("G", "Travessia da Estrada Francisco da Cruz Nunes", "Galvão (2010), UFF: galeria trocada em 2005", 2010, UFF,
            "travessia da estrada sobre o talvegue do MDT", p0)
    print("travessia G a", round(ponto(*p0).Distance(EXUTORIO)), "m em linha reta do exutório (a fonte fala em 1,35 km da laguna)")

for p in pontos:
    print(p["codigo"], p["nome"], "| na bacia:", p["na_bacia"], "| distância do rio:", p["dist_rio_m"], "m |", p["x"], p["y"])

srs = osr.SpatialReference(); srs.ImportFromEPSG(31983)
arq = DADOS / "ocorrencias.gpkg"
if arq.exists():
    arq.unlink()
d = ogr.GetDriverByName("GPKG").CreateDataSource(str(arq))
l = d.CreateLayer("ocorrencias", srs, ogr.wkbPoint)
for nome, tipo in (("codigo", ogr.OFTString), ("nome", ogr.OFTString), ("fonte", ogr.OFTString), ("ano", ogr.OFTInteger),
                   ("url", ogr.OFTString), ("precisao", ogr.OFTString), ("na_bacia", ogr.OFTInteger), ("dist_rio_m", ogr.OFTInteger)):
    l.CreateField(ogr.FieldDefn(nome, tipo))
for p in pontos:
    f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(ponto(p["x"], p["y"]))
    for k in ("codigo", "nome", "fonte", "ano", "url", "precisao", "na_bacia", "dist_rio_m"):
        f.SetField(k, p[k])
    l.CreateFeature(f)
d = None
res["ocorrencias"] = pontos
res["cotas_defesa_civil_m"] = dict(atencao=1.21, alerta=1.93, transbordo=2.41)
SAIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
