# -*- coding: utf-8 -*-
"""Atualiza o projeto QGIS do estudo do lote com o relevo de 2 m e exporta as pranchas.

Rodar com o Python do QGIS, depois de lote_analise_mdt2m.py:
    python-qgis-ltr.bat lote_qgis_mdt2m.py

Exporta, a partir dos layouts do próprio projeto: AmandaRodrigues_Lote_Prancha_AnaliseAmbiental.pdf, prancha.png,
terreno.png e planta-celular.png.
"""
import json, re, shutil, tempfile, zipfile
from pathlib import Path
from qgis.core import *
from qgis.PyQt.QtCore import Qt, QRectF
from qgis.PyQt.QtGui import QColor, QFont

RAIZ = Path(__file__).resolve().parents[1]
ESTUDO = RAIZ / "estudos/restricoes-lote"
PROJ = ESTUDO / "qgis/restricoes-lote.qgz"
DADOS = ESTUDO / "qgis/dados"
R = json.loads((RAIZ / "geoprocessamento/dados/lote_resultados.json").read_text(encoding="utf-8"))
AUTORA = "Amanda M. P. Rodrigues — Estudante de Engenharia"

app = QgsApplication([], False); app.initQgis()
P = QgsProject.instance()
assert P.read(str(PROJ)), "projeto não abriu"
raiz_arv = P.layerTreeRoot()


def br(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def camada(nome):
    l = P.mapLayersByName(nome)
    return l[0] if l else None


# ---------------------------------------------------------------- relevo: sai SRTM, entra MDT 2 m
for nome in ["Relevo 1 m (interpolado)", "Relevo original SRTM (~30 m)", "MDT 2019 a 2 m (Prefeitura de Niterói)"]:
    if camada(nome):
        P.removeMapLayer(camada(nome).id())
mdt = QgsRasterLayer(str(DADOS / "mdt2019_2m_recorte.tif"), "MDT 2019 a 2 m (Prefeitura de Niterói)", "gdal")
assert mdt.isValid()
P.addMapLayer(mdt, False)
raiz_arv.addLayer(mdt).setItemVisibilityChecked(False)

# declividade: cores por classe
decl = camada("Declividade (%)")
decl.dataProvider().reloadData()
rampa = QgsColorRampShader(0, 10000)
rampa.setColorRampType(QgsColorRampShader.Discrete)
rampa.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), t) for v, c, t in [
    (30, "#c3e3cf", "0 a 30%"), (46.63, "#fbe5ad", "30 a 47%"), (100, "#efb07c", "47 a 100%"), (10000, "#c8603f", "acima de 100%")]])
sombra_r = QgsRasterShader(); sombra_r.setRasterShaderFunction(rampa)
decl.setRenderer(QgsSingleBandPseudoColorRenderer(decl.dataProvider(), 1, sombra_r))
for nome in ["Sombreado do relevo", "Curvas de nível (2 m)", "O que dá para construir", "Acesso e vagas (proposta)",
             "Vagas e passarela (proposta)"]:
    if camada(nome):
        camada(nome).dataProvider().reloadData()
        if isinstance(camada(nome), QgsVectorLayer):
            camada(nome).updateExtents()


# APP oficial: hachura vermelha, para a declividade continuar visível por baixo
camada("APP de declividade (mancha inteira, SIGeo)").setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
    {"color": "#b23a2a", "style": "b_diagonal", "outline_color": "#b23a2a", "outline_width": "0.35"})))


# ---------------------------------------------------------------- casa, corte e acesso
def novo_vetor(nome, arquivo, simbolo):
    if camada(nome):
        P.removeMapLayer(camada(nome).id())
    l = QgsVectorLayer(f"{DADOS / (arquivo + '.gpkg')}|layername={arquivo}", nome, "ogr")
    assert l.isValid(), nome
    l.setRenderer(QgsSingleSymbolRenderer(simbolo))
    P.addMapLayer(l, False)
    raiz_arv.insertLayer(2, l)
    return l


casa = novo_vetor("Sobrado proposto", "casa", QgsFillSymbol.createSimple(
    {"color": "214,228,251,255", "outline_color": "#1f5fae", "outline_width": "0.5"}))
corte = novo_vetor("Linha do corte A-A", "corte_aa", QgsLineSymbol.createSimple(
    {"line_color": "#15202b", "line_width": "0.3", "line_style": "dash"}))


