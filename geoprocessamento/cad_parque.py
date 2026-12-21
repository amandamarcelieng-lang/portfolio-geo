"""Versão CAD do mapa do parque: acrescenta à base das rotas o limite do PESET e os trechos dentro dele.
Uso: python geoprocessamento/cad_parque.py   (limite do INEA, em geoprocessamento/dados)"""
import pathlib
import ezdxf, geopandas as gpd
from shapely.geometry import box
from shapely.ops import nearest_points

AQUI = pathlib.Path(__file__).resolve().parent
EST = AQUI.parent / "estudos" / "coletor-itaipu"
parque = gpd.read_file(AQUI / "dados" / "peset_inea.geojson").to_crs(31983).geometry.make_valid().union_all()
rotas = {r: gpd.read_file(AQUI / "dados" / f"alternativa_{r}.geojson").to_crs(31983).geometry.union_all() for r in "ABC"}

doc = ezdxf.readfile(EST / "rotas-ABC-padrao-qgis.dxf"); ms = doc.modelspace()
doc.layers.add("PARQUE_PESET").rgb = (95, 122, 18); doc.layers.add("PERTO_PARQUE").rgb = (255, 59, 48)
def partes(g):
    if g.is_empty: return
    if hasattr(g, "geoms"):
        for p in g.geoms: yield from partes(p)
    else: yield g
# mesmo enquadramento da prancha (1:18.000): mm do papel para UTM
x0, y0, x1, y1 = gpd.GeoSeries(list(rotas.values())).total_bounds; cx, cy, K = (x0 + x1) / 2, (y0 + y1) / 2, 18.0
def W(x, y): return (cx + (x - 106) * K, cy - (y - 113) * K)
quadro = box(*W(10, 200), *W(202, 26))
for p in partes(parque.boundary.intersection(quadro)):
    ms.add_lwpolyline(list(p.coords), dxfattribs={"layer": "PARQUE_PESET"})
for r, l in rotas.items():
    print(r, round(l.distance(parque), 1), "m até o limite")
for p in partes(rotas["B"].intersection(parque.buffer(10))):
    ms.add_lwpolyline(list(p.coords), dxfattribs={"layer": "PERTO_PARQUE", "const_width": 45})
c = nearest_points(rotas["B"], parque)[0]
ms.add_circle((c.x, c.y), 90, dxfattribs={"layer": "PERTO_PARQUE"})
def txt(s, xy, h, camada="TEXTO"):
    ms.add_text(s, height=h * K, dxfattribs={"layer": camada, "style": "ARIAL"}).set_placement(xy)
txt("Ponto mais próximo do parque", (c.x - 1250, c.y - 25), 2.4, "PERTO_PARQUE")
# título e quadro de legenda do parque
for t in list(ms.query("TEXT")):
    if t.dxf.text.startswith("Três alternativas"): t.dxf.text = "As três rotas e o Parque da Serra da Tiririca"
    if t.dxf.text.startswith(("Há rede existente", "o traçado precisa", "Onde as rotas")): ms.delete_entity(t)
for y, camada, nome in ((171.5, "PARQUE_PESET", "Limite do parque (INEA, 1:10.000)"), (177, "PERTO_PARQUE", "Trecho a até 10 m do parque")):
    ms.add_lwpolyline([W(212, y), W(220, y)], dxfattribs={"layer": camada, "const_width": 0 if camada == "PARQUE_PESET" else 45})
    txt(nome, W(222, y + .8), 2.1)
doc.saveas(EST / "rotas-parque-padrao-qgis.dxf")
