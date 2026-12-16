# Rede coletora de esgoto · PV-01 a PV-05 (demonstrativo)

Primeiros 320 m da Alternativa B do estudo do coletor-tronco (Estrada Francisco da Cruz Nunes, Niterói/RJ).

Arquivos: `rede-esgoto-pv01-pv05.dxf` (editável, SIRGAS 2000 / UTM 23S), `.pdf` e `.png` (prancha A3), `.json` (planilha de cálculo).
Scripts: `geoprocessamento/rede_esgoto_pv.py` e `geoprocessamento/prancha_rede_pv.py`.

## Ruas
A rede passa pela Rua do Acadêmico (25 m) e pela Estrada Francisco da Cruz Nunes (295 m), as mesmas ruas dos primeiros 320 m da Alternativa B (conferido por `geoprocessamento/ruas_da_rota.py`; resultado completo em `ruas-da-rota.json`). A Alternativa B segue a Estrada por cerca de 2,6 km e depois entra por ruas menores até a ETE; a A usa a Estrada por cerca de 4 km.

## Vista 3D
`rede-3d.json` traz o relevo (grade de 8 m), as ruas, o tubo e os poços usados na aba "Vista 3D" da home (three.js, em `vendor/`).

## Método
- PVs a cada 80 m sobre o eixo da rua (rota da Alt. B), a partir do PV-01.
- Ruas: nomes do Overture Maps. Os trechos sem nome no mapa receberam o nome mais frequente entre os pontos de endereço colados neles (mínimo de 2 endereços e 60% de maioria). Ruas sem endereços ficam sem rótulo.
- Terreno: SRTM 30 m (AWS Terrain Tiles), média móvel de 60 m. Precisão de alguns metros.
- Declividade da rede = a do terreno, limitada entre 0,5% e 5%; cobertura mínima 1,20 m; DN 200; vala 0,80 m; lastro 0,15 m.
- Escavação = profundidade da geratriz inferior + lastro. Reaterro = escavação − lastro − volume do tubo.

## Resultado
Extensão 320 m · escavação 467,15 m³ · lastro 38,40 m³ · reaterro 418,71 m³.
Entre PV-04 e PV-05 o terreno sobe; a rede segue com 0,5% e a profundidade chega a 2,90 m no PV-05.

## Verificação hidráulica (demonstrativa)
Manning, n = 0,013. População fictícia de 2.500 hab, 150 L/hab·dia, C = 0,8, k1 = 1,2, k2 = 1,5, infiltração 0,1 L/s·km: vazão de fim de plano 6,3 L/s (usada em todos os trechos). Vazão inicial de 1,5 L/s para a tensão trativa.
Critérios: lâmina ≤ 75%, tensão trativa ≥ 1 Pa, velocidade ≤ 5 m/s. Resultado: os 4 trechos atendem (lâmina 24–36%, v 0,63–1,07 m/s, tensão 1,05–3,33 Pa). O trecho PV-04 → PV-05 passa com folga mínima (1,05 Pa).
Os volumes de escavação foram conferidos por integração a cada 1 m (diferença 0,0%).

## Limitações
Projeto demonstrativo, sem responsável técnico. A vazão vem de população fictícia, não de uma bacia real; conferir a NBR 9649 vigente. Em projeto real, usar levantamento topográfico.

## Série de pranchas
Prancha 01/03: estudo do coletor-tronco (`../coletor-itaipu/`). Prancha 02/03: esta rede, detalhe dos primeiros 320 m da Alternativa B. As duas usam a mesma paleta, o mesmo cabeçalho, as mesmas convenções cartográficas, o mesmo carimbo e as mesmas fontes de dados. A 01/03 marca no mapa o retângulo do detalhe, e a 02/03 traz o quadro de localização com a rota inteira.

## Vista 3D da rota inteira
`../coletor-itaipu/coletor-3d.json` (gerado por `geoprocessamento/coletor_3d.py`) traz o relevo em grade de 25 m, a lagoa e o mar, as ruas, as Alternativas A e B e os nomes das ruas principais (de `ruas-da-rota.json`). Aparece na home, no bloco "As duas rotas no relevo".