def rotular(l, expr, tam, negrito=True, cor="#15202b"):
    s = QgsPalLayerSettings()
    s.priority = 10
    s.fieldName = expr; s.isExpression = True
    f = QgsTextFormat()
    fonte = QFont("Segoe UI"); fonte.setBold(negrito)
    f.setFont(fonte); f.setSize(tam); f.setColor(QColor(cor))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.8); b.setColor(QColor("white")); f.setBuffer(b)
    s.setFormat(f)
    if l.geometryType() == QgsWkbTypes.PolygonGeometry:
        s.placement = Qgis.LabelPlacement.OverPoint
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


rotular(casa, '"rotulo"', 7.5)
acesso = camada("Acesso e vagas (proposta)") or camada("Vagas e passarela (proposta)")
acesso.setName("Vagas e passarela (proposta)")
rotular(acesso, "CASE WHEN \"parte\" = 'Vagas (2)' THEN 'Vagas' WHEN \"parte\" = 'Passarela' THEN 'passarela' END", 6.5)

# temas: a prancha passa a mostrar casa e passarela
temas = P.mapThemeCollection()
tema = temas.mapThemeState("Prancha 01 - Lote")
registros = [r for r in tema.layerRecords() if r.layer() and r.layer().name() not in ("Sobrado proposto",)]
novo = QgsMapThemeCollection.MapThemeRecord()
rec = QgsMapThemeCollection.MapThemeLayerRecord(casa)
novo.setLayerRecords(registros + [rec])
temas.update("Prancha 01 - Lote", novo)

# ordem de desenho: casa e passarela acima do quadro de áreas
ordem = list(raiz_arv.layerOrder())
for l in [casa, acesso, corte]:
    ordem.remove(l)
i = ordem.index(camada("Curvas de nível (2 m)"))
ordem[i:i] = [corte, casa, acesso]
raiz_arv.setHasCustomLayerOrder(True)
raiz_arv.setCustomLayerOrder(ordem)

# ---------------------------------------------------------------- prancha 01
gerente = P.layoutManager()
pr = [l for l in gerente.printLayouts() if l.name() == "Prancha 01 - Lote"][0]
for it in pr.items():
    if isinstance(it, QgsLayoutItemLegend):
        conv = [g for g in it.model().rootGroup().children() if g.name() == "Convenções"][0]
        for filho in list(conv.children()):
            if filho.name() == "Sobrado proposto":
                conv.removeChildNode(filho)
        conv.insertLayer(0, casa)
        it.updateLegend() if it.autoUpdateModel() else it.adjustBoxSize()

a, pct, c = R["areas"], R["pct"], R["casa"]
valores = dict(
    autora=AUTORA,
    valor_1=f"{br(R['lote']['area'])} m²",
    valor_2=f"{br(a['baixa'])} m² ({br(pct['baixa'], 1)}%)",
    valor_3=f"{br(a['alta'])} m² ({br(pct['alta'], 1)}%)",
    valor_4=f"{br(a['recuos'])} m² ({br(pct['recuos'], 1)}%)",
    valor_5=f"{br(a['app'])} m² ({br(pct['app'], 1)}%)",
    fontes=("Relevo: Prefeitura de Niterói, Modelo Digital de Terreno 2019, 2 m (zenodo.org/records/15608807, CC BY 4.0; "
            "consulta em 26/12/2026). Zoneamento, APP, ruas e edificações: SIGeo Niterói, sigeo.niteroi.rj.gov.br (21/12/2026). "
            "Lei Municipal 3.905/2024. Limites: IBGE (2022)."),
    notas=(f"Casa estudada: {br(c['larg'])} × {br(c['prof'])} m, 2 pavimentos ({br(c['area_total'])} m²), térreo na cota "
           f"{br(c['cota'], 2)}. A escala é só de representação: o relevo de 2 m não substitui o levantamento "
           "planialtimétrico. Lote fictício. Não usar para licenciar, projetar ou construir."),
)
for k, v in valores.items():
    QgsExpressionContextUtils.setLayoutVariable(pr, k, v)

# ---------------------------------------------------------------- layouts para a página (celular)
MM_L, MM_A = 120.0, 106.6


