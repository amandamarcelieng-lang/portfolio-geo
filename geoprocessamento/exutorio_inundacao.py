"""Verificação eliminatória da gleba: cota do terreno e do fundo da galeria no exutório x cota do corpo receptor (nível de triagem).
Uso: python exutorio_inundacao.py DRENAGEM.json _parc.pkl _land.npy _grade.json SAIDA.json"""
import sys, json, pickle, numpy as np
from shapely.geometry import Point
from shapely.ops import nearest_points
D = json.load(open(sys.argv[1])); P = pickle.load(open(sys.argv[2], "rb")); A = np.load(sys.argv[3]); g = json.load(open(sys.argv[4]))
ox, oy, px = g["origem"][0], g["origem"][1], g["px"]
def cel(x, y):
    c, r = int((x - ox) / px), int((oy - y) / px); return A[r - 1:r + 2, c - 1:c + 2]
COB = 1.0; rio = P["rio"]; gal = []
for G in D["galerias"]:
    x, y = G["exutorio_xy"]; z = float(np.nanmean(cel(x, y)))
    prof = G["prof_exutorio_m"]; fundo = z - prof
    pr = nearest_points(Point(x, y), rio)[1]; zr = float(np.nanmin(cel(pr.x, pr.y)))
    gal.append(dict(id=G["id"], cota_terreno_exutorio_m=round(z, 2), profundidade_fundo_m=round(prof, 2), cota_fundo_exutorio_m=round(fundo, 2),
                    distancia_ao_rio_m=round(Point(x, y).distance(rio), 1), cota_rio_modelo_m=round(zr, 2), folga_sobre_rio_m=round(fundo - zr, 2)))
out = dict(fonte="Copernicus GLO-30 (modelo de superfície, 30 m), média 3x3 células; cota do rio = menor célula vizinha ao ponto mais próximo", galerias=gal,
           cota_terreno_gleba_m=[D["terreno"]["cota_min_m"], D["terreno"]["cota_max_m"]],
           leitura=("No modelo de 30 m, o fundo da galeria no exutório fica abaixo da cota do rio em %d de %d galerias (%s a %s m). Essas diferenças são menores que o erro do dado (modelo de superfície, margens e vegetação), então a descarga por gravidade não está confirmada nem descartada: depende de levantamento topográfico e do nível de cheia do rio." % (sum(x["folga_sobre_rio_m"] < 0 for x in gal), len(gal), ("%.1f" % -max(x["folga_sobre_rio_m"] for x in gal)).replace(".", ","), ("%.1f" % -min(x["folga_sobre_rio_m"] for x in gal)).replace(".", ",")) if any(x["folga_sobre_rio_m"] < 0 for x in gal) else "O fundo das galerias fica acima da cota do rio no modelo de 30 m; a descarga por gravidade é plausível, mas o dado não mostra a calha. Nível de cheia e mancha de inundação continuam sem verificação."))
json.dump(out, open(sys.argv[5], "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False))
