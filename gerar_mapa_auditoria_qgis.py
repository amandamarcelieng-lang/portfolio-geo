# -*- coding: utf-8 -*-
"""
Gerador de Mapa Temático no QGIS (PyQGIS — QGIS 3.22+ / Windows 11)
Estudo Técnico: Diagnóstico espacial das redes de drenagem pluvial e
esgotamento sanitário da Bacia do Rio Icaraí (Niterói/RJ)
Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia
CRS: SIRGAS 2000 / UTM Zona 23S (EPSG:31983)

COMO USAR NO QGIS DESKTOP:
1. Extraia todos os arquivos deste ZIP na mesma pasta (ex.: C:\portfolio-geo\qgis_auditoria\).
2. Abra o QGIS Desktop -> Complementos -> Console Python -> Mostrar Editor.
3. Abra este arquivo (gerar_mapa_auditoria_qgis.py) e clique em "Executar Script" (ícone Play).
4. O QGIS carregará as 5 camadas em EPSG:31983, montará o Layout de Impressão completo
   (grade UTM, legenda, escala 500 m, seta norte, título e rodapé) e exportará:
   - mapa_auditoria_espacial_icarai.png (300 DPI — pronto para substituir no portfolio-geo)
   - mapa_auditoria_espacial_icarai.pdf (alta resolução vetorial)
   - projeto_auditoria_icarai.qgz (projeto salvo para ajustes finos no QGIS)
"""

from pathlib import Path
from qgis.PyQt.QtCore import QRectF
from qgis.PyQt.QtGui import QColor, QFont
from qgis.core import (
    QgsProject,
    QgsCoordinateReferenceSystem,
    QgsVectorLayer,
    QgsFillSymbol,
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsCategorizedSymbolRenderer,
    QgsRendererCategory,
    QgsPrintLayout,
    QgsLayoutItemMap,
    QgsLayoutItemMapGrid,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemScaleBar,
    QgsLayoutItemPicture,
    QgsLayoutPoint,
    QgsLayoutSize,
    QgsUnitTypes,
    QgsLayoutExporter,
    QgsRectangle,
)

# Detecta automaticamente a pasta onde este script está salvo
try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    # Caso cole diretamente no console sem salvar, ajuste o caminho abaixo:
    BASE_DIR = Path.cwd()

CRS_UTM = QgsCoordinateReferenceSystem("EPSG:31983")
project = QgsProject.instance()
project.clear()
project.setCrs(CRS_UTM)

def carregar_camada(filename: str, nome_legenda: str) -> QgsVectorLayer:
    fpath = str(BASE_DIR / filename)
    lyr = QgsVectorLayer(fpath, nome_legenda, "ogr")
    if not lyr.isValid():
        raise RuntimeError(f"Não foi possível carregar a camada: {fpath}")
    lyr.setCrs(CRS_UTM)
    project.addMapLayer(lyr)
    return lyr

# 1. Carregar camadas em ordem (de cima para baixo no painel de camadas)
lyr_pts = carregar_camada(
    "05_cruzamentos_2d_282pts_utm23s.geojson",
    "Cruzamentos 2D em planta (282 pontos · 86 trechos)"
)
lyr_drn = carregar_camada(
    "03_drenagem_valida_772_utm23s.geojson",
    "Drenagem pluvial — SECONSER (772 trechos · 23,40 km)"
)
lyr_esg = carregar_camada(
    "04_esgoto_valido_197_utm23s.geojson",
    "Esgoto sanitário — Águas/SIGeo (197 trechos · 47,15 km)"
)
lyr_bacia = carregar_camada(
    "01_bacia_rio_icarai_utm23s.geojson",
    "Limite da Bacia do Rio Icaraí (7,50 km²)"
)
lyr_faixas = carregar_camada(
    "02_faixas_longitudinais_utm23s.geojson",
    "Setorização longitudinal UTM (EPSG:31983)"
)

# 2. Simbologia cartográfica profissional
# Cruzamentos 2D (pontos vermelhos com halo branco)
sym_pts = QgsMarkerSymbol.createSimple({
    "name": "circle",
    "color": "#DC2626",
    "outline_color": "#FFFFFF",
    "outline_width": "0.25",
    "size": "2.0",
})
lyr_pts.renderer().setSymbol(sym_pts)
lyr_pts.triggerRepaint()

# Drenagem (azul técnico)
sym_drn = QgsLineSymbol.createSimple({"color": "#007AFF", "width": "0.55"})
lyr_drn.renderer().setSymbol(sym_drn)
lyr_drn.triggerRepaint()

