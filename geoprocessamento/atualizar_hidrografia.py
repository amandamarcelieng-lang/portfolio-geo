"""
Estudo: hidrografia e bacias de Niteroi calculadas a partir do terreno.

Projeto academico, sem responsabilidade tecnica.

O que faz
  1. le um modelo digital de elevacao (MDE) em GeoTIFF e reprojeta para SIRGAS 2000 / UTM 23S (EPSG:31983)
  2. condiciona o terreno (preenche depressoes e resolve areas planas)
  3. calcula direcao e acumulo de fluxo (D8) e extrai os cursos d'agua
  4. delimita sub-bacias a partir dos pontos de foz (confluencia com o mar ou com o limite da area)
  5. compara a rede calculada com a hidrografia oficial de 2019 (dados/hidrografia_niteroi_31983.geojson)
  6. grava tudo em dados/hidrografia_calculada.gpkg e um resumo em dados/comparacao_2019.json

Como usar
  pip install pysheds rasterio geopandas shapely
  python atualizar_hidrografia.py MDE.tif [--limiar 2000] [--saida dados]

  MDE.tif: Copernicus GLO-30 (tiles S23 W044 e S23 W043) ou TOPODATA/INPE, recortado ou nao.
  --limiar: area minima de contribuicao (em celulas de ~30 m) para um pixel virar rio.
            2000 celulas = ~1,8 km2; valores menores geram rede mais densa.
  --teste:  gera um terreno sintetico para testar o fluxo sem baixar nada.

Limites (dizer sempre ao publicar)
  - o MDE enxerga o terreno, nao o canal: rios canalizados e tamponados da area urbana ficam
    diferentes da rede oficial; a comparacao existe justamente para mostrar isso;
  - resolucao de 30 m: afluentes pequenos nao aparecem;
  - o MDE Copernicus e um modelo de superficie (inclui copas e predios), o que desvia o fluxo.
"""
import argparse, json
from pathlib import Path
import numpy as np
if not hasattr(np, 'in1d'):      # pysheds 0.5 ainda usa np.in1d, removido no numpy 2
    np.in1d = np.isin

CRS = 31983


def mde_sintetico(caminho):
    """Terreno de teste: dois morros e um vale, em UTM 23S, celulas de 30 m."""
    import rasterio
    from rasterio.transform import from_origin
    n = 300
    y, x = np.mgrid[0:n, 0:n]
    z = 200 * np.exp(-((x - 80) ** 2 + (y - 90) ** 2) / 2500) + 260 * np.exp(-((x - 220) ** 2 + (y - 80) ** 2) / 4000)
    z += (n - y) * 0.6 + 8 * np.sin(x / 15.0)       # caimento geral para o sul
    z = z.astype('float32')
    tr = from_origin(692000, 7471000, 30, 30)
    with rasterio.open(caminho, 'w', driver='GTiff', height=n, width=n, count=1, dtype='float32', crs=CRS, transform=tr, nodata=-9999) as d:
        d.write(z, 1)
    return caminho


