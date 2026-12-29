# -*- coding: utf-8 -*-
"""Gera o DXF, a prancha de implantação e corte, o memorial, a imagem de capa e o pacote .zip do lote.

Rodar depois de lote_analise_mdt2m.py e lote_qgis_mdt2m.py (Python comum, com ezdxf e Pillow; usa o Edge para o PDF):
    python lote_documentos_mdt2m.py

A prancha de implantação é desenhada lendo o próprio DXF gravado, para os dois não divergirem.
"""
import html, json, math, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path
import ezdxf
from ezdxf.enums import TextEntityAlignment
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
ESTUDO = RAIZ / "estudos/restricoes-lote"
R = json.loads((RAIZ / "geoprocessamento/dados/lote_resultados.json").read_text(encoding="utf-8"))
G, A, P_, C, V, PA, AG, CO = R["geo"], R["areas"], R["pct"], R["casa"], R["vagas"], R["passarela"], R["agua"], R["corte"]
AUTORA = "Amanda M. P. Rodrigues — Estudante de Engenharia"
FONTE = R["fonte"]
NOMES = ["V1", "V2", "V3", "V4", "V5"]
LOTE = [tuple(p) for p in G["lote"]]
AZ = ["156°48'", "126°15'", "90°00'", "0°00'", "270°00'"]
DIST = ["22,85", "18,60", "39,00", "32,00", "63,00"]


def br(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


T1 = C["cota"]; T2 = T1 + C["pe_direito"]; T3 = T2 + C["pe_direito"]

# ====================================================================== DXF
EX = (696212.0, 696322.0, 7466708.0, 7466770.0)        # janela da implantação
CDX, CBASE_Y, CBASE_Z = 696372.0, 7466738.0, C["cota"]  # posição do corte no modelo: x = CDX + (N - N_casa)


def cortar_linha(pts):
    """Divide uma polilinha nos trechos dentro da janela da implantação."""
    res, atual = [], []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t0, t1, fora = 0.0, 1.0, False
        for p, q in ((-(x1 - x0), x0 - EX[0]), (x1 - x0, EX[1] - x0), (-(y1 - y0), y0 - EX[2]), (y1 - y0, EX[3] - y0)):
            if p == 0:
                fora = fora or q < 0
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        if fora or t0 > t1:
            continue
        a = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0); b = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
        if atual and math.dist(atual[-1], a) < 1e-6:
            atual.append(b)
        else:
            if len(atual) > 1:
                res.append(atual)
            atual = [a, b]
    if len(atual) > 1:
        res.append(atual)
    return res


def cortar_poligono(anel):
    """Sutherland-Hodgman contra a janela."""
    pts = anel[:-1] if anel[0] == anel[-1] else anel
    for eixo, lim, sinal in ((0, EX[0], 1), (0, EX[1], -1), (1, EX[2], 1), (1, EX[3], -1)):
        saida = []
        for i, b in enumerate(pts):
            a = pts[i - 1]
            da, db = sinal * (a[eixo] - lim), sinal * (b[eixo] - lim)
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                saida.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if db >= 0:
                saida.append(tuple(b))
        pts = saida
        if not pts:
            break
    return pts


doc = ezdxf.new("R2010", setup=True)
doc.units = ezdxf.units.M
doc.header["$LASTSAVEDBY"] = "Amanda M. P. Rodrigues"
msp = doc.modelspace()
doc.styles.get("Standard").dxf.font = "arial.ttf"
CAMADAS = {"LOTE_DECLIV_BAIXA": 3, "LOTE_DECLIV_ALTA": 2, "LOTE_RECUOS": 9, "LOTE_APP": 1, "RUAS": 8, "RUAS_EIXO": 8,
           "EDIFICACOES": 8, "CURVAS": 33, "LOTE_LIMITE": 6, "RECUO_LINHA": 8, "CASA_PREENCH": 151, "CASA": 5, "TEXTO": 7,
           "ACESSO_RAMPA": 9, "ACESSO_VAGAS": 9, "ACESSO_PASSARELA": 9, "COTAS": 8, "VERTICES": 7, "LINHA_CORTE": 7,
           "NORTE": 7, "CORTE_TERRENO": 33, "CORTE_TERRENO_FINAL": 33, "CORTE_SOLO": 32, "CORTE_ESCAVACAO": 1,
           "CORTE_ATERRO": 3, "CORTE_MUROS": 8, "CORTE_EDIF": 5, "CORTE_DIVISA": 6}
for nome, cor in CAMADAS.items():
    doc.layers.add(nome, color=cor)


def hatch(camada, aneis):
    if not aneis or len(aneis[0]) < 3:
        return
    h = msp.add_hatch(color=256, dxfattribs={"layer": camada})
    for k, anel in enumerate(aneis):
        if len(anel) >= 3:
            h.paths.add_polyline_path(anel, is_closed=True, flags=1 if k == 0 else 0)


def pl(camada, pts, fechada=False):
    msp.add_lwpolyline([tuple(p[:2]) for p in pts], close=fechada, dxfattribs={"layer": camada})


def txt(camada, s, x, y, h, ali=TextEntityAlignment.MIDDLE_CENTER, rot=0):
    msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": camada}).set_placement((x, y), align=ali)


for p in G["ruas_faixa"]:
    anel = cortar_poligono([tuple(q) for q in p[0]])
    if len(anel) > 2:
        pl("RUAS", anel, True)
for l in G["ruas_eixo"]:
    for t in cortar_linha(l):
        pl("RUAS_EIXO", t)
for p in G["edificacoes"]:
    anel = cortar_poligono([tuple(q) for q in p[0]])
    if len(anel) > 2:
        pl("EDIFICACOES", anel, True)
for cv in G["curvas"]:
    for t in cortar_linha(cv["pts"]):
        msp.add_lwpolyline(t, dxfattribs={"layer": "CURVAS", "elevation": cv["cota"]})
for chave, camada in [("baixa", "LOTE_DECLIV_BAIXA"), ("alta", "LOTE_DECLIV_ALTA"), ("recuos", "LOTE_RECUOS"), ("app", "LOTE_APP")]:
    for p in G["quadro"][chave]:
        hatch(camada, p)
for p in G["envelope"]:
    pl("RECUO_LINHA", p[0][:-1], True)
pl("LOTE_LIMITE", LOTE, True)
for camada, chave in [("ACESSO_RAMPA", "rampa"), ("ACESSO_VAGAS", "vagas"), ("ACESSO_PASSARELA", "passarela")]:
    for p in G[chave]:
        hatch(camada, p); pl(camada, p[0][:-1], True)
for p in G["casa"]:
    hatch("CASA_PREENCH", p); pl("CASA", p[0][:-1], True)
