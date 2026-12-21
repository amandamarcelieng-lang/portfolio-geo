# Cruza as rotas A, B e C com o limite do Parque Estadual da Serra da Tiririca.
# Como usar: QGIS > Complementos > Terminal Python > Mostrar editor > abrir este arquivo > Executar.
import tempfile, urllib.request, os
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsLineSymbol, QgsFillSymbol, QgsSingleSymbolRenderer)

# Para usar o limite oficial do INEA, coloque aqui o caminho do arquivo (.shp, .gpkg, .geojson ou .kml).
PARQUE_INEA = r""

RAIZ = "https://raw.githubusercontent.com/amandamarcelieng-lang/portfolio-geo/main/geoprocessamento/dados/"
MARICA = ("https://sinfor.marica.rj.gov.br/server/rest/services/Hosted/Parque_Estadual_Serra_da_Tiririca/"
          "FeatureServer/0/query?where=1%3D1&outFields=name&outSR=4326&f=geojson")
utm = QgsCoordinateReferenceSystem("EPSG:31983")

def baixar(url, nome):
    destino = os.path.join(tempfile.gettempdir(), nome)
    urllib.request.urlretrieve(url, destino)
    return destino

def abrir(caminho, nome):
    camada = QgsVectorLayer(caminho, nome, "ogr")
    if not camada.isValid():
        raise Exception("Não consegui abrir: " + caminho)
    return camada

def geometria(camada):
    partes = []
    for f in camada.getFeatures():
        g = QgsGeometry(f.geometry())
        g.transform(QgsCoordinateTransform(camada.crs(), utm, QgsProject.instance()))
        partes.append(g.makeValid())
    return QgsGeometry.unaryUnion(partes)

def adicionar(camada, simbolo):
    camada.setRenderer(QgsSingleSymbolRenderer(simbolo))
    QgsProject.instance().addMapLayer(camada)

parque = abrir(PARQUE_INEA or baixar(MARICA, "peset.geojson"), "Parque Serra da Tiririca")
area = geometria(parque)
adicionar(parque, QgsFillSymbol.createSimple({"color": "15,154,107,50", "outline_color": "15,154,107", "outline_width": "0.6"}))

dentro = QgsVectorLayer("MultiLineString?crs=EPSG:31983&field=rota:string&field=metros:double", "Trechos dentro do parque", "memory")
print("Limite usado:", "INEA (arquivo seu)" if PARQUE_INEA else "servidor de Maricá (não é o oficial do INEA)")
print("Área do parque: %.0f ha" % (area.area() / 10000))

for rota, cor in (("A", "255,149,0"), ("B", "175,82,222"), ("C", "10,132,255")):
    linha = abrir(baixar(RAIZ + "alternativa_%s.geojson" % rota, "rota_%s.geojson" % rota), "Rota " + rota)
    g = geometria(linha)
    adicionar(linha, QgsLineSymbol.createSimple({"color": cor, "width": "0.8"}))
    corte = g.intersection(area)
    metros = 0 if corte.isEmpty() else corte.length()
    if metros > 0:
        corte.convertToMultiType()
        f = QgsFeature(dentro.fields()); f.setGeometry(corte); f.setAttributes([rota, round(metros, 1)])
        dentro.dataProvider().addFeature(f)
    print("Rota %s: %.1f m dentro do parque; distância mínima %.1f m" % (rota, metros, g.distance(area)))

dentro.updateExtents()
adicionar(dentro, QgsLineSymbol.createSimple({"color": "255,59,48", "width": "2"}))
QgsProject.instance().setCrs(utm)
if dentro.featureCount():
    caixa = dentro.extent(); caixa.grow(150)
    iface.mapCanvas().setExtent(caixa)
iface.mapCanvas().refresh()