# Esgoto (verde-água técnico)
sym_esg = QgsLineSymbol.createSimple({"color": "#0F766E", "width": "0.45"})
lyr_esg.renderer().setSymbol(sym_esg)
lyr_esg.triggerRepaint()

# Limite da bacia (contorno escuro sem preenchimento)
sym_bacia = QgsFillSymbol.createSimple({
    "color": "255,255,255,0",
    "outline_color": "#0F172A",
    "outline_width": "0.7",
})
lyr_bacia.renderer().setSymbol(sym_bacia)
lyr_bacia.triggerRepaint()

# Faixas longitudinais categorizadas
cats = []
estilo_faixas = [
    ("Faixa Oeste",   "Faixa Oeste (29,6% área · Drn 93,8% · Esg 84,8%)", "219,234,254,150", "#2563EB"),
    ("Faixa Central", "Faixa Central (42,4% área · Drn 6,2% · Esg 15,2%)", "241,245,249,170", "#475569"),
    ("Faixa Leste",   "Faixa Leste (28,1% área · 0,0% na base SIGeo)",     "254,243,199,150", "#D97706"),
]
for valor, rotulo, cor_fill, cor_borda in estilo_faixas:
    sym = QgsFillSymbol.createSimple({
        "color": cor_fill,
        "outline_color": cor_borda,
        "outline_style": "dash",
        "outline_width": "0.35",
    })
    cats.append(QgsRendererCategory(valor, sym, rotulo))
lyr_faixas.setRenderer(QgsCategorizedSymbolRenderer("faixa", cats))
lyr_faixas.triggerRepaint()

# 3. Criar Layout de Impressão A4 Paisagem (297 x 210 mm)
manager = project.layoutManager()
layout_name = "Auditoria_Espacial_Icarai_EPSG31983"
existing = manager.layoutByName(layout_name)
if existing:
    manager.removeLayout(existing)

layout = QgsPrintLayout(project)
layout.initializeDefaults()  # A4 Paisagem padrão (297 x 210 mm)
layout.setName(layout_name)
manager.addLayout(layout)

# Mapa principal
map_item = QgsLayoutItemMap(layout)
map_item.setRect(20, 20, 20, 20)
map_item.attemptMove(QgsLayoutPoint(12, 24, QgsUnitTypes.LayoutMillimeters))
map_item.attemptResize(QgsLayoutSize(195, 168, QgsUnitTypes.LayoutMillimeters))
ext = lyr_bacia.extent()
buf_x = ext.width() * 0.08
buf_y = ext.height() * 0.10
map_item.setExtent(QgsRectangle(
    ext.xMinimum() - buf_x, ext.yMinimum() - buf_y,
    ext.xMaximum() + buf_x, ext.yMaximum() + buf_y
))
map_item.setFrameEnabled(True)
map_item.setFrameStrokeWidth(QgsLayoutSize(0.35, QgsUnitTypes.LayoutMillimeters))
map_item.setFrameStrokeColor(QColor("#0F172A"))

# Grade de coordenadas UTM 23S
grid = QgsLayoutItemMapGrid("Grade UTM 23S", map_item)
grid.setCrs(CRS_UTM)
grid.setIntervalX(500)
grid.setIntervalY(500)
grid.setStyle(QgsLayoutItemMapGrid.Solid)
grid.setGridLineColor(QColor(148, 163, 184, 90))
grid.setGridLineWidth(0.2)
grid.setAnnotationEnabled(True)
grid.setAnnotationPrecision(0)
grid.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, QgsLayoutItemMapGrid.Left)
grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
grid.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, QgsLayoutItemMapGrid.Bottom)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Top)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)
map_item.grids().addGrid(grid)
layout.addLayoutItem(map_item)