txt("TEXTO", f"SOBRADO {C['area_pav']} m² x {C['pav']} pav.", C["cx"], C["cy"] + 0.9, 1.1)
txt("TEXTO", f"{br(C['larg'], 2)} x {br(C['prof'], 2)} m - térreo {br(T1, 2)}", C["cx"], C["cy"] - 1.2, 0.9)
txt("TEXTO", "2 VAGAS", V["centro"][0], V["centro"][1] + 0.6, 0.9)
txt("TEXTO", f"cota {br(V['cota'], 2)}", V["centro"][0], V["centro"][1] - 0.8, 0.8)
meio = G["passarela"][0][0]
txt("TEXTO", "passarela", sum(p[0] for p in meio[:4]) / 4, sum(p[1] for p in meio[:4]) / 4 + 1.4, 0.8)
centro = (sum(p[0] for p in LOTE) / 5, sum(p[1] for p in LOTE) / 5)
estilo = dict(dimlfac=1, dimtxt=1.1, dimasz=0.7, dimexe=0.4, dimexo=0.4, dimtsz=0.45, dimdec=2, dimdsep=ord(","), dimzin=0, dimgap=0.3, dimtxsty="Standard")
for i, (p, q) in enumerate(zip(LOTE, LOTE[1:] + LOTE[:1])):
    nx, ny = (q[1] - p[1]), -(q[0] - p[0])
    fora = 1 if ((p[0] + q[0]) / 2 - centro[0]) * nx + ((p[1] + q[1]) / 2 - centro[1]) * ny > 0 else -1
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    ang -= 180 if ang > 90 else -180 if ang <= -90 else 0      # texto da cota nunca de cabeça para baixo
    d = 3.4
    nn = math.hypot(nx, ny)
    base = (p[0] + fora * nx / nn * d, p[1] + fora * ny / nn * d)
    msp.add_linear_dim(base=base, p1=p, p2=q, angle=ang, override=estilo, dxfattribs={"layer": "COTAS"}).render()
for nome, p in zip(NOMES, LOTE):
    msp.add_circle(p, 0.55, dxfattribs={"layer": "VERTICES"})
    dx, dy = p[0] - centro[0], p[1] - centro[1]; n = math.hypot(dx, dy)
    txt("VERTICES", nome, p[0] + dx / n * 2.2, p[1] + dy / n * 2.2, 1.2)
for n0, n1 in ((7466717.0, CO["casa_y"][0] - 0.6), (CO["casa_y"][1] + 0.6, 7466757.6),
               (7466759.8, 7466762.4)):   # interrompida no texto da cota de 63,00
    pl("LINHA_CORTE", [(CO["x"], n0), (CO["x"], n1)])
for y in (7466715.2, 7466763.8):
    txt("TEXTO", "A", CO["x"], y, 1.5)
pl("NORTE", [(696316.0, 7466758.0), (696316.0, 7466765.0)])
pl("NORTE", [(696315.0, 7466762.0), (696316.0, 7466765.0), (696317.0, 7466762.0)])
txt("TEXTO", "N", 696316.0, 7466767.0, 1.6)

# ------------------------------------------------ corte A-A (desenhado em metros, sem exagero vertical)
yc = C["cy"]


def cx_(n):
    return CDX + (n - yc)


def cz_(z):
    return CBASE_Y + (z - CBASE_Z)


perfil = [(n, z) for n, z in zip(CO["y"], CO["z"]) if 7466720 <= n <= 7466760]


def z_em(n):
    for (a, za), (b, zb) in zip(perfil, perfil[1:]):
        if a <= n <= b:
            return za + (zb - za) * (n - a) / (b - a)
    raise ValueError(n)


ya, yb = CO["casa_y"]
sul, norte = ya - 1.2, yb            # plataforma: folga de 1,2 m no lado do corte (arrimo) e até a face norte
natural = [(n, z) for n, z in perfil]
final = [(n, z) for n, z in perfil if n < sul] + [(sul, z_em(sul)), (sul, T1), (norte, T1), (norte, z_em(norte))] + \
        [(n, z) for n, z in perfil if n > norte]
z_min = min(z for _, z in perfil) - 3
hatch("CORTE_SOLO", [[(cx_(n), cz_(z)) for n, z in final] + [(cx_(perfil[-1][0]), cz_(z_min)), (cx_(perfil[0][0]), cz_(z_min))]])


def entre(n0, n1):
    return [(n0, z_em(n0))] + [(n, z) for n, z in perfil if n0 < n < n1] + [(n1, z_em(n1))]


# cruzamento do terreno natural com a plataforma
cruz = None
for (a, za), (b, zb) in zip(entre(sul, norte), entre(sul, norte)[1:]):
    if (za - T1) * (zb - T1) <= 0 and za != zb:
        cruz = a + (b - a) * (za - T1) / (za - zb); break
if cruz:
    hatch("CORTE_ESCAVACAO", [[(cx_(n), cz_(z)) for n, z in entre(sul, cruz)] + [(cx_(sul), cz_(T1))]])
    hatch("CORTE_ATERRO", [[(cx_(n), cz_(z)) for n, z in entre(cruz, norte)] + [(cx_(norte), cz_(T1))]])
pl("CORTE_TERRENO", [(cx_(n), cz_(z)) for n, z in entre(sul, norte)])
pl("CORTE_TERRENO_FINAL", [(cx_(n), cz_(z)) for n, z in final])
for n in (sul, norte):
    z = z_em(n)
    base, topo = (min(z, T1) - 0.5, max(z, T1) + 0.2)
    muro = [(cx_(n) - 0.2, cz_(base)), (cx_(n) + 0.2, cz_(base)), (cx_(n) + 0.2, cz_(topo)), (cx_(n) - 0.2, cz_(topo))]
    hatch("CORTE_MUROS", [muro]); pl("CORTE_MUROS", muro, True)
for z0, z1 in ((T1, T2), (T2, T3)):
    pl("CORTE_EDIF", [(cx_(ya), cz_(z0)), (cx_(yb), cz_(z0)), (cx_(yb), cz_(z1)), (cx_(ya), cz_(z1))], True)
pl("CORTE_EDIF", [(cx_(ya) - 0.3, cz_(T3) + 0.25), (cx_(yb) + 0.3, cz_(T3) + 0.25)])
pl("CORTE_EDIF", [(cx_(ya) - 0.3, cz_(T3)), (cx_(yb) + 0.3, cz_(T3))])
for n, rot in zip(CO["divisas_y"], ["Divisa sul", "Divisa norte"]):
    z = z_em(n)
    pl("CORTE_DIVISA", [(cx_(n), cz_(z) - 1.2), (cx_(n), cz_(z) + 1.4)])
    txt("TEXTO", rot, cx_(n), cz_(z) + 2.2 if rot == "Divisa sul" else cz_(z) - 2.2, 0.8)
for z, rot in ((T1, "Térreo"), (T2, "1º pav."), (T3, "Cobertura")):
    txt("TEXTO", f"{rot} {br(z, 2)}", cx_(yb) + 1.2, cz_(z), 0.8, TextEntityAlignment.MIDDLE_LEFT)
    msp.add_line((cx_(yb), cz_(z)), (cx_(yb) + 1.0, cz_(z)), dxfattribs={"layer": "COTAS"})
