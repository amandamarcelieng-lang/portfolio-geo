"""Gera a minuta do memorial descritivo a partir de parcelamento-gleba.json. Uso: python memorial_gleba.py parcelamento-gleba.json memorial-descritivo.txt"""
import sys, json
d = json.load(open(sys.argv[1])); g = d["gleba"]; V = {v["id"]: v for v in g["vertices"]}
n = lambda x, c=2: f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
L = ["MEMORIAL DESCRITIVO (MINUTA) - GLEBA HIPOTÉTICA",
     "Pré-dimensionamento de parcelamento, nível de triagem. Gleba hipotética em Niterói/RJ, sem correspondência com imóvel real. Sem responsabilidade técnica.", "",
     f"Área: {n(g['area_m2'])} m² ({n(g['area_ha'], 4)} ha). Perímetro: {n(g['perimetro_m'])} m. Sistema: SIRGAS 2000 / UTM 23S (EPSG:31983). Azimutes contados do norte da quadrícula, no sentido horário.", "",
     "Descrição do perímetro:", ""]
p = lambda v: f"(E {n(v['E'])} m; N {n(v['N'])} m)"
for i, l in enumerate(g["lados"]):
    ini = f"Partindo do vértice {l['de']} {p(V[l['de']])},\n" if i == 0 else ""
    fim = ", fechando o perímetro." if i == len(g["lados"]) - 1 else ";"
    L.append(f"{ini}segue com azimute {l['az_dms']} e distância de {n(l['L'])} m até o vértice {l['ate']} {p(V[l['ate']])}{fim}")
L += ["", "Observação: minuta de exercício. Um memorial real exige levantamento de campo, confrontantes, matrícula e assinatura de profissional habilitado."]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(L) + "\n")
