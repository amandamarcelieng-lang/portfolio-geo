# Painel de saneamento em Power BI (rascunho)

Arquivos desta pasta:
- `saneamento_ficticio.csv`: base fictícia (5 municípios, 2020 a 2024).
- `tema_amanda.json`: tema de cores. No Power BI Desktop: Exibição > Temas > Procurar temas.
- `modelo_saneamento.tmdl`: tabela e medidas em DAX. **Não testado** no Power BI Desktop.

Passo a passo:
1. Power BI Desktop > Obter dados > Texto/CSV > escolha `saneamento_ficticio.csv`.
2. Aplique o tema.
3. Crie as medidas (ou cole o script na Visão TMDL, se a sua versão tiver).
4. Monte: 3 cartões (Perdas %, Volume produzido, Volume consumido), linha de Perdas % por ano, barras de Perdas % por município e segmentação de município e ano.
5. Tire o print e publique na página do projeto.

Dados fictícios. Projeto acadêmico, sem responsabilidade técnica.