def texto(lay, txt, x, y, w, h, tam, negrito=False, centro=False, cor="#15202b"):
    t = QgsLayoutItemLabel(lay)
    t.setText(txt)
    f = QgsTextFormat(); fonte = QFont("Segoe UI"); fonte.setBold(negrito)
    f.setFont(fonte); f.setSize(tam); f.setColor(QColor(cor))
    t.setTextFormat(f)
    t.setVAlign(Qt.AlignVCenter); t.setHAlign(Qt.AlignHCenter if centro else Qt.AlignLeft)
    t.setMarginX(0); t.setMarginY(0)
    lay.addLayoutItem(t)
    t.attemptMove(QgsLayoutPoint(x, y)); t.attemptResize(QgsLayoutSize(w, h))
    return t


def forma(lay, x, y, w, h, preench, borda, larg=0.25, elipse=False, estilo_preench="solid"):
    s = QgsLayoutItemShape(lay)
    s.setShapeType(QgsLayoutItemShape.Ellipse if elipse else QgsLayoutItemShape.Rectangle)
    s.setSymbol(QgsFillSymbol.createSimple({"color": preench, "outline_color": borda, "outline_width": str(larg),
                                            "style": estilo_preench}))
    lay.addLayoutItem(s)
    s.attemptMove(QgsLayoutPoint(x, y)); s.attemptResize(QgsLayoutSize(w, h))
    return s


