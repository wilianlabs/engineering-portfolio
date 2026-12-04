# 11 — Municípios em contexto: relatório técnico e didático

Referência: versão 1.0.0 de `ibge-dashboard` e `dashboard-kit`, validada em 04/12/2026.

## Problema e utilização

Comparar municípios exige compatibilidade de período e unidade. Este painel usa uma única tabela do Censo 2022 para Curitiba, Londrina e Maringá. Inicie pelo README, selecione o município em Destaque e um indicador para o gráfico. A tabela permite conferir todos os valores. O campo de texto restringe gráfico e tabela; não altera o cartão do destaque. O botão de amostra mantém a data de captura e informa que não houve consulta ao vivo.

O aprendizado principal é integrar séries por chave, preservar metadados e distinguir ausência de zero. Na automação, a leitura de um instrumento só é interpretável com sua unidade e instante de referência; um número populacional também precisa dessas informações.

## Arquivos e arquitetura

```text
ibge-dashboard/
  package.json              comandos de execução e testes
  settings.mjs              porta 3011; PORT pode substituir
  public/config.js          fonte, métricas, url, normalize
  public/sample.json        respostas públicas com capturedAt
  test/ibge.test.js          contrato, ausência, período e unidades
  docs/                     este relatório
dashboard-kit/
  server.mjs                servidor de arquivos em loopback
  index.html / style.css    estrutura e visual comuns
  app.js                    load / render e eventos
  data.js                   readDataset: live ou sample
  chart.js                  validNumber / chartRows / drawChart
  capture.mjs               recaptura explícita da amostra
  test-data.mjs             falhas, retry e datas de captura
```

```mermaid
flowchart LR
  Botao --> load
  load --> readDataset
  readDataset --> IBGE[Agregados 4714 / 2022]
  readDataset --> JSON[Amostra local]
  IBGE --> normalize
  JSON --> normalize
  normalize --> Map[Map por código municipal]
  Map --> render
  render --> Tela[Cartões + SVG + tabela]
```

Não há banco ou autenticação. O estado permanece em memória durante a sessão de página; nenhum dado pessoal é solicitado. O servidor entrega apenas arquivos permitidos. A aplicação usa `fetch` diretamente no IBGE e expõe sua origem na tela.

## Modelo e integração