txt("TEXTO", "Térreo", cx_((ya + yb) / 2), cz_(T1) + 1.5, 0.8)
txt("TEXTO", "1º pavimento", cx_((ya + yb) / 2), cz_(T2) + 1.5, 0.8)
txt("TEXTO", "CORTE (terra retirada)", cx_(sul) - 0.8, cz_(T1) - 0.9, 0.8, TextEntityAlignment.MIDDLE_RIGHT)
txt("TEXTO", "ATERRO", cx_(yb) + 1.0, cz_(T1) - 1.7, 0.8, TextEntityAlignment.MIDDLE_LEFT)
txt("TEXTO", "Muro de arrimo", cx_(sul) - 1.0, cz_(z_em(sul)) + 2.4, 0.8, TextEntityAlignment.MIDDLE_RIGHT)
txt("TEXTO", "CORTE A-A", cx_(yc), cz_(T3) + 3.0, 1.4)
txt("TEXTO", "Tracejado: terreno antes da obra", cx_(yc), cz_(z_min) - 1.2, 0.8)
doc.linetypes.get("DASHED")
doc.layers.get("CORTE_TERRENO").dxf.linetype = "DASHED"
doc.layers.get("LINHA_CORTE").dxf.linetype = "DASHDOT"
doc.layers.get("RECUO_LINHA").dxf.linetype = "DASHED"
doc.layers.get("RUAS_EIXO").dxf.linetype = "DASHDOT"
doc.header["$LTSCALE"] = 2.0
for nome, cor in {"LOTE_DECLIV_BAIXA": "8fd0aa", "LOTE_DECLIV_ALTA": "f2d27a", "LOTE_RECUOS": "b9c4d0", "LOTE_APP": "ee9a8a",
                  "CASA_PREENCH": "9dbdf2", "CORTE_SOLO": "cdb49c", "CORTE_ESCAVACAO": "ee9a8a", "CORTE_ATERRO": "8fd0aa",
                  "ACESSO_RAMPA": "c4bba8", "ACESSO_VAGAS": "c4bba8", "ACESSO_PASSARELA": "c4bba8", "CORTE_MUROS": "7c8794",
                  "LOTE_LIMITE": "d6246a", "CASA": "3b82d6", "CORTE_EDIF": "3b82d6", "CORTE_DIVISA": "d6246a", "COTAS": "3a4754"}.items():
    doc.layers.get(nome).rgb = tuple(bytes.fromhex(cor))
for h in msp.query("HATCH"):
    h.transparency = 0.45
DXF = ESTUDO / "AmandaRodrigues_Lote_CAD_Implantacao.dxf"
doc.saveas(DXF)
assert not doc.audit().errors

# ====================================================================== SVG lido do DXF
d2 = ezdxf.readfile(DXF)
ESTILO = {  # camada: (preenchimento, traço, espessura mm, tracejado)
    "RUAS": ("#e4e9ee", "none", 0, ""), "RUAS_EIXO": ("none", "#aab4be", .2, "3 1 .6 1"), "EDIFICACOES": ("#eaeef2", "#c2cad3", .18, ""),
    "CURVAS": ("none", "#d9cbb9", .18, ""), "LOTE_DECLIV_BAIXA": ("#cfe9d9", "none", 0, ""), "LOTE_DECLIV_ALTA": ("#fbeac0", "none", 0, ""),
    "LOTE_RECUOS": ("#e9edf2", "none", 0, ""), "LOTE_APP": ("#f6c9c0", "none", 0, ""), "RECUO_LINHA": ("none", "#7e8a96", .22, "2 1.2"),
    "LOTE_LIMITE": ("none", "#d6246a", .6, ""), "ACESSO_RAMPA": ("#d8d3c8", "#6b625a", .22, ""), "ACESSO_VAGAS": ("#d8d3c8", "#6b625a", .3, ""),
    "ACESSO_PASSARELA": ("#d8d3c8", "#6b625a", .25, ""), "CASA_PREENCH": ("#d6e4fb", "none", 0, ""), "CASA": ("none", "#1f5fae", .5, ""),
    "COTAS": ("none", "#5b6672", .16, ""), "VERTICES": ("#ffffff", "#15202b", .3, ""), "LINHA_CORTE": ("none", "#15202b", .3, "5 1.2 .8 1.2"),
    "NORTE": ("none", "#15202b", .4, ""), "CORTE_SOLO": ("#efe6de", "none", 0, ""), "CORTE_ESCAVACAO": ("#f8d8d2", "none", 0, ""),
    "CORTE_ATERRO": ("#cfe9d9", "none", 0, ""), "CORTE_TERRENO": ("none", "#8a6a48", .35, "2 1.2"), "CORTE_TERRENO_FINAL": ("none", "#8a6a48", .6, ""),
    "CORTE_MUROS": ("#7c8794", "#3a4754", .25, ""), "CORTE_EDIF": ("none", "#1f5fae", .5, ""), "CORTE_DIVISA": ("none", "#d6246a", .3, "2.5 1.2"),
    "TEXTO": ("#15202b", "none", 0, ""),
}
ORDEM = ["RUAS", "RUAS_EIXO", "EDIFICACOES", "CURVAS", "CORTE_SOLO", "CORTE_ESCAVACAO", "CORTE_ATERRO", "LOTE_DECLIV_BAIXA",
         "LOTE_DECLIV_ALTA", "LOTE_RECUOS", "LOTE_APP", "RECUO_LINHA", "LOTE_LIMITE", "ACESSO_RAMPA", "ACESSO_VAGAS",
         "ACESSO_PASSARELA", "CASA_PREENCH", "CASA", "CORTE_EDIF", "CORTE_TERRENO", "CORTE_TERRENO_FINAL", "CORTE_MUROS",
         "CORTE_DIVISA", "LINHA_CORTE", "COTAS", "VERTICES", "NORTE", "TEXTO"]


