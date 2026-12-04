# Municípios em contexto

Projeto 11, versão 1.0.0. População, área e densidade de Curitiba, Londrina e Maringá segundo o Censo 2022. Curitiba é o destaque inicial; município e indicador são selecionáveis. Gráfico e tabela preservam unidades e período. Valores ausentes não viram zero.

Fonte oficial: [API de agregados IBGE](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3), [metadados da tabela 4714](https://servicodados.ibge.gov.br/api/v3/agregados/4714/metadados). A aplicação reorganiza os dados, mantendo atribuição e amostra com a data de coleta. Consulte as condições na fonte antes de outra reutilização.

```sh
cd projects/ibge-dashboard
npm test
npm start
# http://localhost:3011
# Atualização opcional da amostra; requer internet
node ../dashboard-kit/capture.mjs
```

Node 24.18+, sem pacotes externos. Inclua a pasta irmã `dashboard-kit`. Porta em `settings.mjs` ou variável `PORT`; consultas e indicadores em `public/config.js`. Não precisa de chave.

Consulta ao vivo e amostra são modos distintos. Uma consulta feita hoje continua mostrando **Censo 2022**, não população atual. Falha de rede exige nova tentativa ou seleção explícita da amostra. Há três municípios no escopo; não há projeções ou séries históricas.

Dois testes do adaptador e dois do transporte compartilhado aprovados. Consulta real, seleção de município/indicador e amostra verificadas no navegador em 04/12/2026. Captura exportada e Android físico ainda pendentes. Não há demonstração online publicada. [Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Municípios em contexto em execução local](../../docs/images/ibge.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
