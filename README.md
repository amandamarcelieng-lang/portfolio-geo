# Portfólio de engenharia ambiental e sanitária

Site estático (HTML, CSS e JavaScript, sem etapa de build), publicado no GitHub Pages:
https://amandamarcelieng-lang.github.io/portfolio-geo/

Autora: Amanda, estudante de Engenharia Ambiental e Sanitária, assistente técnica de engenharia em saneamento (Niterói, RJ).

> Todos os projetos são **acadêmicos, com dados fictícios ou públicos e sem responsabilidade técnica**.

## Projetos

| Projeto | O que mostra | Ferramentas |
|---|---|---|
| Do resíduo ao MTR (`rcc.html`, `mtr-gerador.html`, `residuos.html`) | Classificador em sim ou não até o código da Lista Brasileira de Resíduos, ticket de pesagem, minuta de MTR e controle de prazos | JavaScript, IN IBAMA 13/2012, NOP-INEA-35 |
| Ocupação da faixa de APP (`mapa-app.html`) | Faixa de proteção de 30 m e edificações dentro dela | Python, GeoPandas, Shapely |
| Dimensionador de saneamento (`dimensionador.html`) | Vazões de água e esgoto e reservatório, com busca de população no IBGE | JavaScript, API do IBGE |
| Rede de distribuição de água (`rede-agua.html`) | Simulação hidráulica em dois cenários | Python, WNTR/EPANET |
| Vazão de projeto (`drenagem.html`) | Método racional, Manning e simulação SWMM | Python, SWMM |
| Painel de licenças (`licencas.html`) | Prazos de licenças e condicionantes | JavaScript |
| Comparador CONAMA 357 (`qualidade-agua.html`) | Enquadramento de parâmetros por classe | JavaScript |

Páginas em formato de modelo: inventário de GEE, PGRS, painel em Power BI e roteiro no QGIS.

## Scripts em Python

- `geoprocessamento/analise_app.py`: gera a faixa de APP e o mapa.
- `geoprocessamento/padronizador_camadas.py`: padroniza nomes, geometria e sistema de coordenadas.
- `rede-agua/simulacao_rede.py`: simulação com WNTR.
- `rede-agua/exportar_cad_sig.py`: exporta a rede para DXF (AutoCAD) e GeoPackage (QGIS e ArcGIS).
- `drenagem/simulacao_swmm.py`: simulação com PySWMM.

```bash
pip install geopandas shapely wntr pyswmm ezdxf
python geoprocessamento/analise_app.py
```

## Fontes e limites

Os limites da CONAMA 357, a faixa de APP (Código Florestal) e o conteúdo do PGRS (Lei 12.305/2010) devem ser conferidos no texto original antes de qualquer uso. Os códigos de resíduos vêm da IN IBAMA 13/2012 e os prazos do MTR, da NOP-INEA-35 (Resolução CONEMA 79/2018).

Design e site feitos por mim, no Figma, com apoio do Claude (IA).

## Consulta: que rio passa perto do seu endereço? (`consulta.html`)

Ferramenta sobre a hidrografia real de Niterói. A pessoa busca um endereço (OpenStreetMap/Nominatim), toca no mapa ou usa a localização, e o navegador calcula, em SIRGAS 2000 / UTM 23S, a distância até o curso d'água mais próximo, se o ponto está a até 30 m (referência de APP para rios de até 10 m de largura, Código Florestal) ou na margem de erro de 80 m, os cursos num raio de 250 m e 500 m e os rótulos de bacia mais próximos. Gera resumo, link compartilhável (`#lat,lon`) e ficha para imprimir. Leaflet incluído em `vendor/leaflet/`. Resultado indicativo, com precisão de figura de mapa; não substitui levantamento nem consulta à Prefeitura.

## Hidrografia e bacias de Niterói (dados reais)

`bacias.html` + `geoprocessamento/hidrografia_niteroi.py`: extrai a hidrografia e os nomes das bacias do Mapa 6 da Revisão do Plano Diretor de Niterói (Prefeitura de Niterói, 2019), georreferencia pela grade UTM impressa (SIRGAS 2000 / 23S, EPSG:31983) e gera GeoPackage e GeoJSON em `geoprocessamento/dados/`. Precisão de figura de mapa; o PDF original não é redistribuído.

## Estudo de atualização: hidrografia calculada do terreno

`geoprocessamento/atualizar_hidrografia.py` calcula a rede de drenagem e as bacias a partir de um modelo digital de elevação (Copernicus GLO-30 ou TOPODATA) e compara com a hidrografia de 2019 do Mapa 6.

```
pip install pysheds rasterio geopandas shapely
python geoprocessamento/atualizar_hidrografia.py MDE.tif --limiar 2000
python geoprocessamento/atualizar_hidrografia.py --teste     # terreno sintético, só para testar o fluxo
```

Saídas em `geoprocessamento/dados/`: `hidrografia_calculada.gpkg` (cursos d'água, fozes, bacias) e `comparacao_2019.json` (km em comum, km só no oficial, km só no calculado).
Limites: o MDE não enxerga canais nem rios tamponados; resolução de 30 m; o Copernicus inclui copas e prédios. Projeto acadêmico, sem responsabilidade técnica. Status: script testado com terreno sintético; falta rodar com o MDE real de Niterói.

## Temperatura da superfície de Niterói (Landsat 8)

`temperatura.html` mostra a temperatura da superfície (LST) no verão (24/02/2019) e no inverno (02/06/2020), calculada por `geoprocessamento/temperatura_superficie.py` com imagens Landsat 8 (USGS). Saídas em `temperatura/` (GeoTIFFs, PNGs e `resultados.json`). Sem correção atmosférica: serve para comparar, não para valores absolutos.