def svg(x0, x1, y0, y1, larg_mm, alt_mm, filtro):
    """Desenha a janela [x0,x1]×[y0,y1] do DXF; larg_mm/(x1-x0) define a escala."""
    k = larg_mm / (x1 - x0)

    def P2(p):
        return f"{(p[0] - x0) * k:.2f},{(y1 - p[1]) * k:.2f}"

    partes = {c: [] for c in ORDEM}

    def emitir(e):
        c = e.dxf.layer if e.dxf.layer in partes else "COTAS"
        fill, stroke, w, dash = ESTILO[c]
        sty = f'stroke="{stroke}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "")
        t = e.dxftype()
        if t == "HATCH":
            d = ""
            for path in e.paths:
                d += "M" + " L".join(P2(v) for v in path.vertices) + " Z "
            partes[c].append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="none"/>')
        elif t == "LWPOLYLINE":
            pts = " ".join(P2(p) for p in e.get_points("xy"))
            tag = "polygon" if e.closed else "polyline"
            fc = fill if c in ("RUAS", "EDIFICACOES") else "none"
            partes[c].append(f'<{tag} points="{pts}" fill="{fc}" {sty}/>')
        elif t == "LINE":
            a, b = P2(e.dxf.start).split(","), P2(e.dxf.end).split(",")
            partes[c].append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" {sty}/>')
        elif t == "CIRCLE":
            a = P2(e.dxf.center).split(",")
            partes[c].append(f'<circle cx="{a[0]}" cy="{a[1]}" r="{e.dxf.radius * k:.2f}" fill="#fff" {sty}/>')
        elif t in ("TEXT", "MTEXT"):
            al, p1, p2 = (e.get_placement() if t == "TEXT" else (None, e.dxf.insert, None))
            a = P2(p1).split(",")
            h = (e.dxf.height if t == "TEXT" else e.dxf.char_height) * 2.0
            anc = "middle"
            if al is not None and al.name.endswith("LEFT"):
                anc = "start"
            elif al is not None and al.name.endswith("RIGHT"):
                anc = "end"
            s = e.dxf.text if t == "TEXT" else e.plain_text()
            rot = e.dxf.rotation if t == "TEXT" else e.get_rotation()
            if t == "MTEXT" and (rot > 90.5 or rot < -90.5) and rot < 269.5:
                rot -= 180
            cor = {"Divisa sul": "#d6246a", "Divisa norte": "#d6246a", "CORTE (terra retirada)": "#a3300d", "ATERRO": "#2f6b45"}.get(s, "#15202b")
            tr = f' transform="rotate({-rot:.1f} {a[0]} {a[1]})"' if rot else ""
            partes["TEXTO"].append(f'<text x="{a[0]}" y="{a[1]}" font-size="{h * 1.2:.2f}" text-anchor="{anc}" dominant-baseline="central" '
                                   f'fill="{cor}"{tr}>{html.escape(s)}</text>')
        elif t == "DIMENSION":
            for v in e.virtual_entities():
                if v.dxftype() != "POINT":
                    if v.dxf.layer in ("0", "Defpoints"):
                        v.dxf.layer = "COTAS"
                    emitir(v)
        elif t == "INSERT":
            for v in e.virtual_entities():
                v.dxf.layer = e.dxf.layer
                emitir(v)

    for e in d2.modelspace():
        if filtro(e):
            emitir(e)
    corpo = "".join("".join(partes[c]) for c in ORDEM)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg_mm}mm" height="{alt_mm}mm" viewBox="0 0 {larg_mm} {alt_mm}" '
            f'font-family="Segoe UI, sans-serif">{corpo}</svg>')


def e_corte(e):
    if e.dxf.layer.startswith("CORTE_"):
        return True
    if e.dxftype() == "TEXT":
        return e.dxf.insert.x > 696335 and e.dxf.text != "CORTE A-A" and not e.dxf.text.startswith("Tracejado")
    if e.dxftype() == "LINE":
        return e.dxf.start.x > 696335
    return False


def e_planta(e):
    return not e_corte(e) and not (e.dxftype() == "TEXT" and e.dxf.insert.x > 696335)


# planta 1:400 -> 1 m = 2,5 mm; corte 1:250 -> 1 m = 4 mm
W_PL, H_PL = 270.0, 146.0
px0, px1 = 696221.0, 696221.0 + W_PL / 2.5
py1 = 7466769.0; py0 = py1 - H_PL / 2.5
planta_svg = svg(px0, px1, py0, py1, W_PL, H_PL, e_planta)
W_CO, H_CO = 270.0, 92.0
kx0 = cx_(CO["divisas_y"][0] - 8.0); kx1 = kx0 + W_CO / 4
ky1 = cz_(max(T3 + 1.6, z_em(CO["divisas_y"][0]) + 3.5)); ky0 = ky1 - H_CO / 4
corte_svg = svg(kx0, kx1, ky0, ky1, W_CO, H_CO, e_corte)


def barra(total, mm_por_m):
    seg = total / 4 * mm_por_m
    r = "".join(f'<rect x="{2 + i * seg}" y="4" width="{seg}" height="1.6" fill="{"#15202b" if i % 2 == 0 else "#fff"}" stroke="#15202b" stroke-width=".2"/>' for i in range(4))
    return (f'<svg width="{total * mm_por_m + 8}mm" height="7mm" viewBox="0 0 {total * mm_por_m + 8} 7" font-family="Segoe UI" font-size="2.8">'
            f'{r}<text x="2" y="3" text-anchor="middle">0</text><text x="{2 + total * mm_por_m}" y="3" text-anchor="middle">{total} m</text></svg>')


legenda = [("#cfe9d9", "Melhor área (&lt; 30%)"), ("#fbeac0", "Edificável íngreme (≥ 30%)"), ("#e9edf2", "Recuos adotados"),
           ("#f6c9c0", "APP (não construir)"), ("#d6e4fb", "Sobrado proposto"), ("#d8d3c8", "Vagas e passarela"),
           ("#d6246a", "Limite do lote"), ("#efe6de", "Terreno (corte)")]


def tabela(linhas, cab=None, total=False):
    h = "<table>" + (("<tr class=cab>" + "".join(f"<td>{c}</td>" for c in cab) + "</tr>") if cab else "")
    for i, l in enumerate(linhas):
        cls = ' class="tot"' if total and i == len(linhas) - 1 else ""
        h += f"<tr{cls}>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>"
    return h + "</table>"


nota_corte = (f"Perfil do MDT de 2 m. Na linha A-A: corte {br(CO['corte_linha'], 1)} m, aterro {br(CO['aterro_linha'], 1)} m. "
              f"No pior ponto da casa: corte {br(C['corte_max'], 1)} m, aterro {br(C['aterro_max'], 1)} m. Exige contenção. Tracejado: terreno antes da obra.")
