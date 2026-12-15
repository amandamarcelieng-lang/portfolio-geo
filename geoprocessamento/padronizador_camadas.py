"""Padronizador de camadas (modelo). Dados de exemplo FICTÍCIOS.
Faz o que costuma ser repetitivo antes de qualquer análise: nomes de colunas sem acento e em
minúsculas, geometria válida, sem feições vazias e CRS definido (SIRGAS 2000 / UTM 23S, EPSG:31983)."""
import re, unicodedata
import geopandas as gpd
from shapely.geometry import Polygon

def limpa_nome(nome):
    s = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")

def padroniza(gdf, crs="EPSG:31983"):
    g = gdf.copy()
    g.columns = [c if c == g.geometry.name else limpa_nome(c) for c in g.columns]
    g = g[~g.geometry.is_empty & g.geometry.notna()]
    g["geometry"] = g.geometry.make_valid()
    if g.crs is None:
        g = g.set_crs(crs, allow_override=True)   # ATENÇÃO: só use se souber o CRS de origem
    else:
        g = g.to_crs(crs)
    return g

if __name__ == "__main__":
    bruto = gpd.GeoDataFrame(
        {"Nome da Rua": ["Rua A", "Rua B"], "Área (m²)": [120.5, 98.0], "Situação": ["ok", "pendente"]},
        geometry=[Polygon([(0, 0), (10, 0), (10, 10), (0, 10)]), Polygon([(0, 0), (5, 5), (5, 0), (0, 5)])])
    print("antes :", list(bruto.columns), bruto.crs)
    ok = padroniza(bruto)
    print("depois:", list(ok.columns), ok.crs, "| geometrias válidas:", bool(ok.is_valid.all()))
