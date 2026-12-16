# Bacia da Lagoa de Itaipu pelo relevo

**O que é:** delimitação da bacia da Lagoa de Itaipu (Niterói) a partir de um modelo digital de elevação, comparada com o limite oficial do Mapa 6 (Plano Diretor, 2017).

## Método
- Relevo: Copernicus GLO-30 (modelo de superfície, 30 m, EGM2008), 2 blocos (S23 W044 e S23 W043), reprojetado para SIRGAS 2000 / UTM 23S (EPSG:31983), área E 693000–709000, N 7457000–7466500.
- Água: Lagoa de Itaipu, mar e demais corpos d'água (Overture Maps `base/water`) tratados como saídas.
- Condicionamento: Priority-Flood com epsilon (preenche depressões só até o transbordo). Fluxo D8. A literatura prefere "breaching"; não havia ferramenta disponível aqui.
- Rios: limiar de 130 células (0,12 km²), escolhido para igualar a extensão da hidrografia do Mapa 6. A varredura de outros limiares está em `bacias-itaipu.json`.
- Sub-bacias: cada entrada de rio na lagoa com mais de 1 km².

## Resultado
- Bacia modelada (com a lagoa): 23,7 km². Limite oficial digitalizado do PDF: ~25,2 km² (−5,7%). Sobreposição (IoU) 0,86; 95% do modelado dentro do oficial.
- Rios modelados x Mapa 6 (90 m): 64% e 65%.
- As alternativas A e B do coletor cruzam as sub-bacias 1 e 2. O PV-01 fica fora da bacia da lagoa.

## Limitações
- Modelo de superfície de 30 m: não vê ruas, galerias nem canalizações.
- O limite oficial foi extraído por cor do PDF e georreferenciado pela grade: margem de poucas dezenas de metros. A área de 25,2 km² é estimativa, não dado publicado.
- Simulação demonstrativa, não substitui estudo hidrológico.

## Reproduzir
`python geoprocessamento/bacias_itaipu.py DEM1.tif,DEM2.tif PASTA_COLETOR PASTA_SAIDA` e depois `python geoprocessamento/mapa_bacias.py PASTA_SAIDA PASTA_COLETOR mapa.png`. (O limite oficial `_oficial.npy` vem da digitalização do PDF, feita fora do script.)