preservar = round(0.5 * R["lote"]["area"])
PRANCHA = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Implantação e corte - lote em encosta</title><style>
@page{{size:420mm 297mm;margin:0}} *{{box-sizing:border-box}} html,body{{margin:0;padding:0}}
body{{width:420mm;height:297mm;position:relative;font-family:'Segoe UI',sans-serif;color:#15202b;background:#fff;overflow:hidden}}
.q{{position:absolute}} .col{{display:flex;flex-direction:column;gap:3.2mm}} h1{{margin:0;font-size:21pt}} h2{{margin:0 0 1.5mm;font-size:11.5pt}} .c{{color:#5b6672;font-size:8.5pt}}
.moldura{{border:.35mm solid #15202b;background:#f8fafb;overflow:hidden}}
table{{width:100%;border-collapse:collapse;font-size:8.2pt;line-height:1.25}} td{{padding:.45mm 2mm}} td+td{{text-align:right;white-space:nowrap}}
tr:nth-child(odd){{background:#f4f6f8}} tr.tot{{background:#e7f1fd;font-weight:700}}
ul{{margin:0;padding-left:3.5mm;font-size:8pt;line-height:1.45}}
.leg{{display:grid;grid-template-columns:1fr 1fr;gap:1.2mm 4mm;font-size:8pt}} .leg i{{display:inline-block;width:7mm;height:3.4mm;margin-right:2mm;vertical-align:middle;border:.2mm solid #b9c2cc}}
</style></head><body>
<div class="q" style="left:7mm;top:7mm;width:406mm;height:283mm;border:.5mm solid #15202b"></div>
<div class="q" style="left:13mm;top:10mm"><h1>ESTUDO DE IMPLANTAÇÃO · LOTE EM ENCOSTA</h1><div class="c">Lote fictício em Viçoso Jardim, Niterói/RJ · o que dá para construir</div></div>
<div class="q c" style="right:13mm;top:10mm;text-align:right;line-height:1.55">SIRGAS 2000 / UTM 23S (EPSG:31983)<br>Prancha 02/02 · A3 paisagem · Dezembro/2026<br><b>Elaboração: {AUTORA}</b></div>
<div class="q" style="left:13mm;top:25mm;width:270mm;display:flex;justify-content:space-between;align-items:baseline"><h2>1 · Implantação</h2><span class="c">Escala 1:400 · cotas em metros · curvas de 2 em 2 m</span></div>
<div class="q moldura" style="left:13mm;top:31mm;width:270mm;height:146mm">{planta_svg}<div class="q" style="left:3mm;bottom:2mm">{barra(20, 2.5)}</div></div>
<div class="q" style="left:13mm;top:181mm;width:270mm;display:flex;justify-content:space-between;align-items:baseline"><h2>2 · Corte A-A</h2><span class="c">Escala 1:250 · S (esquerda) para N (direita)</span></div>
<div class="q moldura" id="corte" style="left:13mm;top:187mm;width:270mm;height:92mm">{corte_svg}<div class="q c" style="left:4mm;bottom:2mm">{nota_corte}</div><div class="q" style="right:3mm;bottom:8mm">{barra(8, 4)}</div></div>
<div class="q c" style="left:13mm;top:281.5mm;font-size:7.4pt">Relevo: {FONTE['orgao']}, {FONTE['nome']}, 2 m, zenodo.org/records/15608807 (CC BY 4.0; consulta em {FONTE['consulta']}). Vetores: SIGeo Niterói (21/12/2026). DXF gerado em Python.</div>
<div class="q col" style="left:290mm;top:27mm;width:117mm"><div><h2>3 · Quadro de áreas</h2>{tabela([
    ["Melhor área (&lt; 30%)", f"{br(A['baixa'])} m²", f"{br(P_['baixa'], 1)}%"],
    ["Edificável íngreme (≥ 30%)", f"{br(A['alta'])} m²", f"{br(P_['alta'], 1)}%"],
    ["Recuos adotados", f"{br(A['recuos'])} m²", f"{br(P_['recuos'], 1)}%"],
    ["APP (não construir)", f"{br(A['app'])} m²", f"{br(P_['app'], 1)}%"],
    ["Total do lote", f"{br(R['lote']['area'])} m²", "100,0%"]], total=True)}</div>
<div><h2>4 · Parâmetros da zona ZCA+2</h2>{tabela([
    ["Taxa de ocupação (30%)", "522 m²", f"{br(C['area_pav'])} m²"], ["Área construída (coef. 0,3)", "522 m²", f"{br(C['area_total'])} m²"],
    ["Pavimentos", "2", "2"], ["Recuo frontal (via local)", "3,00 m", "atendido"], ["Laterais e fundo (até 10 m alt.)", "dispensados*", f"{br(C['dist_divisas'], 1)} m ou mais"],
    ["Preservação de vegetação (50%)", f"mín. {br(preservar)} m²", "reservar"], ["Unidades (1 a cada 500 m²)", "até 3", "1"], ["Lote mínimo / testada", "1.000 m² / 16 m", "atendidos"]],
    cab=["", "Permitido", "Adotado"])}</div>
<div><h2>5 · Vértices (SIRGAS 2000 / UTM 23S)</h2>{tabela(
    [[f"{n} · {z}", br(x), br(y)] for n, z, (x, y) in zip(NOMES, AZ, LOTE)], cab=["Vértice · azimute", "E (m)", "N (m)"])}</div>
<div><h2>6 · Implantação</h2>{tabela([
    ["Casa", f"{br(C['larg'], 2)} × {br(C['prof'], 2)} m · {C['pav']} pav."], ["Térreo / 1º pav. / cobertura", f"{br(T1, 2)} / {br(T2, 2)} / {br(T3, 2)}"],
    ["Corte / aterro máximos na casa", f"{br(C['corte_max'], 1)} m / {br(C['aterro_max'], 1)} m"],
    ["Vagas (2), cota / corte máximo", f"{br(V['cota'], 2)} / {br(V['corte_max'], 1)} m"],
    ["Passarela (até o 1º pav.)", f"{br(PA['comp'], 0)} m · até {br(PA['altura_max'], 1)} m do chão"],
    ["Reservatório de retardo", f"{br(AG['adotado_L'])} L"]])}</div>
<div><h2>7 · Notas</h2><ul>
<li>* Art. 66; mantido 1,50 m ou mais para abrir janelas (Código Civil).</li>
<li>Preservar {br(preservar)} m²: APP e parte íngreme somam {br(A['app'] + A['alta'])} m², com folga.</li>
<li>Lote a partir de 1.000 m²: reter chuva e reusar água cinza.</li>
<li>{br(R['graus']['acima25_m2'])} m² do lote têm 25° ou mais: confirmar exigências geotécnicas.</li>
<li>Vagas e passarela: conferir a cota da rua em campo.</li>
<li>Exige levantamento planialtimétrico e sondagem.</li>
<li>Lote fictício. Sem responsabilidade técnica, sem ART/TRT.</li></ul></div></div>
<div class="q leg" style="left:290mm;top:266mm;width:117mm">{''.join(f'<div><i style="background:{c}"></i>{t}</div>' for c, t in legenda)}</div>
</body></html>"""

# ====================================================================== memorial
c_a = R["casa_antes_no_mdt"]
ANTES_DEPOIS = [
    ("Relevo", "SRTM, cerca de 30 m (superfície)", "MDT 2019, 2 m (terreno)"),
    ("Cotas no lote", "129 a 139 m", f"{br(R['lote']['z_min'])} a {br(R['lote']['z_max'])} m"),
    ("Declividade média / máxima", "30% / 41%", f"{R['lote']['decl_media']}% / {R['lote']['decl_max']}%"),
    ("Área edificável abaixo de 30%", "617 m²", f"{br(A['baixa'])} m²"),
    ("Área edificável a partir de 30%", "681 m²", f"{br(A['alta'])} m²"),
    ("Casa (2 pavimentos)", "26,00 × 10,04 m · 522 m²", f"{br(C['larg'], 2)} × {br(C['prof'], 2)} m · {br(C['area_total'])} m²"),
    ("Cota do térreo", "137,00", br(C["cota"], 2)),
    ("Corte / aterro máximos na casa", "1,7 m / 1,5 m", f"{br(C['corte_max'], 1)} m / {br(C['aterro_max'], 1)} m"),
    ("Vagas", "cota 137, acerto de 0,7 m", f"cota {br(V['cota'])}, corte de até {br(V['corte_max'], 1)} m"),
    ("Reservatório de retardo", "3.000 L", f"{br(AG['adotado_L'])} L"),
]
desc = []
for i, (p, q) in enumerate(zip(LOTE, LOTE[1:] + LOTE[:1])):
    lado = ["a Rua Sem Nome (nome popular Rua Aurélio Cardoso)"] * 2 + [f"o terreno confrontante ao {x} (fictício)" for x in ("sul", "leste", "norte")]
    fim = f"{NOMES[(i + 1) % 5]}" + (", ponto inicial desta descrição" if i == 4 else f", de coordenadas E {br(q[0], 2)} m e N {br(q[1], 2)} m")
    desc.append(f"deste, segue confrontando com {lado[i]}, com azimute de {AZ[i]} e distância de {DIST[i]} m, até o vértice {fim}")
descricao = (f"Inicia-se a descrição deste perímetro no vértice V1, de coordenadas E {br(LOTE[0][0], 2)} m e N {br(LOTE[0][1], 2)} m; "
             + "; ".join(desc) + ". Coordenadas no Sistema Geodésico SIRGAS 2000, projeção UTM, fuso 23S, meridiano central 45° W; "
             "azimutes e distâncias no plano da projeção. Área de 1.740 m² e perímetro de 175,4 m.")


def tb(cab, linhas):
    return "<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas) + "</table>"


GR, M = R["graus"], R["melhor"]
MEMORIAL = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Memorial descritivo</title><style>
@page{{size:A4;margin:16mm}} body{{font-family:'Segoe UI',sans-serif;font-size:10.2pt;line-height:1.45;color:#15202b;margin:0}}
h1{{color:#0b3a75;font-size:17pt;margin:0 0 3mm}} h2{{color:#0b3a75;font-size:11.5pt;margin:5mm 0 2mm;break-after:avoid}}
table{{width:100%;border-collapse:collapse;margin:1mm 0 3mm}} th,td{{text-align:left;vertical-align:top;padding:1mm 2mm;border-bottom:.2mm solid #c5ced8}} tr{{break-inside:avoid}}
p{{margin:0 0 2.5mm}} a{{color:#0b3a75;word-break:break-all}}
</style></head><body>
<h1>Memorial descritivo: estudo de viabilidade preliminar</h1>
<p>Lote fictício em Viçoso Jardim, Niterói/RJ · Dezembro de 2026 · Elaboração: {AUTORA}</p>
<p><b>Exercício acadêmico de portfólio, sem responsabilidade técnica e sem ART/TRT. Não serve para licenciar, projetar ou construir.</b></p>
<h2>1. Objetivo</h2><p>Responder, em nível preliminar, onde é possível construir em um terreno de encosta e quanto a legislação permite. O limite do lote foi inventado e não corresponde a matrícula ou propriedade.</p>
<h2>2. Localização e perímetro</h2>
<p>Viçoso Jardim, Niterói/RJ (coordenadas -22,8958, -43,0865). Área de 1.740 m², perímetro de 175,4 m, testada de 41,4 m para rua pavimentada sem nome oficial na base municipal (nome popular Rua Aurélio Cardoso, classificada como local em camada provisória do SIGeo); divisa adotada a 6 m do eixo. No relevo de 2 m, as cotas no lote vão de {br(R['lote']['z_min'], 1)} a {br(R['lote']['z_max'], 1)} m; declividade média de {R['lote']['decl_media']}%, mediana de {R['lote']['decl_mediana']}% e máxima de {R['lote']['decl_max']}%.</p>
<p>SIRGAS 2000, UTM fuso 23S; azimutes de quadrícula até o vértice seguinte:</p>
{tb(["Vértice", "E (m)", "N (m)", "Azimute", "Distância (m)"], [[n, br(x), br(y), a, d] for n, (x, y), a, d in zip(NOMES, LOTE, AZ, DIST)])}
<h2>Descrição do perímetro</h2><p>{descricao}</p><p><i>Lote e confrontantes fictícios; não vale para registro.</i></p>
<h2 style="break-before:page">3. Base legal</h2>
{tb(["Norma", "Aplicação"], [
    ["Lei Municipal 3.905/2024 (Lei Urbanística)", "Zona ZCA+2: lote mínimo 1.000 m², testada 16 m, taxa de ocupação 30%, coeficiente básico 0,3, 2 pavimentos, recuo de frente de 3 m em via local (art. 65); laterais e fundo dispensados até 10 m de altura (art. 66), adotado 1,5 m ou mais (Código Civil); vegetação nativa em 50% da área do lote (arts. 82 e 84); retardo de águas pluviais, com no mínimo 9 litros por m² impermeável (art. 86, §2º), e reúso em lote a partir de 1.000 m² (art. 86); uma unidade a cada 500 m² (art. 100); vaga mínima de 5,00 × 2,50 m, permitida no afastamento em via local para até 2 vagas (art. 69, §§5º e 8º); rampa de acesso com pelo menos 3 m (art. 70, §7º); terrenos com 50% ou mais de declividade e encostas passam por análise ambiental e geológica (art. 66, §3º)."],
    ["Lei Municipal 2.630/2009", "Volume do reservatório de retardo: V = 0,15 × Ai × 0,07."],
    ["Lei 12.651/2012, art. 4º, V", "APP em encostas acima de 45°."],
    ["Lei 12.651/2012, art. 11", "Uso restrito entre 25° e 45°; a aplicação a este lote urbano precisa ser confirmada com o órgão ambiental."],
    ["Lei 6.766/1979, art. 3º", "30% ou mais: parcelamento depende de exigências específicas. Usado aqui como referência de cuidado."]])}
<h2>4. Método</h2>
<p>Camadas do SIGeo Niterói consultadas em 21/12/2026: APP de declividade e de topo de morro, APP municipal, Zona de Restrição à Ocupação Urbana, unidades de conservação, PARNIT, Zona de Conservação da Vida Silvestre, hidrografia, zoneamento, ruas e edificações.</p>
<p>Relevo: {FONTE['orgao']}, “{FONTE['nome']}”, grade de 2 m, licença CC BY 4.0, <a href="{FONTE['url']}">{FONTE['url']}</a>, consultado em {FONTE['consulta']}. Declividade calculada no próprio pixel de 2 m (algoritmo de Horn, GDAL), sem reamostrar. O lote foi dividido, sem sobreposição, em APP, recuos e área edificável (abaixo de 30% e a partir de 30%).</p>
<h2>5. Resultados</h2>
{tb(["Parte do lote", "Área (m²)", "%"], [["Edificável, declividade &lt; 30%", br(A['baixa']), br(P_['baixa'], 1)], ["Edificável, declividade ≥ 30%", br(A['alta']), br(P_['alta'], 1)], ["Recuos adotados", br(A['recuos']), br(P_['recuos'], 1)], ["APP de declividade", br(A['app']), br(P_['app'], 1)], ["Total", br(R['lote']['area']), "100,0"]])}
{tb(["Limite pela zona", "Valor"], [["Projeção máxima", "522 m²"], ["Área construída, coeficiente básico", "522 m²"], ["Gabarito", "2 pavimentos"]])}
<p>A área abaixo de 30% está repartida em manchas; a maior tem cerca de {br(M['maior_mancha'])} m². Mudando o método de cálculo sobre o mesmo relevo, o total fica entre {br(M['faixa_total'][0])} e {br(M['faixa_total'][1])} m² e a maior mancha entre {br(M['faixa_maior'][0])} e {br(M['faixa_maior'][1])} m². No lote, {br(GR['acima25_m2'])} m² têm 25° ou mais, dos quais {br(GR['acima45_m2'])} m² passam de 45°. Dos {br(A['app'])} m² de APP oficial, {br(GR['app_acima25_m2'])} m² têm 25° ou mais e {br(GR['app_acima45_m2'])} m² passam de 45°.</p>
<h2>6. Conclusão</h2>
<p>O lote é de aproveitamento difícil, em nível preliminar. A lei admite 522 m² construídos, mas o terreno não comporta essa área sem grandes movimentos de terra. Propõe-se um sobrado menor, de {br(C['area_total'])} m², no patamar do meio do lote. A faixa de APP, ao fundo e à direita, não deve ser ocupada.</p>
<h2>7. Implantação proposta</h2>
<p>Sobrado de dois pavimentos, {br(C['larg'], 2)} × {br(C['prof'], 2)} m ({br(C['area_pav'])} m² por pavimento, {br(C['area_total'])} m² no total), térreo na cota {br(T1, 2)}, 1º pavimento na {br(T2, 2)} e cobertura na {br(T3, 2)}. {round(100 * C['frac_menor30'])}% da projeção está abaixo de 30% de declividade. No pior ponto: corte de {br(C['corte_max'], 1)} m e aterro de {br(C['aterro_max'], 1)} m (cerca de {br(C['corte_m3'])} m³ de corte e {br(C['aterro_m3'])} m³ de aterro, sem empolamento), com contenção a projetar; a casa fica a pelo menos {br(C['dist_divisas'], 1)} m das divisas e a {br(C['dist_app'], 1)} m da APP. O piso térreo fica até {br(C['aterro_max'], 1)} m acima do terreno natural, abaixo do limite de 5,50 m do art. 56, §7º.</p>
<p>Acesso: duas vagas em pátio de {br(V['lado'])} × {br(V['lado'])} m na cota {br(V['cota'], 2)}, junto à rua, perto de V1, com rampa de cerca de {br(V['rampa_comp'])} m a partir do eixo da via (inclinação em torno de {V['rampa_pct']}%). O pátio é escavado no talude da frente: corte de até {br(V['corte_max'], 1)} m, com muro de arrimo a projetar. Do pátio, uma passarela de cerca de {br(PA['comp'])} m e {br(PA['larg'], 1)} m de largura leva ao 1º pavimento; ela começa em corte (até {br(PA['corte_max'], 1)} m) e termina suspensa (até {br(PA['altura_max'], 1)} m do chão). Cota da rua e rebaixo do meio-fio a confirmar em campo e na Prefeitura. Esgoto e drenagem não foram projetados.</p>
<p>Reservatório de retardo (Lei 2.630/2009), só o telhado: V = K × Ai × h = 0,15 × {br(AG['ai_telhado'])} m² × 0,07 m = {br(AG['v_telhado_m3'], 2)} m³; mínimo da Lei 3.905/2024 (art. 86, §2º): 9 L/m² × {br(AG['ai_telhado'])} m² = {br(AG['minimo_telhado_L'])} L. Se o pátio e a passarela forem impermeáveis, Ai sobe para {br(AG['ai_tudo'])} m² e o volume para {br(AG['v_tudo_m3'], 2)} m³ (mínimo de {br(AG['minimo_tudo_L'])} L). Adotado {br(AG['adotado_L'])} L, que cobre os dois casos. Orifício de saída e extravasor não dimensionados. A Lei 2.856/2011 cita reúso para obras com consumo a partir de 20 m³ por dia, bem acima de uma casa, enquanto o art. 86 da Lei 3.905/2024 o exige pelo tamanho do lote: confirmar na Prefeitura; o reúso de água cinza não foi dimensionado. Manter {br(preservar)} m² com vegetação nativa, 50% da área do lote: a APP e a parte íngreme somam {br(A['app'] + A['alta'])} m²; só a vistoria confirma se a vegetação existente é nativa.</p>
<h2>8. Antes e depois da troca do relevo</h2>
{tb(["Item", "Relevo de 30 m (versão anterior)", "Relevo de 2 m (esta versão)"], ANTES_DEPOIS)}
<p>A casa da versão anterior, medida sobre o relevo de 2 m, teria corte de até {br(c_a['corte_max'], 1)} m, aterro de até {br(c_a['aterro_max'], 1)} m (cerca de {br(c_a['aterro_m3'])} m³) e só {round(100 * c_a['frac_menor30'])}% da projeção abaixo de 30%. Por isso ela foi substituída.</p>
<h2>9. Limitações</h2>
<p>Sem vistoria nem levantamento planialtimétrico. O relevo é de 2019 e o registro publicado não informa o método de levantamento, o referencial vertical nem a precisão; obras ou movimentos de terra posteriores não aparecem. Não foram avaliados risco geológico, vegetação, nascentes em campo, titularidade, redes de água e esgoto nem demais exigências de licenciamento.</p>
<h2>10. Próximos passos</h2>
{tb(["Etapa", "Responsável típico"], [["Consulta prévia à Prefeitura", "Responsável pelo empreendimento"], ["Levantamento planialtimétrico, curvas de 1 m", "Agrimensor ou técnico em agrimensura (ART/TRT)"], ["Sondagem e laudo geotécnico", "Engenheiro geotécnico ou geólogo"], ["Projeto arquitetônico e de contenção", "Arquiteto e engenheiro civil"]])}
<h2>11. Fontes</h2>
<p>Relevo: <a href="{FONTE['url']}">{FONTE['url']}</a> (consulta em 26/12/2026). SIGeo Niterói: <a href="https://www.sigeo.niteroi.rj.gov.br/">https://www.sigeo.niteroi.rj.gov.br/</a> (camadas consultadas em 21/12/2026).</p>
<p>Lei Municipal 3.905/2024: <a href="https://urbanismo.niteroi.rj.gov.br/anexos/LeiUrbanistica/Lei_Urban%C3%ADstica_Publicada_-_Lei_3905_2024.pdf">urbanismo.niteroi.rj.gov.br, texto publicado</a> (26/12/2026). Lei Municipal 2.630/2009: texto oficial não localizado na internet em 26/12/2026.</p>
<p><a href="https://www.planalto.gov.br/ccivil_03/leis/l6766.htm">Lei 6.766/1979</a> e <a href="https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm">Lei 12.651/2012</a> (26/12/2026). <a href="https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/">IBGE, malhas territoriais</a>, limites de 2022 (26/12/2026).</p>
</body></html>"""

# ====================================================================== PDF e PNG com o Edge
EDGE = next(p for p in [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")] if p.exists())


def edge(args, saida):
    if saida.exists():
        saida.unlink()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil_tmp:
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", f"--user-data-dir={perfil_tmp}", "--no-first-run",
                        "--hide-scrollbars", *args], check=True, timeout=120, capture_output=True)
        for _ in range(60):
            if saida.exists() and saida.stat().st_size > 1000:
                break
            time.sleep(0.5)
        time.sleep(1)
    assert saida.exists(), saida


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    tmp = Path(tmp)
    (tmp / "prancha.html").write_text(PRANCHA, encoding="utf-8")
    (tmp / "memorial.html").write_text(MEMORIAL, encoding="utf-8")
    for nome, destino in [("prancha", ESTUDO / "AmandaRodrigues_Lote_Prancha_ImplantacaoECorte.pdf"), ("memorial", ESTUDO / "AmandaRodrigues_Lote_Memorial.pdf")]:
        edge(["--no-pdf-header-footer", f"--print-to-pdf={destino}", (tmp / f"{nome}.html").as_uri()], destino)
    # PNG da prancha (1 mm CSS = 3,7795 px; escala 2 ≈ 192 dpi)
    W, H = 1588, 1123
    foto = tmp / "prancha.png"
    edge([f"--window-size={W},{H}", "--force-device-scale-factor=2", f"--screenshot={foto}", (tmp / "prancha.html").as_uri()], foto)
    im = Image.open(foto).convert("RGB")
    im.save(ESTUDO / "implantacao.png", optimize=True)
    capa = im.resize((1400, round(1400 * im.height / im.width)), Image.LANCZOS).crop((0, 0, 1400, 990))
    capa.save(RAIZ / "img/lote-implantacao.jpg", quality=86, optimize=True)
    # corte em uma imagem própria, com o mesmo desenho da prancha
    CORTE_HTML = PRANCHA.split("<body>")[0].replace("width:420mm;height:297mm", "width:278mm;height:108mm") + f"""<body>
<div class="q" style="left:4mm;top:3mm;width:270mm;display:flex;justify-content:space-between;align-items:baseline"><h2>2 · Corte A-A</h2><span class="c">Escala 1:250 · S (esquerda) para N (direita)</span></div>
<div class="q moldura" style="left:4mm;top:11mm;width:270mm;height:92mm">{corte_svg}<div class="q c" style="left:4mm;bottom:2mm">{nota_corte}</div><div class="q" style="right:3mm;bottom:8mm">{barra(8, 4)}</div></div></body></html>"""
    (tmp / "corte.html").write_text(CORTE_HTML, encoding="utf-8")
    foto = tmp / "corte.png"
    edge(["--window-size=1051,408", "--force-device-scale-factor=2.5", f"--screenshot={foto}", (tmp / "corte.html").as_uri()], foto)
    Image.open(foto).convert("RGB").save(ESTUDO / "corte-celular.png", optimize=True)

# ====================================================================== pacote para download
LEIA = f"""O QUE DÁ PARA CONSTRUIR NESTE LOTE - passo a passo no QGIS
{AUTORA}
Exercício acadêmico. Lote fictício, dados públicos, sem responsabilidade técnica.

RELEVO
{FONTE['orgao']}, "{FONTE['nome']}", 2 m, {FONTE['licenca']}.
{FONTE['url']} (consulta em {FONTE['consulta']})
O pacote traz só o recorte em volta do lote: dados/mdt2019_2m_recorte.tif.

PARA SÓ VER PRONTO
1. Extraia o .zip inteiro numa pasta (não abra de dentro do zip).
2. Abra restricoes-lote.qgz.
3. Pranchas: menu Projeto > Layouts > Prancha 01 - Lote (A3), Web - Terreno e Web - Planta.

PARA REFAZER (treino)
Projeto novo em SIRGAS 2000 / UTM 23S (EPSG:31983). Os nomes dos menus podem mudar conforme a versão.
Arraste: dados/lote.gpkg, app_declividade.gpkg, zoneamento.gpkg e mdt2019_2m_recorte.tif.

1. Que zona é? Use Identificar no lote, na camada zoneamento (resposta: ZCA+2).
2. Declividade: Raster > Análise > Declividade ("porcentagem" e "computar bordas" marcados),
   direto no MDT de 2 m, sem reamostrar.
3. Área abaixo de 30%: Calculadora raster "declividade@1" < 30 > Poligonizar > selecionar DN = 1 > Dissolver
4. Recuos: Vetor > Geometria > Explodir linhas no lote.
   Buffer de 3 m nos 2 lados da rua e de 1,5 m nos outros 3; depois Diferença: lote menos os buffers.
5. Quadro (Vetor > Geoprocessamento)
   a) Recortar: lote pela APP ........................ APP
   b) Diferença: lote menos APP, menos área dos recuos ... RECUOS
   c) Diferença: área dos recuos menos APP .......... edificável
   d) Recortar e Diferença com a área < 30% ......... < 30% e >= 30%
6. Layout A3 paisagem, mapa em escala 500.

RESULTADO ESPERADO (lote = 1.740 m²)
   Edificável, declividade < 30%: {br(A['baixa'])} m² ({br(P_['baixa'], 1)}%)
   Edificável, declividade >= 30%: {br(A['alta'])} m² ({br(P_['alta'], 1)}%)
   Recuos adotados: {br(A['recuos'])} m² ({br(P_['recuos'], 1)}%)
   APP de declividade: {br(A['app'])} m² ({br(P_['app'], 1)}%)
   Preservar 50% ({br(preservar)} m²); até 3 unidades; retardo de chuva e reúso obrigatórios
   Limite legal: projeção 522 m² | coeficiente 0,3 | 2 pavimentos
Diferenças de poucos m² são normais.

O QUE SABER EXPLICAR
- Zona ZCA+2: Lei Municipal 3.905/2024.
- APP acima de 45 graus: Lei 12.651/2012, art. 4º, V.
- 30%: Lei 6.766/1979, art. 3º.
- O relevo tem pixel de 2 m, mas não substitui o levantamento planialtimétrico.
"""
(ESTUDO / "qgis/LEIA-ME.txt").write_text(LEIA, encoding="utf-8")
ZIP = ESTUDO / "AmandaRodrigues_Lote_ProjetoQGIS.zip"
dados = sorted(p for p in (ESTUDO / "qgis/dados").iterdir() if p.suffix in (".gpkg", ".tif"))
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(ESTUDO / "qgis/restricoes-lote.qgz", "restricoes-lote.qgz")
    z.write(ESTUDO / "qgis/LEIA-ME.txt", "LEIA-ME.txt")
    for n in ["AmandaRodrigues_Lote_Prancha_AnaliseAmbiental.pdf", "AmandaRodrigues_Lote_Prancha_ImplantacaoECorte.pdf", "AmandaRodrigues_Lote_CAD_Implantacao.dxf"]:
        z.write(ESTUDO / n, n)
    for p in dados:
        z.write(p, f"dados/{p.name}")
print("DXF, pranchas, memorial, imagens e pacote gerados")
