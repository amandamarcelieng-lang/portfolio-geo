# Ajustes pontuais no `index.html`

Não substitua o `index.html` inteiro: ele contém os seis projetos, os dados e a estrutura visual atual. Faça as substituições pontuais abaixo.

## 1. Corrigir os quantitativos do WebGIS

A base `sigeo-icarai-3d.json` publicada no repositório contém:
- `drenagem.features.length`: **773**
- `esgoto.features.length`: **197**
- Total das duas redes: **970**

Na seção do projeto “Drenagem, Esgoto e Alagamento em Icaraí”, substituir:

```html
<b>886 trechos oficiais</b>
<small>675 trechos de drenagem (SECONSER) e 211 de rede coletora de esgoto (SIGeo) recortados na Bacia do Rio Icaraí</small>
```

por:

```html
<b>970 trechos oficiais</b>
<small>773 trechos de drenagem (SECONSER) e 197 de rede coletora de esgoto (SIGeo) recortados na Bacia do Rio Icaraí</small>
```

A contagem 970 é a soma das duas coleções efetivamente presentes no GeoJSON. Não alterar as contagens do WebGIS: elas já correspondem ao arquivo de dados.

## 2. Melhorar o texto de contato

Substituir o parágrafo atual da seção `#contato`:

```html
<p>Estudante de Engenharia Ambiental e Sanitária, aberta a estágio, vagas de apoio técnico e parcerias em projetos. Também apoio em planilhas e painéis, sob combinado.</p>
```

por:

```html
<p>Atuo no apoio técnico à engenharia de saneamento e curso Engenharia Ambiental e Sanitária. Estou aberta a oportunidades em saneamento, geoprocessamento e análise de dados, além de parcerias em projetos.</p>
```

## 3. Atualizar os parâmetros de cache

No `<head>`, trocar:

```html
<link rel="stylesheet" href="ios-buttons.css?v=3">
```

por:

```html
<link rel="stylesheet" href="ios-buttons.css?v=4">
```

No final do arquivo, trocar:

```html
<script src="ios-seg.js?v=2" defer></script>
```

por:

```html
<script src="ios-seg.js?v=3" defer></script>
```

## 4. Currículo e LinkedIn

O HTML atual já contém comentários reservando os botões de LinkedIn, e-mail e currículo na seção `#contato`. Não ative esses links com `#`, nem invente um endereço ou arquivo. Assim que o endereço correto do LinkedIn e o PDF do currículo forem fornecidos, inserir os links reais e testar se o PDF abre corretamente.

Sugestão de rótulos:
- `LinkedIn`
- `Baixar currículo (PDF)`
- `GitHub` (manter o link existente)
