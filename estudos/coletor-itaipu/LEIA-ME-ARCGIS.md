# Refazer o estudo do coletor no ArcGIS

Os dados prontos estão em `arcgis/`:
- `coletor_itaipu.gpkg` (ArcGIS Pro lê direto) com as camadas `vias`, `cursos_dagua`, `lagoa`, `app_30m`, `alternativa_A`, `alternativa_B`, `pontos`.
- `coletor_itaipu_shapefiles.zip` (para subir no ArcGIS Online: Conteúdo → Novo item → Seu dispositivo → Publicar como camada de feições).
- Sistema de coordenadas de tudo: SIRGAS 2000 / UTM 23S (EPSG:31983).

O que o Python calculou serve de **gabarito**. Se o ArcGIS der números parecidos, o estudo está validado nas duas ferramentas.

| Resultado (gabarito) | Alt. A | Alt. B |
|---|---|---|
| Extensão | 4.716 m | 4.980 m |
| Trecho em APP | 1.967 m | 1.188 m |
| Travessias de curso d'água | 11 | 5 |

## Passo a passo no ArcGIS Pro
1. **Novo projeto** e adicione `vias`, `cursos_dagua`, `lagoa`, `pontos` (do GeoPackage). Defina o mapa em EPSG:31983.
2. **APP**: ferramenta *Buffer* em `cursos_dagua`, 30 metros, *Dissolve All*. Faça outro buffer de 30 m na `lagoa` e use *Erase* com a própria lagoa (a APP fica só em terra). Una os dois com *Union/Merge*.
3. **Rede viária**: *Create Network Dataset* a partir de `vias` (custo = comprimento). Precisa da extensão Network Analyst.
4. **Alternativa A**: *Make Route Analyst Layer* → *Add Locations* com os dois pontos de `pontos` → *Solve*. Esse é o menor caminho.
5. **Alternativa B**: refaça a rota com a APP como *Scaled Cost Polygon Barrier*, fator **13** (no Python o custo é comprimento + 12 × trecho em APP). Resolva de novo.
6. **Medições**: *Intersect* (rota × APP) e *Summarize Geometry* para somar o comprimento em APP. *Intersect* (rota × `cursos_dagua`, saída em pontos) e conte para as travessias.
7. **Prancha**: *Inserir → Novo layout* em A4 paisagem. Mapa principal, mapa de localização (*Locator*), legenda, norte, barra de escala e uma tabela com a síntese. Exporte em PDF.

## Sem Network Analyst, ou só com ArcGIS Online
- No Map Viewer, a ferramenta *Encontrar rotas* (consome créditos) resolve a alternativa A. A alternativa B, com barreira de custo, é mais fácil no Pro.
- A rota pronta do Python está em `alternativa_A` e `alternativa_B`: suba as duas, desenhe a prancha e confira só as medições (*Criar áreas de influência* e *Sobrepor camadas*).

## Premissas e limites (iguais aos da prancha)
- PV-01 e ETE Itaipu são pontos assumidos.
- APP de 30 m como triagem. A hidrografia do Mapa 6 inclui trechos canalizados e talvegues sem água permanente.
- O estudo publicado usa o modelo de terreno a laser da Prefeitura (2 m, 2019). O perfil em `relevo.json` é de uma versão anterior, com SRTM de 30 m, e serve só de referência. Cota de fundo exige topografia de campo.
