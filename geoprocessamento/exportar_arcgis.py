"""Exporta as camadas do estudo do coletor para o ArcGIS (GeoPackage e shapefiles em zip, EPSG:31983).
Uso: python exportar_arcgis.py PASTA_COM_geom.pkl_e_resultados.json PASTA_SAIDA"""
import sys, json, pickle, pathlib, shutil, zipfile, warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
from shapely.geometry import Point
D = pathlib.Path(sys.argv[1]); O = pathlib.Path(sys.argv[2]); O.mkdir(parents=True, exist_ok=True)
G = pickle.load(open(D / "geom.pkl", "rb")); R = json.load(open(D / "resultados.json"))
crs = "EPSG:31983"
def gdf(geoms, **cols): return gpd.GeoDataFrame(cols, geometry=list(geoms), crs=crs)
camadas = {
    "vias": gdf(G["vias"], tipo=["via"] * len(G["vias"])),
    "cursos_dagua": gdf(G["rios"] + G.get("canais", []), fonte=["Mapa 6 / Overture"] * (len(G["rios"]) + len(G.get("canais", [])))),
    "lagoa": gdf(G["lagoas"], nome=["Lagoa de Itaipu"] * len(G["lagoas"])),
    "app_30m": gdf([G["app"]], faixa_m=[R["faixa_app_m"]], obs=["triagem: 30 m de cada lado, fora da lagoa"]),
    "alternativa_A": gdf([G["A"]], alt=["A"], extensao_m=[R["A"]["L"]], em_app_m=[R["A"]["Lapp"]], interf_app=[R["A"]["n_int"]], travessias=[R["A"]["cruz"]]),
    "alternativa_B": gdf([G["B"]], alt=["B"], extensao_m=[R["B"]["L"]], em_app_m=[R["B"]["Lapp"]], interf_app=[R["B"]["n_int"]], travessias=[R["B"]["cruz"]]),
    "pontos": gdf([Point(G["pv"]), Point(G["ete"])], nome=["PV-01 (assumido)", "ETE Itaipu (assumido)"]),
}
gpkg = O / "coletor_itaipu.gpkg"
if gpkg.exists(): gpkg.unlink()
tmp = O / "_shp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
for nome, g in camadas.items():
    g.to_file(gpkg, layer=nome, driver="GPKG")
    g.to_file(tmp / f"{nome}.shp", encoding="utf-8")
with zipfile.ZipFile(O / "coletor_itaipu_shapefiles.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(tmp.iterdir()): z.write(f, f.name)
shutil.rmtree(tmp)
print({k: len(v) for k, v in camadas.items()})
