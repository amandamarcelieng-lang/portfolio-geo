# Como refazer o pré-dimensionamento da rota C

## QGIS

1. Camada > Adicionar camada vetorial: abra coletor_C.gpkg e marque as camadas. Projeto em EPSG:31983.
2. trechos_rota_C: Simbologia > Categorizado pela coluna dn. Ative rótulos com dn.
3. fluxo_nas_ruas: Simbologia > Graduado pela coluna pop, variando a espessura. Mostra por onde a população chega.
4. Perfil do terreno: adicione mdt_niteroi_2m.tif, marque-o como superfície de elevação (Propriedades > Elevação), abra o Perfil de Elevação no menu Ver e capture a linha da rota.
5. População por endereço: adicione o CSV do CNEFE como texto delimitado (X = LONGITUDE, Y = LATITUDE, EPSG:4674) e filtre "COD_ESPECIE" IN (1,2). Crie o campo cd = left("COD_SETOR",15), una com setores_area_contribuicao.csv (codigo_setor) e calcule hab = habitantes do setor / count("cd", group_by:="cd"). Use só os setores com incluido = sim.
6. O caminho de cada endereço pelas ruas, ligando os dois lados das vias e evitando subidas, é feito pelo script Python. As ferramentas nativas do QGIS não reproduzem essa etapa igual.

## AutoCAD

1. Abra coletor_C.dxf (unidade em metros, coordenadas UTM SIRGAS 2000 / 23S) e salve como DWG.
2. No gerenciador de camadas (comando LAYER) você acha um diâmetro por camada (REDE_DN150 a REDE_DN500), além de PV, EEE e PERFIL_*.
3. Para redesenhar o perfil: comando PLINE, com X = distância e Y = cota x 20 (exagero vertical), usando os valores do CSV.
4. Configure a folha no Layout, com uma janela para a planta e outra para o perfil.

## Excel

1. Abra conferencia_rota_C.xlsx. As colunas F a K calculam vazões, declividade mínima e capacidade do tubo com y/D = 0,75.
2. Mude a população, o diâmetro ou a declividade e veja a coluna "confere?" passar para REVER. Depois do fundo alterado, ajuste a montante do trecho seguinte.
3. A planilha confere o cálculo; não escolhe o diâmetro nem posiciona a elevatória.

## Python

1. Baixe o repositório do portfólio (botão Code > Download ZIP no GitHub), porque o script lê os dados dele.
2. Instale: pip install geopandas networkx rasterio scipy pandas matplotlib ezdxf openpyxl
3. Baixe o CNEFE de Niterói, as faces de logradouros do RJ e o MDT (endereços no começo do script).
4. Rode: python geoprocessamento/dimensiona_coletor_C.py --cnefe ARQUIVO.csv --faces ARQUIVO.shp --mdt mdt_niteroi_2m.tif
5. Para testar outros critérios, use --prof-max (profundidade) e --peso-subida (0 = caminho mais curto).
