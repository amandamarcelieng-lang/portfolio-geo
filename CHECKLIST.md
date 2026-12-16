# Meta do portfólio: Engenharia Ambiental e Sanitária + Técnico em Agrimensura

Lista de tudo que seria forte no portfólio. Vamos marcando `[x]` conforme fizermos juntas.
Base: anúncios de vaga atuais (QGIS + licenciamento + legislação são a dupla que mais se repete, seguida de AutoCAD, Excel/Power BI e experiência em consultoria), plano de carreira de agrimensura (georreferenciamento rural, CAR, SIGEF) e cursos gratuitos de órgãos públicos. Os pontos marcados com (?) precisam de confirmação de datas e certificado.

## 1. Projetos visuais para destaque (o "uau" do portfólio)
- [ ] Mapa de hidrografia e bacias de Niterói (já feito, está na branch `backup-site-completo`)
- [ ] Estudo de temperatura da superfície, verão x inverno (já feito, está no backup)
- [ ] Consulta de endereço: que rio passa perto (já feito, está no backup)
- [ ] Uso e cobertura do solo de Niterói com MapBiomas, evolução 1985–hoje (mapa com controle de ano)
- [ ] Faixa de APP sobre a hidrografia real, com edificações dentro da faixa  (teste de sensibilidade 30 m, 15 m e 1,5 m feito; falta a hidrografia e a FMP oficiais do SIGeo)
- [x] Bacias delimitadas a partir de modelo digital do terreno (script já existe: `atualizar_hidrografia.py`)
- [ ] Mapa de áreas suscetíveis a inundação e deslizamento (declividade + hidrografia)
- [ ] Mapa de cobertura de esgoto e abastecimento por bairro (dados SNIS/IBGE)
- [ ] Balneabilidade das praias (dados do INEA) com mapa e semáforo
- [ ] Estudo do potencial solar de telhados de Niterói (radiação, área e sombreamento)
- [ ] Levantamento topográfico de um terreno real ou simulado: planta, perfil, curvas de nível e memorial descritivo
- [ ] Georreferenciamento: planta e memorial seguindo a norma do INCRA, com tabela de vértices
- [ ] Modelo 3D de relevo de Niterói (curvas de nível + hidrografia)
- [ ] Linha do tempo de imagens de satélite (antes e depois) de uma área em Niterói
- [ ] Painel (dashboard) de indicadores de saneamento de Niterói (SNIS)
- [ ] Mapa-história (storytelling): "A água de Niterói do morro ao mar"

## 1b. Mapas que o mercado pede, para fazer no ArcGIS
Prioridade: começar por 1, 2, 7 e 10. Os itens (A) dependem do ArcGIS Pro; os (O) rodam também no ArcGIS Online.
- [ ] 1. Diagnóstico de área para licenciamento: localização, uso do solo, APP, unidades de conservação, hidrografia (A)
- [ ] 2. Faixa de APP e áreas restritas num terreno ou obra linear (A)
- [x] 3. Alternativa locacional de traçado (coletor Itaipu feito em Python; falta refazer no ArcGIS) (A)
- [ ] 4. Cadastro de rede de saneamento com atributos e mapa de carência de cobertura (A, O)
- [ ] 5. Cobertura de esgoto e abastecimento por bairro, com setores censitários do IBGE (A, O)
- [ ] 6. Suscetibilidade a inundação e deslizamento: declividade, hidrografia, uso do solo, mapeamentos do SGB (A)
- [x] 7. Bacias hidrográficas delimitadas pelo relevo, com o Spatial Analyst (A) — feito em Python (Priority-Flood + D8, Copernicus GLO-30); refazer no ArcGIS Spatial Analyst continua pendente
- [ ] 8. Ilhas de calor: cruzar a temperatura da superfície (Landsat) com vegetação e bairros (A, O)
- [ ] 9. Áreas verdes e cobertura vegetal por habitante, com ranking de bairros (A, O)
- [ ] 10. Planta de georreferenciamento de imóvel: planta, memorial e tabela de vértices no padrão INCRA/SIGEF (A)
- [ ] 11. Levantamento topográfico: TIN, curvas de nível e perfil (A)
- [ ] 12. Ortomosaico e modelo de terreno de drone (A)
- [ ] 13. Painel (Dashboard) de indicadores de saneamento, incorporado no site (O)
- [ ] 14. Story Map: "A água de Niterói, do morro ao mar" (O)
- [ ] 15. Mapa de resíduos e MTR: geração, coleta e destinação (A, O)

