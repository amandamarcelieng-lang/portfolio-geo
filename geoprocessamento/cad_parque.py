"""Versão CAD do mapa do parque: acrescenta à base das rotas o limite do PESET e os trechos dentro dele.
Uso: python geoprocessamento/cad_parque.py   (precisa de internet)"""
import pathlib, tempfile, urllib.request, os
import ezdxf, geopandas as gpd
from shapely.geometry import box

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
URL = ("https://sinfor.marica.rj.gov.br/server/rest/services/Hosted/Parque_Estadual_Serra_da_Tiririca/"
       "FeatureServer/0/query?where=1%3D1&outFields=name&outSR=4326&f=geojson")
arq = os.path.join(tempfile.gettempdir(), "peset.geojson"); urllib.request.urlretrieve(URL, arq)
parque = gpd.read_file(arq).to_crs(31983).geometry.make_valid().union_all()
rotas = {r: gpd.read_file(AQUI / "dados" / f"alternativa_{r}.geojson").to_crs(31983).geometry.union_all() for r in "ABC"}

doc = ezdxf.readfile(EST / "rotas-ABC-padrao-qgis.dxf"); ms = doc.modelspace()
doc.layers.add("PARQUE_PESET").rgb = (95, 122, 18); doc.layers.add("DENTRO_PARQUE").rgb = (255, 59, 48)
def partes(g):
    if g.is_empty: return
    if hasattr(g, "geoms"):
        for p in g.geoms: yield from partes(p)
    else: yield g
quadro = box(*gpd.GeoSeries(list(rotas.values())).total_bounds).buffer(400, join_style=2)
for p in partes(parque.boundary.intersection(quadro)):
    ms.add_lwpolyline(list(p.coords), dxfattribs={"layer": "PARQUE_PESET"})
for r, l in rotas.items():
    x = l.intersection(parque)
    for p in partes(x):
        ms.add_lwpolyline(list(p.coords), dxfattribs={"layer": "DENTRO_PARQUE", "const_width": 8})
    print(r, round(x.length, 1), "m dentro")
    c = x.centroid
ms.add_circle((c.x, c.y), 60, dxfattribs={"layer": "DENTRO_PARQUE"})
ms.add_text("Contato com o parque (limite de Maricá, conferir no INEA)", height=45, dxfattribs={"layer": "DENTRO_PARQUE"}).set_placement((c.x + 90, c.y))
doc.saveas(EST / "rotas-parque-padrao-qgis.dxf")
