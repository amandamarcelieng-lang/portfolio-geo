"""Exporta a rede de água do estudo (dados FICTÍCIOS) para CAD (DXF) e SIG (GeoPackage).
DXF abre no AutoCAD; o GeoPackage abre no QGIS e no ArcGIS. Lê rede-agua/rede-agua.json."""
import json, ezdxf
import geopandas as gpd
from shapely.geometry import Point, LineString

dados = json.load(open("rede-agua/rede-agua.json", encoding="utf-8"))

# ---------- DXF (cenário B, o redimensionado) ----------
cen = [c for c in dados if c["name"] == "B"][0]
nos = {n["id"]: n for n in cen["nodes"]}
doc = ezdxf.new("R2010"); doc.units = ezdxf.units.M
for nome, cor in [("TUBULACAO", 5), ("NOS", 3), ("TEXTO_NO", 7), ("TEXTO_DIAMETRO", 2), ("RESERVATORIO", 1)]:
    doc.layers.add(nome, color=cor)
msp = doc.modelspace()
for l in cen["links"]:
    a, b = nos[l["a"]], nos[l["b"]]
    msp.add_lwpolyline([(a["x"], a["y"]), (b["x"], b["y"])], dxfattribs={"layer": "TUBULACAO"})
    mx, my = (a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2
    msp.add_text(f'DN {l["d"]}', dxfattribs={"layer": "TEXTO_DIAMETRO", "height": 9, "insert": (mx + 4, my + 4)})
for n in cen["nodes"]:
    if n["id"] == "R":
        msp.add_circle((n["x"], n["y"]), 14, dxfattribs={"layer": "RESERVATORIO"})
    else:
        msp.add_circle((n["x"], n["y"]), 6, dxfattribs={"layer": "NOS"})
    msp.add_text(n["id"], dxfattribs={"layer": "TEXTO_NO", "height": 10, "insert": (n["x"] + 9, n["y"] + 9)})
doc.saveas("rede-agua/rede_cenario_B.dxf")

# ---------- GeoPackage (cadastro dos dois cenários) ----------
pts, lns = [], []
for c in dados:
    nn = {n["id"]: n for n in c["nodes"]}
    for n in c["nodes"]:
        pts.append({"cenario": c["name"], "id": n["id"], "cota_m": n["z"], "demanda_ls": n["dem"], "pressao_mca": n["p"], "geometry": Point(n["x"], n["y"])})
    for l in c["links"]:
        a, b = nn[l["a"]], nn[l["b"]]
        lns.append({"cenario": c["name"], "id": l["id"], "de": l["a"], "para": l["b"], "dn_mm": l["d"], "comprimento_m": l["len"], "velocidade_ms": l["v"], "perda_carga_m": l["hl"], "geometry": LineString([(a["x"], a["y"]), (b["x"], b["y"])])})
gpd.GeoDataFrame(pts).to_file("rede-agua/cadastro_rede.gpkg", layer="nos", driver="GPKG")
gpd.GeoDataFrame(lns).to_file("rede-agua/cadastro_rede.gpkg", layer="trechos", driver="GPKG")
print(len(pts), "nós,", len(lns), "trechos exportados")