Tabela 4714; período 2022; variáveis `93` população em Pessoas, `6318` área em Quilômetros quadrados, `614` densidade em Habitante por quilômetro quadrado. Localidades N6: `4106902`, `4113700`, `4115200`. `url()` monta a consulta oficial com essas dimensões. Os [metadados](https://servicodados.ibge.gov.br/api/v3/agregados/4714/metadados) foram consultados para confirmar identificadores e unidades.

`normalize(raw)` percorre variáveis, resultados e séries. Um `Map` usa o código IBGE como chave; nomes são rótulos, pois podem mudar ou coincidir. Cada município começa com três valores `null`, depois recebe os números disponíveis. `serie['2022']` define o período; outra data não é usada implicitamente. Marcadores não numéricos permanecem ausentes. Unidades inesperadas provocam erro, evitando mistura silenciosa. O resultado comum é `{rows, period, note}`; cada linha contém `{id, label, values}`.

```js
// As três variáveis podem chegar em séries diferentes.
if (!map.has(local.id)) {
  map.set(local.id, {id: local.id, label: local.nome,
    values: {'93': null, '6318': null, '614': null}});
}
```

O relacionamento é município 1:N indicadores dentro de uma linha. Não recalculamos densidade a partir da área arredondada exibida: mostramos a densidade publicada pela fonte. Curitiba aparece primeiro por regra explícita, não por depender da ordem da resposta.

## Do clique ao resultado

Consultar chama `load('live')`, incrementa a geração de requisição e aborta a anterior. `readDataset` verifica HTTP e converte JSON; `normalize` valida unidades e reúne séries. `load` aceita apenas a resposta da geração atual, preenche as opções de destaque e apresenta fonte, período e instante de consulta. `render` usa `textContent` para cartões e tabela; `drawChart` usa nós SVG. Ao selecionar Maringá, somente `render` roda: não é necessário consultar novamente o conjunto já recebido. Ao escolher a amostra, `readDataset` lê `sample.json`, verifica sua data e preserva `capturedAt`; o banner muda. Um erro não ativa esse modo sozinho.

A escala inclui zero. A tabela é alternativa textual ao gráfico e mantém unidades no cabeçalho. Números usam pt-BR e duas casas na apresentação, enquanto a fonte preserva a precisão original no JSON. O instante atual de consulta não altera o período histórico do Censo.

## Decisões, rotas e permissões

Reutilizamos `dashboard-kit` em vez de copiar interface e estados de falha. Um banco seria desnecessário para três municípios públicos. SVG nativo evita bibliotecas para um gráfico simples; uma biblioteca de gráficos seria apropriada para interações mais complexas. Não há estimativa populacional, análise causal ou comparação entre anos incompatíveis.

GET/HEAD locais: `/`, `/app.js`, `/style.css`, `/chart.js`, `/data.js`, `/config.js`, `/sample.json`. Outras rotas retornam 404. `server.mjs` verifica Host, usa loopback e CSP. Sem contas ou tokens porque os dados são públicos. A integração externa é somente leitura na API de agregados; esta aplicação não envia dados do usuário ao IBGE.

## Reproduzir, verificar e investigar

Na pasta do projeto: `npm test`, `npm start`, abra `http://localhost:3011`. Requer Node 24.18+ e a pasta irmã `dashboard-kit`, sem npm install. Da raiz, `node --test projects/dashboard-kit/test-data.mjs`. Para atualizar a amostra, `node ../dashboard-kit/capture.mjs` dentro da pasta do painel. Revise origem e data antes de publicar o JSON.

Dois testes do adaptador e dois compartilhados aprovados, cobrindo ausência, unidades, período e falhas/retry. Consulta real no navegador confirmou Curitiba com 1.773.718 habitantes, área 434,892 km² e densidade 4.078,53 hab/km² para 2022; não são números atuais por consequência de terem sido consultados em 2026. Seleção de Maringá, troca de métrica e banner de amostra também verificados. Não houve teste físico Android nem arquivo de captura exportado nesta versão.

Se a API falhar, tente novamente ou use amostra. Se unidades mudarem, confira os metadados antes de adaptar o código. Uma série ausente deve aparecer como indisponível; não preencha zero para deixar o gráfico completo. Se a porta estiver ocupada, configure `PORT`. Mantenha o diretório de execução correto para localizar `settings.mjs`.

## Limites e estudo

Há três municípios e um período. Sem série temporal, exportação de planilha, armazenamento persistente ou hospedagem online. A consulta ao vivo depende da disponibilidade e CORS da fonte. Os dados públicos são atribuídos ao IBGE; a amostra reproduz o retorno oficial e informa sua coleta.

Leitura recomendada: `public/sample.json` → `public/config.js` → `dashboard-kit/data.js` → `app.js` → `chart.js` → testes. Glossário: **agregado** é um conjunto tabulado; **dimensão** identifica local/período/variável; **série** associa períodos a valores; **chave** identifica uma entidade; **Map** associa chaves a registros; **metadados** descrevem dados; **supressão** indica valor não publicado, não zero.

Exercícios: (1) acrescente um município de código confirmado; (2) ordene o gráfico por população; (3) exiba população como participação no total dos três; (4) crie um teste com área ausente.

Orientações de solução: (1) atualize `url`, recapture a amostra e confira o nome retornado; (2) ordene cópia das linhas, mantendo `null` ao fim; (3) descreva explicitamente o denominador e não o chame de população do Paraná; (4) remova a série no fixture e espere `null`, preservando os outros indicadores.

Perguntas: por que usar código e não nome como chave? Por que 2026 não é o período de referência? Por que não recalcular densidade usando a área arredondada? Qual diferença entre zero e supressão? Como você demonstraria que gráfico e tabela usam as mesmas linhas?

Fontes: [API de agregados](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3), [metadados da tabela 4714](https://servicodados.ibge.gov.br/api/v3/agregados/4714/metadados), [dados abertos IBGE](https://www.ibge.gov.br/acesso-informacao/dados-abertos.html).