## 2. Entregas técnicas que contratante gosta de ver
- [ ] Um relatório ambiental simulado completo em PDF (diagnóstico, impactos, medidas, mapas)
- [ ] Planilha de condicionantes de licença com alertas de prazo
- [ ] Projeto simples de ETE de pequeno porte, com memória de cálculo
- [ ] Dimensionamento de rede de esgoto/água com planilha aberta
- [x] Pré-projeto de parcelamento e drenagem pluvial de uma gleba hipotética em CAD (poligonal, 105 lotes, galerias pelo método racional, DXF, pranchas A3); chuva pela IDF oficial de Niterói (SGB/CPRM 2013); terreno reposicionado em cota 10-16 m (a várzea anterior ficava abaixo do nível do mar); falta topografia de campo, nível de cheia do rio e greide (`estudos/parcelamento-gleba/`)
- [x] Análise multicritério das rotas (7 critérios, AHP com CR 0,003, sensibilidade ±20% e Monte Carlo; prancha 03/03). Pesos são julgamentos meus: falta validar com especialista e dados reais de interferências/custo
- [x] Estudo de alternativa locacional do coletor Piratininga/Cruz Nunes → ETE Itaipu, com ruas reais e interferência em APP medida (premissas e limites na prancha)
- [ ] Estudo de drenagem: vazão pelo método racional (o mapa da bacia de Itaipu já existe: `estudos/bacias-itaipu/`)
- [ ] PGRS completo de uma obra, empresa ou condomínio (modelo)
- [x] Prancha padronizada (carimbo, escala, norte, legenda): estudo do coletor-tronco, em `estudos/coletor-itaipu/`
- [ ] Refazer a prancha do coletor no ArcGIS Pro/Online (dados e passo a passo em `estudos/coletor-itaipu/`)
- [ ] Mais pranchas no mesmo padrão (A3, outros temas)
- [ ] Pasta de projetos no GitHub organizada, com README e dados
- [ ] Um estudo de caso "antes e depois" explicando decisão técnica, não só o mapa

## 3. Ferramentas a mostrar (nível de domínio visível)
- [ ] QGIS (praticamente exigido nas vagas)
- [ ] AutoCAD e Civil 3D (curvas, perfis, locação)
- [ ] ArcGIS (ou ArcGIS Pro)
- [ ] Python para geo (GeoPandas, rasterio) e Google Earth Engine
- [ ] Excel avançado e Power BI
- [ ] EPANET (redes de água) e SWMM (drenagem)
- [ ] Topografia: estação total, GNSS/RTK, nível, e processamento (ex.: Topcon Tools, Leica, Metashape para drone)
- [ ] Sistemas oficiais: SEI, SIGEF/INCRA, CAR/SICAR, MTR-RJ (INEA), SNIS
- [ ] Drone: foto aérea, ortomosaico e modelo digital de terreno (ver exigência de habilitação)
- [ ] Noções de BIM (opcional, diferencial)

## 4. Cursos gratuitos para entrar na lista de certificados
Confirmar datas, vagas e se o certificado é gratuito antes de se inscrever.
- [ ] Série de 6 cursos "Saneamento Básico e Recursos Hídricos: Direitos e Responsabilidades" (ANA, na Escola Virtual.Gov, filtro "Água e Saneamento") (?)
- [ ] Gerenciamento de recursos hídricos, 15 h (ANA + Enap) (?)
- [ ] Catálogo EAD da ANA (outorga, comitês de bacia, cobrança, regulação): capacitacao.ana.gov.br (?)
- [ ] Geoprocessamento com QGIS (extensão UNESPAR, até 60 h de certificado, online) (?)
- [ ] Geoprocessamento com QGIS 3 (Laboratório de Geotecnologias, Mackenzie) (?)
- [ ] Introdução ao Google Earth Engine (Imazon, ao vivo no Zoom) (?)
- [ ] MapBiomas: cursos e oficinas de uso e cobertura do solo (?)
- [ ] Sensoriamento remoto: materiais e cursos do INPE (?)
- [ ] Escola Virtual.Gov: cursos de licitações, SEI, gestão de projetos e LGPD (?)
- [ ] Microsoft Learn: Power BI e Excel, trilhas gratuitas (certificado de conclusão) (?)
- [ ] Treinamentos da EPA para SWMM e EPANET (material aberto, em inglês) (?)
- [ ] CREA-RJ e CONFEA: palestras e cursos gratuitos para estudantes (?)
- [ ] Georreferenciamento de imóveis rurais e SIGEF: materiais e cursos do INCRA (?)

## 5. Currículo e posicionamento
- [ ] Contato real: LinkedIn, e-mail e currículo em PDF (botões já estão preparados e comentados)
- [ ] Instituição e previsão de formatura na seção Sobre
- [ ] Registro de estudante/técnica: CREA-RJ (estudante e técnico em agrimensura via CFT/CRT, confirmar o conselho correto para a Amanda)
- [ ] Texto curto "o que posso fazer por você" (3 serviços claros)
- [ ] Seção Experiência com resultados em números (contratos, manifestos, prazos cumpridos)
- [ ] LinkedIn com as mesmas palavras-chave das vagas (QGIS, licenciamento, saneamento, geoprocessamento)
- [ ] Cadastro em Lattes e em plataformas de vagas ambientais
- [ ] Participar de um evento da área (ABES, AESabesp, congresso de geoprocessamento) e colocar no portfólio

## 6. Site (visual)
- [ ] Página inicial limpa (feito)
- [ ] Uma página por projeto, com resultado primeiro e método depois
- [ ] Seção "Projetos" com 4 a 6 destaques, não mais
- [ ] Mapas e gráficos interativos em tons claros, estilo iPhone
- [ ] Versão em inglês de um ou dois projetos (para vagas internacionais)

- [x] Rede coletora PV-01 a PV-05: planta, perfil e quantitativos (DXF + prancha A3) em `estudos/rede-esgoto-pv01-pv05/`
- [x] Verificação hidráulica demonstrativa da rede (Manning: lâmina, velocidade, tensão trativa)
- [ ] Dimensionamento hidráulico com a vazão de uma bacia real (NBR 9649)
