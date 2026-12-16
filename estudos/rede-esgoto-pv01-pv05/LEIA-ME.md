# Rede coletora de esgoto · PV-01 a PV-05 (demonstrativo)

Primeiros 320 m da Alternativa B do estudo do coletor-tronco (Estrada Francisco da Cruz Nunes, Niterói/RJ).

Arquivos: `rede-esgoto-pv01-pv05.dxf` (editável, SIRGAS 2000 / UTM 23S), `.pdf` e `.png` (prancha A3), `.json` (planilha de cálculo).
Scripts: `geoprocessamento/rede_esgoto_pv.py` e `geoprocessamento/prancha_rede_pv.py`.

## Método
- PVs a cada 80 m sobre o eixo da rua (rota da Alt. B), a partir do PV-01.
- Terreno: SRTM 30 m (AWS Terrain Tiles), média móvel de 60 m. Precisão de alguns metros.
- Declividade da rede = a do terreno, limitada entre 0,5% e 5%; cobertura mínima 1,20 m; DN 200; vala 0,80 m; lastro 0,15 m.
- Escavação = profundidade da geratriz inferior + lastro. Reaterro = escavação − lastro − volume do tubo.

## Resultado
Extensão 320 m · escavação 467,15 m³ · lastro 38,40 m³ · reaterro 418,71 m³.
Entre PV-04 e PV-05 o terreno sobe; a rede segue com 0,5% e a profundidade chega a 2,90 m no PV-05.

## Limitações
Projeto demonstrativo, sem responsável técnico. Sem dimensionamento hidráulico (vazão, lâmina, tensão trativa) nem verificação da NBR 9649. Em projeto real, usar levantamento topográfico.