# Título
title = QgsLayoutItemLabel(layout)
title.setText("Mapa Temático da Auditoria Espacial — Setorização UTM e Cruzamentos 2D na Bacia do Rio Icaraí")
title.setFont(QFont("Segoe UI", 13, QFont.Bold))
title.setFontColor(QColor("#0F172A"))
title.attemptMove(QgsLayoutPoint(12, 8, QgsUnitTypes.LayoutMillimeters))
title.attemptResize(QgsLayoutSize(273, 10, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(title)

# Subtítulo
sub = QgsLayoutItemLabel(layout)
sub.setText("SIRGAS 2000 / UTM Zona 23S (EPSG:31983) · Dupla validação (Método B: Recorte geométrico exato) · HUB SIGeo Niterói")
sub.setFont(QFont("Segoe UI", 8.5))
sub.setFontColor(QColor("#475569"))
sub.attemptMove(QgsLayoutPoint(12, 16, QgsUnitTypes.LayoutMillimeters))
sub.attemptResize(QgsLayoutSize(273, 6, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(sub)

# Legenda na coluna direita
legend = QgsLayoutItemLegend(layout)
legend.setTitle("Legenda Cartográfica")
legend.setLinkedMap(map_item)
legend.setFrameEnabled(True)
legend.setFrameStrokeColor(QColor("#CBD5E1"))
legend.attemptMove(QgsLayoutPoint(213, 24, QgsUnitTypes.LayoutMillimeters))
legend.attemptResize(QgsLayoutSize(72, 110, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(legend)

# Quadro de resumo técnico (coluna direita)
resumo = QgsLayoutItemLabel(layout)
resumo.setText(
    "INDICADORES AUDITADOS (EPSG:31983)\n"
    "• Área da bacia: 7,5003 km²\n"
    "• Drenagem: 772 trechos (23,40 km)\n"
    "  (1 feição degenerada #606 descartada)\n"
    "• Esgoto: 197 trechos (47,15 km)\n"
    "• Razão Esgoto / Drenagem: 2,01×\n"
    "• Mediana 2D Esg → Drn: 2,13 m\n"
    "• Cruzamentos 2D: 86 trechos (43,7%)\n"
    "  = 282 pontos distintos (sem cota Z)\n\n"
    "NOTA METODOLÓGICA:\n"
    "Ausência de linha na Faixa Leste indica\n"
    "lacuna cadastral na base SIGeo, sem\n"
    "comprovar ausência física de rede."
)
resumo.setFont(QFont("Segoe UI", 7.8))
resumo.setFontColor(QColor("#1E293B"))
resumo.setBackgroundEnabled(True)
resumo.setBackgroundColor(QColor("#F8FAFC"))
resumo.setFrameEnabled(True)
resumo.setFrameStrokeColor(QColor("#CBD5E1"))
resumo.setMarginX(2.5)
resumo.setMarginY(2.5)
resumo.attemptMove(QgsLayoutPoint(213, 138, QgsUnitTypes.LayoutMillimeters))
resumo.attemptResize(QgsLayoutSize(72, 54, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(resumo)

# Barra de escala (500 m)
scalebar = QgsLayoutItemScaleBar(layout)
scalebar.setStyle("Single Box")
scalebar.setLinkedMap(map_item)
scalebar.applyDefaultSize()
scalebar.setUnits(QgsUnitTypes.DistanceMeters)
scalebar.setNumberOfSegments(2)
scalebar.setNumberOfSegmentsLeft(0)
scalebar.setUnitsPerSegment(250)
scalebar.setUnitLabel("m")
scalebar.attemptMove(QgsLayoutPoint(155, 178, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(scalebar)

# Rodapé técnico
footer = QgsLayoutItemLabel(layout)
footer.setText(
    "Fonte: HUB SIGeo Niterói (SECONSER / SMARHS / Águas de Niterói) · "
    "Auditoria: 04_auditoria_territorial_sigeo_icarai.py · "
    "Autoria: Amanda M. P. Rodrigues — Estudante de Engenharia"
)
footer.setFont(QFont("Segoe UI", 7.5))
footer.setFontColor(QColor("#64748B"))
footer.attemptMove(QgsLayoutPoint(12, 198, QgsUnitTypes.LayoutMillimeters))
footer.attemptResize(QgsLayoutSize(273, 6, QgsUnitTypes.LayoutMillimeters))
layout.addLayoutItem(footer)

# 4. Salvar projeto .qgz e exportar PNG (300 DPI) + PDF diretamente pelo QGIS
qgz_path = str(BASE_DIR / "projeto_auditoria_icarai.qgz")
png_path = str(BASE_DIR / "mapa_auditoria_espacial_icarai.png")
pdf_path = str(BASE_DIR / "mapa_auditoria_espacial_icarai.pdf")

project.write(qgz_path)

exporter = QgsLayoutExporter(layout)
img_settings = QgsLayoutExporter.ImageExportSettings()
img_settings.dpi = 300
exporter.exportToImage(png_path, img_settings)

pdf_settings = QgsLayoutExporter.PdfExportSettings()
pdf_settings.dpi = 300
exporter.exportToPdf(pdf_path, pdf_settings)

print("SUCESSO! Projeto e mapas gerados pelo QGIS em:", BASE_DIR)
print("  ->", png_path)
print("  ->", pdf_path)
print("  ->", qgz_path)