def processar(mde, limiar, saida):
    import rasterio
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    import geopandas as gpd
    from shapely.geometry import shape, Point
    from pysheds.grid import Grid

    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    utm = saida / 'mde_utm23s.tif'
    with rasterio.open(mde) as src:
        if src.crs.to_epsg() == CRS:
            utm.write_bytes(Path(mde).read_bytes())
        else:
            tr, w, h = calculate_default_transform(src.crs, f'EPSG:{CRS}', src.width, src.height, *src.bounds, resolution=30)
            meta = src.meta.copy(); meta.update(crs=f'EPSG:{CRS}', transform=tr, width=w, height=h, nodata=-9999, dtype='float32')
            with rasterio.open(utm, 'w', **meta) as dst:
                reproject(rasterio.band(src, 1), rasterio.band(dst, 1), src_nodata=src.nodata, dst_nodata=-9999,
                          dst_transform=tr, dst_crs=f'EPSG:{CRS}', resampling=Resampling.bilinear)

    grid = Grid.from_raster(str(utm)); dem = grid.read_raster(str(utm))
    pit = grid.fill_pits(dem); flood = grid.fill_depressions(pit); inf = grid.resolve_flats(flood)
    fdir = grid.flowdir(inf)
    acc = grid.accumulation(fdir)

    # cursos d'agua: celulas com acumulo >= limiar
    rios = grid.extract_river_network(fdir, acc > limiar)
    linhas = [shape(f['geometry']) for f in rios['features']]
    calc = gpd.GeoDataFrame({'origem': ['calculada (MDE)'] * len(linhas)}, geometry=linhas, crs=CRS)

    # fozes: ultimo ponto de cada rede onde o fluxo sai da area ou chega ao nivel mais baixo
    fozes = []
    for g in calc.geometry:
        fim = g.coords[-1]
        fozes.append(Point(fim))
    fozes = gpd.GeoDataFrame(geometry=fozes, crs=CRS).drop_duplicates().reset_index(drop=True)
    # mantem so fozes com bacia grande o bastante para fazer sentido
    bacias = []
    for i, p in enumerate(fozes.geometry):
        x, y = grid.snap_to_mask(acc > limiar, (p.x, p.y))
        c = grid.catchment(x=x, y=y, fdir=fdir, xytype='coordinate')
        m = np.asarray(c).astype('uint8')
        if m.sum() < limiar:
            continue
        from rasterio import features
        for geom, v in features.shapes(m, mask=m == 1, transform=grid.affine):
            bacias.append({'id': i, 'area_km2': round(m.sum() * 900 / 1e6, 3), 'geometry': shape(geom)})
    bac = gpd.GeoDataFrame(bacias, crs=CRS)

    gpkg = saida / 'hidrografia_calculada.gpkg'
    if gpkg.exists(): gpkg.unlink()
    calc.to_file(gpkg, layer='cursos_dagua_calculados', driver='GPKG')
    fozes.to_file(gpkg, layer='fozes', driver='GPKG')
    if len(bac): bac.to_file(gpkg, layer='bacias_calculadas', driver='GPKG')

    # comparacao com a hidrografia oficial de 2019
    ref = saida / 'hidrografia_niteroi_31983.geojson'
    res = {'limiar_celulas': limiar, 'trechos_calculados': int(len(calc)),
           'km_calculados': round(calc.length.sum() / 1000, 1), 'bacias_calculadas': int(len(bac))}
    if ref.exists():
        of = gpd.read_file(ref).set_crs(CRS, allow_override=True)
        area = calc.union_all().convex_hull.union(of.union_all().convex_hull)
        of = of[of.intersects(area)]
        buf_of, buf_ca = of.union_all().buffer(30), calc.union_all().buffer(30)
        res.update({
            'km_oficial_2019': round(of.length.sum() / 1000, 1),
            'km_calculado_perto_do_oficial_30m': round(calc.intersection(buf_of).length.sum() / 1000, 1),
            'km_oficial_sem_correspondente_calculado': round(of.difference(buf_ca).length.sum() / 1000, 1),
            'km_calculado_sem_correspondente_oficial': round(calc.difference(buf_of).length.sum() / 1000, 1),
        })
    (saida / 'comparacao_2019.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mde', nargs='?'); ap.add_argument('--limiar', type=int, default=2000)
    ap.add_argument('--saida', default=str(Path(__file__).parent / 'dados')); ap.add_argument('--teste', action='store_true')
    a = ap.parse_args()
    if a.teste:
        a.mde = mde_sintetico(Path(a.saida) / '_mde_teste.tif'); a.limiar = min(a.limiar, 300)
    if not a.mde: ap.error('informe o MDE ou use --teste')
    processar(a.mde, a.limiar, a.saida)
