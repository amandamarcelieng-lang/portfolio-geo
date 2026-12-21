# Como refazer o estudo (horizonte 2046)

Arquivos por rota: troque X por A, B ou C.

## QGIS
1. Camada > Adicionar camada vetorial: abra coletor_X.gpkg. Projeto em EPSG:31983.
2. trechos_rota_X: Simbologia > Categorizado pela coluna dn e ative os rótulos.
3. fluxo_nas_ruas: Simbologia > Graduado pela coluna pop, variando a espessura.
4. Perfil: adicione mdt_niteroi_2m.tif como superfície de elevação e abra o Perfil de Elevação (menu Ver) sobre a rota.

## AutoCAD
1. Abra coletor_X.dxf (metros, UTM SIRGAS 2000 / 23S) e salve como DWG.
2. Comando LAYER: uma camada por diâmetro (REDE_DN150 a REDE_DN700), além de PV, EEE e PERFIL_*.
3. Perfil: comando PLINE com X = distância e Y = cota x 20.

4. Seção da vala: abra secao_tipo_vala.dxf. Para redesenhar: RECTANG para vala (largura = DN + 0,60 m, mínimo 0,80 m), lastro de 0,15 m e pavimento (5 + 15 cm); CIRCLE para o tubo; uma camada para cada item.
5. Desenho do coletor: abra coletor_tronco_desenho.dxf (metros). Para refazer: CIRCLE para as paredes do tubo, ARC e PLINE para o esgoto, COPY ao longo de uma linha para a perspectiva, uma camada para cada item.

## Excel
1. conferencia_rota_X.xlsx: recalcula vazões, declividade mínima e capacidade com y/D = 0,75. Mude um dado e veja a coluna "confere?".
2. orcamento_rotas_ABC_2046.xlsx: quantidade x preço unitário, com a fonte de cada preço. Troque os preços pelos do SINAPI do RJ.

## Python (opcional)
1. Baixe o repositório e instale: pip install geopandas networkx rasterio scipy pandas matplotlib ezdxf openpyxl
2. Para cada rota: python geoprocessamento/dimensiona_coletor_C.py --rota A --cnefe ARQUIVO.csv --faces ARQUIVO.shp --mdt mdt_niteroi_2m.tif --saida saida/A
3. Custo e multicritério: python geoprocessamento/orcamento_rotas.py saida
4. Cenários: --taxa 0 (sem crescimento), --q (consumo), --ano-fim (horizonte).
