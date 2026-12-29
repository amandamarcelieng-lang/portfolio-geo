"""Detalhe da travessia no km 2,62 (rota C) e ordem de grandeza da elevatória na chegada à ETE (rotas A, B e C).
Uso: python geoprocessamento/travessia_e_chegada.py"""
import csv
from pathlib import Path
import ezdxf, openpyxl, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent.parent; D = R / "estudos/coletor-itaipu/revisao-rota-C"
n = lambda v: float(v.replace(",", "."))
def ler(p): return list(csv.DictReader(open(p, encoding="utf-8-sig"), delimiter=";"))
cot = [(n(c["dist_pv01_m"]), n(c["cota_terreno_m"]), c["rota"]) for c in ler(R / "estudos/coletor-itaipu/cotas_rotas_ABC_20m.csv")]
T = ler(D / "dimensionamento_rota_C.csv")

def fundo(s):
    t = next(t for t in T if s <= n(t["ate_m"]))
    return n(t["cota_fundo_jus_m"]) + n(t["decliv_m_por_m"]) * (n(t["ate_m"]) - s), int(t["DN"]) / 1000

X = [x for x, z, r in cot if r == "C" and 2540 <= x <= 2700]; Z = [z for x, z, r in cot if r == "C" and 2540 <= x <= 2700]
F = [fundo(x)[0] for x in X]; C = [fundo(x)[0] + fundo(x)[1] for x in X]
cob = 0.67 - (fundo(2620)[0] + fundo(2620)[1]); dn = round(fundo(2620)[1] * 1000)

# figura
plt.rcParams.update({"text.color": "#14202b", "axes.labelcolor": "#6b7a88", "xtick.color": "#6b7a88", "ytick.color": "#6b7a88", "font.size": 11})
fig, ax = plt.subplots(figsize=(9, 4.2), dpi=160)
ax.plot(X, Z, color="#0f9a6b", lw=2, label="Terreno")
ax.fill_between([2600, 2640], [fundo(2600)[0] - .2, fundo(2640)[0] - .2], [fundo(2600)[0] + fundo(2600)[1] + .2, fundo(2640)[0] + fundo(2640)[1] + .2], color="#b9c3cc", label="Envelope de concreto")
ax.fill_between(X, F, C, color="#0a84ff", label=f"Tubo DN {dn} (ferro fundido no trecho envelopado)")
ax.annotate(f"curso d'água\ncobertura {cob:.2f} m".replace(".", ","), (2620, .67), (2640, -.9), arrowprops=dict(arrowstyle="->", color="#6b7a88"))
ax.set_ylim(-1.4, 3.6); ax.set_xlabel("Distância a partir do PV-01 (m)"); ax.set_ylabel("Cota (m)")
ax.set_title("Km 2,62: proposta de travessia", loc="left", fontweight="bold"); ax.spines[:].set_visible(False); ax.tick_params(length=0)
ax.legend(loc="upper right", frameon=False, fontsize=9); ax.grid(alpha=.25); plt.tight_layout(); plt.savefig(R / "img/travessia_km262.png")

# DXF: x = distância (m), y = cota x 10
doc = ezdxf.new("R2010", setup=True); doc.units = ezdxf.units.M; ms = doc.modelspace(); ey = 10
for nome, cor in (("TERRENO", 3), ("TUBO", 5), ("ENVELOPE", 8), ("TEXTO", 7)): doc.layers.add(nome, color=cor)
pl = lambda pts, lay, f=False: ms.add_lwpolyline([(x, y * ey) for x, y in pts], close=f, dxfattribs={"layer": lay})
pl(list(zip(X, Z)), "TERRENO"); pl(list(zip(X, F)), "TUBO"); pl(list(zip(X, C)), "TUBO")
pl([(2600, fundo(2600)[0] - .2), (2640, fundo(2640)[0] - .2), (2640, fundo(2640)[0] + fundo(2640)[1] + .2), (2600, fundo(2600)[0] + fundo(2600)[1] + .2)], "ENVELOPE", True)
def tx(s, x, y, h=2.5): ms.add_text(s, height=h, dxfattribs={"layer": "TEXTO"}).set_placement((x, y))
tx("TRAVESSIA KM 2,62 - escala vertical 10x", 2540, 38, 3.5); tx(f"DN {dn} em ferro fundido, envelopado em concreto, 40 m", 2540, 32)
tx(f"cobertura no ponto baixo {cob:.2f} m".replace(".", ","), 2625, -10)
for x in range(2540, 2701, 20): tx(f"{x}", x, -16, 2)
doc.saveas(D / "travessia_km262.dxf")

# elevatória na chegada: mesma curva de custo usada na elevatória do km 0,9
wb = openpyxl.Workbook(); w = wb.active; w.title = "Chegada ETE"
w.append(["rota", "vazão (L/s)", "cota do terreno (m)", "cota de chegada (m)", "altura manométrica (m)", "potência (kW)", "motor adotado (kW)", "custo com BDI (R$)"])
motor = {"A": 20, "B": 25, "C": 25}; out = {}
for k, r in enumerate("ABC", start=2):
    u = ler(D / f"dimensionamento_rota_{r}.csv")[-1]; q, zt, zf = n(u["Q_fim_Ls"]), n(u["cota_terreno_jus_m"]), n(u["cota_fundo_jus_m"])
    w.append([r, q, zt, zf, f"=C{k}-D{k}+2", f"=9.81*B{k}/1000*E{k}/0.65", motor[r], f"=134425*G{k}^-0.4818*G{k}*2*2.8*1.2418"])
    out[r] = (9.81 * q / 1000 * (zt - zf + 2) / .65, 134425 * motor[r] ** -0.4818 * motor[r] * 2 * 2.8 * 1.2418)
w.append(["Premissas: 2 m de perdas, rendimento 65%, 1 bomba + 1 reserva, curva UFMG 2010 atualizada por INCC (aprox.). Ordem de grandeza."])
for c in "ABCDEFGH": w.column_dimensions[c].width = 22
wb.save(D / "AmandaRodrigues_ColetorItaipu_Planilha_Elevatoria.xlsx")
for r, (p, c) in out.items(): print(r, "potencia", round(p, 1), "kW | custo", round(c / 1e6, 2), "mi")
print("cobertura", round(cob, 2), "DN", dn)
