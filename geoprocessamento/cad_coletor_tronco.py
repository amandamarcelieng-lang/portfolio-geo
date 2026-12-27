"""Desenho do coletor-tronco em DXF (metros): tubos por diâmetro, vista em perspectiva e corte com poço de visita.
Uso: python geoprocessamento/cad_coletor_tronco.py"""
import csv, math
from pathlib import Path
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

D = Path(__file__).resolve().parent.parent / "estudos/coletor-itaipu/revisao-rota-C"
n = lambda v: float(v.replace(",", "."))
T = list(csv.DictReader(open(D / "dimensionamento_rota_C.csv", encoding="utf-8-sig"), delimiter=";"))
doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.M; ms = doc.modelspace()
for nome, cor in (("TUBO", 5), ("ESGOTO", 3), ("PV", 7), ("TERRENO", 8), ("PESSOA", 4), ("COTA", 1), ("TEXTO", 7)):
    doc.layers.add(nome, color=cor)

def linha(pts, lay, fechada=False): ms.add_lwpolyline(pts, close=fechada, dxfattribs={"layer": lay})
def circulo(c, r, lay): ms.add_circle(c, r, dxfattribs={"layer": lay})
def texto(s, p, h=0.08, a=TA.MIDDLE_CENTER): ms.add_text(s, height=h, dxfattribs={"layer": "TEXTO"}).set_placement(p, align=a)

def boca(cx, cy, dn, yd):
    ri = dn / 2000; re = ri * 1.14          # espessura de parede assumida
    circulo((cx, cy), re, "TUBO"); circulo((cx, cy), ri, "TUBO")
    y = -ri + yd * 2 * ri; meia = math.sqrt(max(ri * ri - y * y, 0))
    a = math.degrees(math.atan2(y, meia))
    ms.add_arc((cx, cy), ri, 180 - a, a, dxfattribs={"layer": "ESGOTO"})
    linha([(cx - meia, cy + y), (cx + meia, cy + y)], "ESGOTO")
    return re

# 1. um tubo de cada diâmetro, em tamanho real, com a maior lâmina do trecho
texto("DIÂMETROS DA ROTA C (parede assumida)", (0, 1.15), 0.14, TA.LEFT)
x = 0.15
for dn in sorted({int(t["DN"]) for t in T}):
    yd = max(n(t["y_D"]) for t in T if int(t["DN"]) == dn)
    re = dn / 2000 * 1.14; x += re
    boca(x, 0.45, dn, yd)
    texto(f"DN {dn}", (x, -0.12)); texto(f"y/D {yd:.2f}".replace(".", ","), (x, -0.27), 0.06)
    x += re + 0.35

# 2. tubo DN 600 em perspectiva
cx, cy = 0.6, -2.0; dx, dy = 1.6, 0.75
re = boca(cx, cy, 600, 0.64)
m = math.hypot(dx, dy); px, py = -dy / m * re, dx / m * re
linha([(cx + px, cy + py), (cx + px + dx, cy + py + dy)], "TUBO")
linha([(cx - px, cy - py), (cx - px + dx, cy - py + dy)], "TUBO")
ang = math.degrees(math.atan2(dy, dx))
for f in (0.55, 1.0):
    ms.add_arc((cx + dx * f, cy + dy * f), re, ang - 90, ang + 90, dxfattribs={"layer": "TUBO"})
texto("TUBO DN 600 (perspectiva)", (cx + 0.6, cy - 0.65), 0.1)

# 3. corte no km 3,60: rua, poço de visita, coletor e pessoa de 1,70 m
t = next(t for t in T if n(t["ate_m"]) >= 3600)
H = n(t["prof_jus_m"]); dn = int(t["DN"]); ox, oy = 7.8, 0.0
linha([(ox - 1.2, oy), (ox + 2.2, oy)], "TERRENO")
w = 0.5                                     # poço de visita com 1,00 m de diâmetro interno
linha([(ox + 0.7 - w, oy), (ox + 0.7 - w, oy - H - 0.1), (ox + 0.7 + w, oy - H - 0.1), (ox + 0.7 + w, oy)], "PV")
linha([(ox + 0.4, oy), (ox + 1.0, oy), (ox + 1.0, oy + 0.05), (ox + 0.4, oy + 0.05)], "PV", True)
boca(ox + 0.7, oy - H + dn / 2000, dn, n(t["y_D"]))
p = ox - 0.6                                # pessoa
circulo((p, oy + 1.56), 0.13, "PESSOA")
linha([(p - 0.22, oy + 1.40), (p + 0.22, oy + 1.40), (p + 0.22, oy + 0.80), (p + 0.12, oy + 0.80), (p + 0.12, oy),
       (p + 0.02, oy), (p + 0.02, oy + 0.75), (p - 0.02, oy + 0.75), (p - 0.02, oy), (p - 0.12, oy),
       (p - 0.12, oy + 0.80), (p - 0.22, oy + 0.80)], "PESSOA", True)
linha([(p, oy), (p, oy - H)], "COTA")
for yy in (oy, oy - H): linha([(p - 0.1, yy), (p + 0.1, yy)], "COTA")
texto(f"{H:.2f} m".replace(".", ","), (p - 0.15, oy - H / 2), 0.14, TA.MIDDLE_RIGHT)
texto("1,70 m", (p - 0.35, oy + 0.9), 0.1, TA.MIDDLE_RIGHT)
texto("POÇO DE VISITA", (ox + 0.7, oy + 0.25), 0.12)
texto(f"Corte no km 3,60 · DN {dn}", (ox + 0.3, oy - H - 0.4), 0.14)
doc.styles.get("Standard").dxf.font = "arial.ttf"; doc.saveas(D / "coletor_tronco_desenho.dxf")

if __name__ == "__main__":
    print("ok:", D / "coletor_tronco_desenho.dxf")
