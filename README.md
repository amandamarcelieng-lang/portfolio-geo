# Portfólio — Amanda Marceli Perez Rodrigues

**Estudante de Engenharia · Tecnóloga em Gestão Ambiental (IFF)**  
Geoprocessamento · Saneamento & Drenagem Urbana · WebGIS 3D · IoT / SCADA · Dados & CAD · Niterói, RJ

🌐 **Portfólio ao vivo:** https://amandamarcelieng-lang.github.io/portfolio-geo/

---

## Projetos Publicados

| Projeto | Escopo Técnico | Acesso |
| --- | --- | --- |
| **WebGIS 3D + Dossiê — Drenagem, Caio Martins e Gêmeo IoT** | Mapa 3D da Bacia do Rio Icaraí (7,50 km²) com **970 trechos oficiais do HUB SIGeo Niterói** (773 drenagem SECONSER + 197 esgoto + ETE Icaraí 1.350 l/s), simulação chuva × maré, reservatório **Caio Martins (102.659 m³ · Contrato ION 82/2026)**, **Gêmeo Digital IoT (8 nós)**, equipamentos reais em campo e planilha interativa de custos (TCO 5 anos −67,7% vs. turnkey) | [Abrir WebGIS 3D](https://amandamarcelieng-lang.github.io/portfolio-geo/mapa-3d-icarai.html) |
| **Painel CCO — Monitoramento de Chuva e Drenagem IoT** | Painel operacional SCADA-IoT em tempo real com **4 estações pluviométricas**, mapa interativo (Satélite / Ruas), **8 nós IoT**, nível e regras RTC do reservatório Caio Martins, hidrograma, simulação de queda 4G (fail-safe CLP) e exportação CSV | [Abrir Painel CCO](https://amandamarcelieng-lang.github.io/portfolio-geo/painel-monitoramento-icarai.html) |
| **Indicadores de Saneamento e Perdas de Água (SNIS / SINISA)** | Painel interativo da RMRJ (SINISA 2023–2024) frente às metas da Lei 14.026/2020 e Portaria 490/2021, com planilha Excel, tema Power BI e medidas DAX/M | [Abrir Dashboard](https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-saneamento-snis.html) |
| **Alternativa Locacional de Coletor-Tronco** | Comparação multicritério (AHP + Monte Carlo) de rotas até a ETE Itaipu, pré-dimensionamento hidráulico (Manning), desenho CAD (DXF) e pranchas A4/A3 | [Abrir Estudo](https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-coletor.html) |
| **Parcelamento e Drenagem de uma Gleba** | Poligonal com azimutes, divisão em lotes, faixa de proteção ambiental (APP) e drenagem pluvial pelo método racional em CAD | [Abrir Estudo](https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-parcelamento.html) |
| **Onde Falta Rede de Esgoto em Niterói** | Mapa interativo (ArcGIS JS) dos 52 bairros de Niterói cruzados com o Censo 2022 do IBGE (92,9% de cobertura) | [Abrir Mapa](https://amandamarcelieng-lang.github.io/portfolio-geo/mapa-esgoto.html) |
| **Onde a Cidade Encosta na Área Protegida (APP)** | Sobreposição de edificações de Niterói com APPs de encosta e topo de morro (434 construções em contato com área protegida) | [Abrir Mapa](https://amandamarcelieng-lang.github.io/portfolio-geo/mapa-app.html) |
| **O Que Dá para Aproveitar de um Lote em Encosta** | Estudo de restrições ambientais (APP, declividade e quadro de áreas) com prancha A3 e memorial descritivo | [Abrir Estudo](https://amandamarcelieng-lang.github.io/portfolio-geo/estudo-restricoes.html) |

---

## Stack & Ferramentas

- **SIG & Cartografia:** QGIS, ArcGIS JS, MapLibre GL JS, Leaflet, GeoJSON, SIRGAS 2000 / UTM 23S (`EPSG:31983`), HUB SIGeo Niterói
- **Saneamento, Drenagem & IoT:** Diagnóstico de micro/macrodrenagem, reservatório de detenção com controle em tempo real (RTC), arquitetura LoRaWAN AU915, SNIS / SINISA
- **CAD & Dados:** AutoCAD (DXF), pranchas técnicas ABNT, Python, Power BI (DAX / Power Query M), Excel, Chart.js, HTML / CSS / JS

---

## Estrutura do Repositório

- `index.html` — Página principal do portfólio
- `mapa-3d-icarai.html` — WebGIS 3D + Dossiê Técnico da Bacia do Rio Icaraí (Caio Martins, Gêmeo IoT, Equipamentos e Planilha de Custos)
- `painel-monitoramento-icarai.html` — Painel CCO operacional de monitoramento de chuva, drenagem e 8 nós IoT
- `estudo-*.html` — Estudos técnicos interativos (SNIS/SINISA, coletor-tronco, parcelamento e restrições ambientais)
- `mapa-esgoto.html` e `mapa-app.html` — Mapas temáticos interativos de Niterói
- `sigeo-icarai-3d.json` e `01_*.geojson`–`05_*.geojson` — Camadas geoespaciais recortadas em SIRGAS 2000 / UTM 23S
- `dados/`, `estudos/`, `geoprocessamento/`, `temperatura/` — Bases, scripts Python e análises geoespaciais

---

## Contato

- **LinkedIn:** https://www.linkedin.com/in/amanda-rodrigues-ambiental/
- **E-mail:** amandamarceli.eng@gmail.com
