"""Extrai a hidrografia e os nomes das bacias do Mapa 6 (Bacias Hidrograficas)
da Revisao do Plano Diretor de Niteroi (Prefeitura de Niteroi, 2019).

O PDF e vetorial: as linhas azuis sao a hidrografia. A grade de coordenadas
impressa no mapa (UTM, SIRGAS 2000 / fuso 23S, EPSG:31983) serve para
georreferenciar as linhas. A precisao e a de uma figura de mapa: boa para
estudo e demonstracao, nao substitui o dado oficial em formato SIG.

Uso:  python hidrografia_niteroi.py Mapa_6_-_Bacias_Hidrograficas.pdf saida/
Requer: poppler-utils (pdftocairo, pdftotext), geopandas, shapely.
"""
import json, math, re, subprocess, sys, tempfile
from pathlib import Path

# macrobacias aparecem so na legenda do mapa, nao sobre o territorio
MACROBACIAS = {'Bacia da Baía de Guanabara', 'Bacia da Região Oceânica', 'Bacia dos Rio Alcântara e Aldeia'}
AZUL = 'rgb(0%, 36.077881%, 90.194702%)'   # cor da hidrografia no mapa

def grade(bbox_html):
    """Le os rotulos da grade (UTM) e devolve os coeficientes pt -> metros."""
    w = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', bbox_html)
    xs, ys = [], []
    for x0, y0, x1, y1, s in w:
        cx, cy = (float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2
        if re.fullmatch(r'69\d{4}|70\d{4}', s): xs.append((cx, int(s)))
        elif re.fullmatch(r'74\d{5}', s):       ys.append((cy, int(s)))
    (xa, ea), (xb, eb) = min(xs), max(xs)
    (ya, na), (yb, nb) = min(ys), max(ys)
    sx, sy = (eb - ea) / (xb - xa), (na - nb) / (yb - ya)
    return lambda x, y: (ea + (x - xa) * sx, na - (y - ya) * sy), w

def linhas(svg):
    out = []
    for m in re.finditer(r'<path[^>]*stroke="%s"[^>]*>' % re.escape(AZUL), svg):
        t = m.group(0)
        d = re.search(r' d="([^"]*)"', t).group(1)
        tr = re.search(r'matrix\(([^)]*)\)', t)
        a, b, c, dd, e, f = [float(v) for v in tr.group(1).split(',')] if tr else (1, 0, 0, 1, 0, 0)
        nums = re.findall(r'(-?\d+\.?\d*) (-?\d+\.?\d*)', d)
        pts = [(a * float(x) + c * float(y) + e, b * float(x) + dd * float(y) + f) for x, y in nums]
        if len(pts) > 1: out.append(pts)
    return out

MAR = 'rgb(63.920593%, 79.998779%, 100%)'          # preenchimento do mar e da baia
VIZINHOS = 'rgb(88.233948%, 88.233948%, 88.233948%)'  # municipios vizinhos (cinza)

def poligonos(svg, cor):
    """Subcaminhos fechados de preenchimento com a cor dada (sem transformacao: ja em pontos da pagina)."""
    out = []
    for m in re.finditer(r'<path[^>]*fill="%s"[^>]*>' % re.escape(cor), svg):
        d = re.search(r' d="([^"]*)"', m.group(0)).group(1)
        for parte in re.split(r'(?=M)', d):
            nums = re.findall(r'(-?\d+\.?\d*) (-?\d+\.?\d*)', parte)
            if len(nums) > 2: out.append([(float(x), float(y)) for x, y in nums])
    return out

def nomes_das_bacias(words):
    """Junta as palavras do rotulo 'Bacia ...' que estao na mesma linha do mapa."""
    ws = sorted(((float(a), float(b), float(c), float(d), s) for a, b, c, d, s in words), key=lambda r: (round(r[1] / 4), r[0]))
    grupos, atual = [], []
    for w in ws:
        if atual and abs(w[1] - atual[-1][1]) < 4 and w[0] - atual[-1][2] < 14: atual.append(w)
        else:
            if atual: grupos.append(atual)
            atual = [w]
    if atual: grupos.append(atual)
    res = []
    for g in grupos:
        nome = ' '.join(w[4] for w in g)
        nome = re.sub(r' DE$', '', nome)          # 'BAIA DE GUANABARA' vizinha no mapa
        if nome.startswith('Bacia') and nome not in MACROBACIAS:
            res.append({'nome': nome, 'x': (g[0][0] + g[-1][2]) / 2, 'y': (g[0][1] + g[0][3]) / 2})
    return res

def main(pdf, saida):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        svg_p, bb_p = Path(tmp, 'm.svg'), Path(tmp, 'bb.html')
        subprocess.run(['pdftocairo', '-svg', pdf, str(svg_p)], check=True)
        subprocess.run(['pdftotext', '-bbox', pdf, str(bb_p)], check=True)
        svg, bb = svg_p.read_text(encoding='utf-8'), bb_p.read_text(encoding='utf-8')
    proj, words = grade(bb)
    feats, total = [], 0.0
    for pts in linhas(svg):
        utm = [proj(x, y) for x, y in pts]
        comp = sum(math.dist(utm[i], utm[i + 1]) for i in range(len(utm) - 1))
        total += comp
        feats.append({'type': 'Feature', 'properties': {'comprimento_m': round(comp, 1)},
                      'geometry': {'type': 'LineString', 'coordinates': [[round(x, 1), round(y, 1)] for x, y in utm]}})
    contexto = {tipo: [[ [round(v, 1) for v in proj(x, y)] for x, y in poly] for poly in poligonos(svg, cor)]
                for tipo, cor in (('mar', MAR), ('vizinhos', VIZINHOS))}
    (saida / 'contexto_mar_e_vizinhos.json').write_text(json.dumps(contexto), encoding='utf-8')
    bacias = [{'nome': b['nome'], 'e': round(proj(b['x'], b['y'])[0]), 'n': round(proj(b['x'], b['y'])[1])} for b in nomes_das_bacias(words)]
    fc = {'type': 'FeatureCollection', 'name': 'hidrografia_niteroi_utm23s',
          'crs': {'type': 'name', 'properties': {'name': 'urn:ogc:def:crs:EPSG::31983'}}, 'features': feats}
    (saida / 'hidrografia_niteroi_31983.geojson').write_text(json.dumps(fc), encoding='utf-8')
    (saida / 'bacias_rotulos.json').write_text(json.dumps(bacias, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{len(feats)} trechos, {total / 1000:.1f} km de linhas, {len(bacias)} bacias nomeadas')
    try:
        import geopandas as gpd
        gdf = gpd.read_file(saida / 'hidrografia_niteroi_31983.geojson').set_crs(31983, allow_override=True)
        gdf.to_file(saida / 'hidrografia_niteroi.gpkg', layer='hidrografia', driver='GPKG')
        from shapely.geometry import Polygon
        for tipo, polys in contexto.items():
            geoms = [Polygon(p) for p in polys if len(p) > 3]
            g = gpd.GeoDataFrame({'tipo': [tipo] * len(geoms)}, geometry=geoms, crs=31983)
            g.to_file(saida / 'hidrografia_niteroi.gpkg', layer=tipo, driver='GPKG')
        print('GeoPackage gerado (EPSG:31983): hidrografia, mar, vizinhos')
    except Exception as e:
        print('GeoPackage nao gerado:', e)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'saida')