def pagina_web(nome, extensao, alt_mapa, camadas, legenda, barra):
    for l in gerente.printLayouts():
        if l.name() == nome:
            gerente.removeLayout(l)
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(nome)
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(MM_L, MM_A))
    m = QgsLayoutItemMap(lay)
    lay.addLayoutItem(m)
    m.attemptMove(QgsLayoutPoint(0, 0)); m.attemptResize(QgsLayoutSize(MM_L, alt_mapa))
    m.setCrs(QgsCoordinateReferenceSystem("EPSG:31983"))
    m.setExtent(QgsRectangle(*extensao))
    m.setLayers(camadas); m.setKeepLayerSet(True)
    m.setBackgroundColor(QColor("#f7f8f8"))
    # norte e escala
    texto(lay, "▲", MM_L - 9, 4, 7, 5, 11, centro=True)
    texto(lay, "N", MM_L - 9, 8.6, 7, 4, 10, centro=True)
    esc = MM_L / (extensao[2] - extensao[0])
    passo, x0, y0 = barra, 4.5, alt_mapa - 4.5
    forma(lay, x0, y0, passo * esc, 1.3, "0,0,0,255", "0,0,0,255", 0.15)
    forma(lay, x0 + passo * esc, y0, passo * esc, 1.3, "255,255,255,255", "0,0,0,255", 0.15)
    for k, rot in enumerate(["0", str(passo), f"{2 * passo} m"]):
        texto(lay, rot, x0 + k * passo * esc - 4, y0 - 4.2, 8, 3.6, 8, centro=True)
    for i, (rot, preench, borda, estilo) in enumerate(legenda):
        cx = 3.2 if i % 2 == 0 else 63.0
        linhas = (len(legenda) + 1) // 2
        passo_y = (MM_A - alt_mapa - 1.5) / linhas
        cy = alt_mapa + 1.2 + (i // 2) * passo_y
        forma(lay, cx, cy + (passo_y - 3.6) / 2, 5, 3.6, preench, borda, 0.25, estilo_preench=estilo)
        texto(lay, rot, cx + 6.8, cy, 52, passo_y, 7.2)
    gerente.addLayout(lay)

    def mm(x, y):
        return ((x - extensao[0]) * esc, (extensao[3] - y) * esc)
    return lay, mm


terreno, _ = pagina_web(
    "Web - Terreno", (696210.0, 7466694.3, 696339.0, 7466786.0), 85.3,
    [camada("Limite do lote"), camada("APP de declividade (mancha inteira, SIGeo)"), camada("Edificações (SIGeo)"),
     camada("Ruas (faixa ilustrativa)"), camada("Curvas de nível (2 m)"), camada("Sombreado do relevo"), decl],
    [("Declividade 0 a 30%: mais suave", "#c3e3cf", "#9bb3a6", "solid"), ("Declividade 30 a 47%", "#fbe5ad", "#c9b98a", "solid"),
     ("Declividade 47 a 100%", "#efb07c", "#bf8d63", "solid"), ("Declividade acima de 100% (45°)", "#c8603f", "#9c4a30", "solid"),
     ("APP de declividade (SIGeo)", "#b23a2a", "#b23a2a", "b_diagonal"), ("Lote (fictício)", "255,255,255,0", "#d6246a", "solid"),
     ("Construções existentes", "#aeb4bd", "#8b929c", "solid"), ("Curvas de nível, 2 em 2 m", "255,255,255,0", "#8a6a48", "solid")],
    20)

nf = lambda v: br(v)
ext_p = (696234.9, 7466714.2, 696314.0, 7466766.0)
planta, mm_p = pagina_web(
    "Web - Planta", ext_p, 78.6,
    [camada("Medidas dos lados"), camada("Limite do lote"), corte, casa, acesso, camada("O que dá para construir"),
     camada("Curvas de nível (2 m)"), camada("Ruas (faixa ilustrativa)"), camada("Sombreado do relevo")],
    [(f"Melhor área, menos de 30% · {nf(a['baixa'])} m²", "#cfe9d9", "#4f9a6f", "solid"),
     (f"Íngreme, 30% ou mais · {nf(a['alta'])} m²", "#fbeac0", "#c9b98a", "solid"),
     (f"APP, não construir · {nf(a['app'])} m²", "#f6c9c0", "#b23a2a", "solid"),
     (f"Recuos · {nf(a['recuos'])} m²", "#e9edf2", "#c3ccd6", "solid"),
     (f"Sobrado, 2 andares · {nf(c['area_pav'])} m² cada", "#d6e4fb", "#1f5fae", "solid"),
     ("Vagas (2) e passarela", "#d8d3c8", "#6b625a", "solid"),
     (f"Limite do lote · {nf(R['lote']['area'])} m²", "255,255,255,0", "#d6246a", "solid"),
     ("Curvas de nível, de 2 em 2 m", "255,255,255,0", "#8a6a48", "solid")],
    10)
for y in (7466718.0, 7466762.0):
    px, py = mm_p(R["corte"]["x"], y)
    forma(planta, px - 2.1, py - 2.1, 4.2, 4.2, "255,255,255,255", "#15202b", 0.25, elipse=True)
    texto(planta, "A", px - 2.1, py - 2.1, 4.2, 4.2, 8, True, True)


# ---------------------------------------------------------------- exportar
def exportar_png(lay, destino, dpi):
    e = QgsLayoutExporter(lay)
    s = QgsLayoutExporter.ImageExportSettings(); s.dpi = dpi; s.exportMetadata = False
    assert e.exportToImage(str(destino), s) == QgsLayoutExporter.Success, destino


meta = P.metadata(); meta.setAuthor(AUTORA); meta.setTitle("Lote em encosta"); P.setMetadata(meta)
s = QgsLayoutExporter.PdfExportSettings(); s.dpi = 300
assert QgsLayoutExporter(pr).exportToPdf(str(ESTUDO / "AmandaRodrigues_Lote_Prancha_AnaliseAmbiental.pdf"), s) == QgsLayoutExporter.Success
exportar_png(pr, ESTUDO / "prancha.png", 130)
exportar_png(terreno, ESTUDO / "terreno.png", 300)
exportar_png(planta, ESTUDO / "planta-celular.png", 300)
for sobra in ESTUDO.glob("*.pgw"):
    sobra.unlink()

# ---------------------------------------------------------------- salvar sem usuário nem caminhos do computador
P.writeEntryBool("Paths", "/Absolute", False)
P.setFilePathStorage(Qgis.FilePathType.Relative)
assert P.write(str(PROJ))
with tempfile.TemporaryDirectory() as tmp:
    z = zipfile.ZipFile(PROJ)
    nomes = z.namelist()
    conteudo = {n: z.read(n) for n in nomes}
    z.close()
    for n in nomes:
        if n.endswith(".qgs"):
            t = conteudo[n].decode("utf-8")
            t = re.sub(r'(saveUser(?:Full)?)="[^"]*"', r'\1=""', t)
            # as camadas presas em cada mapa guardam o caminho completo: troca pelo relativo
            t = t.replace(PROJ.parent.as_posix() + "/", "./")
            t = t.replace(str(PROJ.parent) + "\\dados\\", "./dados/")
            assert "/Users/" not in t and "\\Users\\" not in t
            conteudo[n] = t.encode("utf-8")
    novo_zip = Path(tmp) / "p.qgz"
    with zipfile.ZipFile(novo_zip, "w", zipfile.ZIP_DEFLATED) as out:
        for n in nomes:
            if not n.endswith("_styles.db"):
                out.writestr(n, conteudo[n])
    shutil.copyfile(novo_zip, PROJ)
for sobra in list(PROJ.parent.glob("*.qgz~")) + list(DADOS.glob("*.aux.xml")):
    sobra.unlink()
print("projeto e pranchas atualizados")
app.exitQgis()
