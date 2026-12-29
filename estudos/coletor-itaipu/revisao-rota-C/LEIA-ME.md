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

4. Seção da vala: abra AmandaRodrigues_ColetorItaipu_CAD_SecaoDaVala.dxf. Para redesenhar: RECTANG para vala (largura = DN + 0,60 m, mínimo 0,80 m), lastro de 0,15 m e pavimento (5 + 15 cm); CIRCLE para o tubo; uma camada para cada item.
5. Desenho do coletor: abra coletor_tronco_desenho.dxf (metros). Para refazer: CIRCLE para as paredes do tubo, ARC e PLINE para o esgoto, COPY ao longo de uma linha para a perspectiva, uma camada para cada item.

## Excel
1. conferencia_rota_X.xlsx: recalcula vazões, declividade mínima e capacidade com y/D = 0,75. Mude um dado e veja a coluna "confere?".
2. AmandaRodrigues_ColetorItaipu_Planilha_Orcamento.xlsx: quantidade x preço unitário, com a fonte de cada preço. Troque os preços pelos do SINAPI do RJ.

## Regras do perfil (para refazer à mão)
1. Ponha um poço de visita em cada curva acima de 15° e, entre eles, no máximo a cada 80 m.
2. Onde o diâmetro aumenta, rebaixe o tubo maior até o nível d'água dele não ficar acima do nível do trecho anterior (nível = cota do fundo + lâmina y/D × diâmetro).
3. Vala de até 5,5 m em cada poço; se passar, entra uma elevatória.

## Python (opcional)
1. Baixe o repositório e instale: pip install geopandas networkx rasterio scipy pandas matplotlib ezdxf openpyxl
2. Para cada rota: python geoprocessamento/dimensiona_coletor_C.py --rota A --cnefe ARQUIVO.csv --faces ARQUIVO.shp --mdt mdt_niteroi_2m.tif --saida saida/A
3. Custo e multicritério: python geoprocessamento/orcamento_rotas.py saida
4. Cenários: --taxa 0 (sem crescimento), --q (consumo), --ano-fim (horizonte).

## Travessia no km 2,62 e elevatória na chegada

**AutoCAD (travessia_km262.dxf)**
1. Abra o arquivo. O eixo X é a distância em metros e o eixo Y é a cota multiplicada por 10.
2. Para refazer: PLINE do terreno com as cotas a cada 20 m (km 2,54 a 2,70), depois o tubo (fundo e topo) e o retângulo do envelope de 2,60 a 2,64 km, 0,20 m além do tubo.
3. Camadas: TERRENO, TUBO, ENVELOPE e TEXTO.

**Excel (AmandaRodrigues_ColetorItaipu_Planilha_Elevatoria.xlsx)**
1. Altura manométrica = cota do terreno - cota de chegada + 2 m de perdas.
2. Potência (kW) = 9,81 × vazão (m³/s) × altura / 0,65.
3. Custo = 134425 × P^-0,4818 × P × 2 × 2,8 × 1,2418, com P sendo o motor adotado.

**Python:** `python geoprocessamento/travessia_e_chegada.py` gera a figura, o DXF e a planilha.

É proposta de triagem: a travessia precisa de vistoria e a elevatória depende da cota de entrada da ETE.

## Rotas x Parque da Serra da Tiririca (QGIS)
1. Abra um projeto novo no QGIS (precisa de internet).
2. Complementos > Terminal Python > Mostrar editor > abra `qgis_parque_tiririca.py` > Executar.
3. A distância de cada rota até o parque aparece no terminal. Se algum trecho entrar, fica em vermelho.
4. O limite é o oficial do INEA (UCs estaduais, 1:10.000), em `geoprocessamento/dados/peset_inea.geojson`.

### Mapa do parque
- **QGIS:** a prancha é gerada por `geoprocessamento/qgis_prancha_parque.py`, dentro do repositório completo. Para montar à mão: na prancha das rotas, adicione o limite do parque (contorno verde-oliva), o trecho a até 10 m dele (Buffer de 10 m e Recortar) em vermelho e um segundo mapa 1:1.750 no ponto mais próximo.
- **AutoCAD:** abra `rotas-parque-padrao-qgis.dxf`; as camadas novas são PARQUE_PESET e PERTO_PARQUE.
