"""Análise de ocupação de faixa de APP (modelo).
Dados FICTÍCIOS em coordenadas locais (metros). Para usar dados reais, troque as
três camadas (curso d'água, edificações e limite) por arquivos do SIGeo/IBGE e
reprojete para SIRGAS 2000 / UTM 23S (EPSG:31983)."""
import json, random
import geopandas as gpd
from shapely.geometry import LineString, box, Polygon

random.seed(7)
W, H = 1200, 800
limite = box(0, 0, W, H)
rio = LineString([(0, 520), (160, 470), (330, 540), (500, 430), (680, 360), (860, 430), (1030, 330), (1200, 380)])
LARGURA_APP = 30  # m, curso d'água de até 10 m de largura (Código Florestal, art. 4º)
app = rio.buffer(LARGURA_APP).intersection(limite)

pred = []
while len(pred) < 46:
    if len(pred) < 16:   # parte das edificações perto do rio, como em ocupação ribeirinha
        pt = rio.interpolate(random.uniform(0, rio.length))
        x, y = pt.x + random.uniform(-60, 60), pt.y + random.uniform(-60, 60)
    else:
        x, y = random.uniform(20, W - 60), random.uniform(20, H - 60)
    if not (10 < x < W - 50 and 10 < y < H - 50):
        continue
    w, h = random.uniform(14, 34), random.uniform(12, 28)
    b = box(x, y, x + w, y + h)
    if b.distance(rio) < 4:        # não coloca edificação em cima do rio
        continue
    if any(b.buffer(3).intersects(o) for o in pred):
        continue
    pred.append(b)

ed = gpd.GeoDataFrame({"id": range(1, len(pred) + 1)}, geometry=pred, crs=None)
ed["area"] = ed.area
ed["na_app"] = ed.intersects(app)
ed["area_na_app"] = ed.geometry.intersection(app).area

res = {
    "app_area_m2": round(app.area),
    "app_largura_m": LARGURA_APP,
    "edificacoes": int(len(ed)),
    "edificacoes_na_app": int(ed.na_app.sum()),
    "area_ocupada_m2": round(float(ed.area_na_app.sum())),
    "ocupacao_pct": round(float(ed.area_na_app.sum()) / app.area * 100, 1),
}
print(res)

def path(g):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    d = ""
    for p in polys:
        d += "M" + " L".join(f"{x:.1f},{H - y:.1f}" for x, y in p.exterior.coords) + "Z "
    return d

svg = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Faixa de APP e edificações">',
       f'<rect width="{W}" height="{H}" fill="#f4f7fa"/>',
       f'<path d="{path(app)}" fill="#1fb386" fill-opacity=".28" stroke="#0f9a6b" stroke-width="1.5" stroke-dasharray="6 4"/>',
       '<polyline fill="none" stroke="#2b7de9" stroke-width="5" stroke-linecap="round" points="' + " ".join(f"{x:.1f},{H - y:.1f}" for x, y in rio.coords) + '"/>']
for _, r in ed.iterrows():
    col, st = ("#e5484d", "#a3181d") if r.na_app else ("#7b8a99", "#566574")
    svg.append(f'<path d="{path(r.geometry)}" fill="{col}" stroke="{st}" stroke-width="1"/>')
svg.append("</svg>")
open("geoprocessamento/mapa.svg", "w", encoding="utf-8").write("\n".join(svg))
json.dump(res, open("geoprocessamento/resultado.json", "w"), indent=1)

# Exporta as camadas em GeoPackage para abrir no QGIS (coordenadas locais, sem CRS)
gpd.GeoDataFrame({"nome": ["rio"]}, geometry=[rio]).to_file("geoprocessamento/app_modelo.gpkg", layer="curso_de_agua", driver="GPKG")
gpd.GeoDataFrame({"largura_m": [LARGURA_APP]}, geometry=[app]).to_file("geoprocessamento/app_modelo.gpkg", layer="faixa_app", driver="GPKG")
ed.to_file("geoprocessamento/app_modelo.gpkg", layer="edificacoes", driver="GPKG")
