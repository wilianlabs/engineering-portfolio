# 05 — Tempo em contexto: relatório técnico e didático

Referência: versão 1.0.0 de `public-dashboard` e `dashboard-kit`, validada em 04/12/2026.

## Problema, uso e conceitos

Uma resposta de API contém números e estruturas, mas não explica sozinha o que comparar. O painel transforma sete dias de previsão em cartões, gráfico e tabela. Inicie conforme o README, escolha Curitiba, Florianópolis ou São Paulo, selecione o dia em Destaque e a métrica do gráfico. Digitar uma data filtra gráfico e tabela; os cartões continuam mostrando o destaque escolhido. O botão de amostra permite reprodução sem depender do fornecedor.

Aprenda HTTP assíncrono, adaptação de formatos, estados de interface, unidades, SVG e cancelamento. Em eletrônica, um transdutor precisa de uma escala conhecida: aqui `normalize` só aceita °C e mm, impedindo representar outra unidade com um rótulo incorreto.

## Estrutura e responsabilidades

```text
public-dashboard/
  package.json             comandos e versão; sem dependências
  settings.mjs             porta 3005
  public/config.js         cidades, URL, textos, unidades, normalize
  public/sample.json       resposta pública e instante real de captura
  test/weather.test.js     contrato meteorológico e valores extremos
  docs/                    este relatório
dashboard-kit/             infraestrutura compartilhada, pasta irmã
  server.mjs               HTTP local, caminhos permitidos, cabeçalhos
  index.html               controles, regiões de estado e tabela
  style.css                apresentação responsiva
  app.js                   load, render e eventos de interação
  data.js                  readDataset e seleção explícita da origem
  chart.js                 validNumber, chartRows, drawChart
  capture.mjs              atualização manual da amostra
  test-data.mjs            erro HTTP/rede, retry e data da amostra
```

## Arquitetura e dados

```mermaid
flowchart LR
  Controle --> load
  load --> readDataset
  readDataset --> API[Open-Meteo]
  readDataset --> Amostra[sample.json]
  API --> normalize
  Amostra --> normalize
  normalize --> render
  render --> Cartoes
  render --> SVG
  render --> Tabela
```

O servidor só entrega arquivos; a consulta pública ocorre no navegador. Não existe banco, usuário, token ou relacionamento de contas. O modelo normalizado é `{rows, period, note}`; cada linha tem `id`, `label` e `values` com `maximum`, `minimum`, `rain`. `null` significa indisponível; zero é um valor válido. A amostra armazena `source`, `docs`, `license`, `capturedAt` e `payloads` indexados por cidade. O modelo de apresentação é separado do formato externo para permitir testes e reutilização pelo IBGE.

## Uma operação completa

Ao escolher São Paulo, o evento `change` chama `load('live')`. `load` aumenta `requestId`, aborta a requisição anterior, limpa os dados antigos e mostra Carregando. `readDataset` usa `url` para montar `/v1/forecast` com coordenadas públicas fixas e as três variáveis diárias. HTTP diferente de 2xx gera erro; uma resposta aceita passa por `normalize`, que verifica comprimentos das séries e unidades. A aplicação ignora uma resposta cujo identificador deixou de ser atual, evitando que uma cidade anterior sobrescreva a nova. `render` constrói nós com `textContent`, preservando texto sem interpretar HTML externo. `drawChart` calcula uma escala que inclui zero e acomoda valores negativos. A tabela contém os números em formato pt-BR.

```js
if (id !== requestId) return; // uma consulta antiga não altera a tela
// Em data.js: amostra conserva seu instante original, não o relógio atual.
return {result: config.normalize(body.payloads[query], query), received: body.capturedAt};
```

`AbortController` limita a espera a 12 segundos. `finally` libera os botões da requisição atual. Um erro mostra nova tentativa e amostra como escolhas; nunca converte uma falha em suposto sucesso ao vivo. O filtro vazio de resultados mostra uma mensagem e tabela sem linhas. A seleção de destaque não é um filtro, decisão indicada no rótulo dos controles.

## Rotas, segurança e alternativas

`server.mjs` serve GET/HEAD `/`, `/app.js`, `/style.css`, `/chart.js`, `/data.js`, `/config.js`, `/sample.json`; caminhos fora da lista recebem 404. Loopback e validação de Host evitam exposição acidental em rede. CSP permite consultas às duas fontes oficiais compartilhadas; nenhuma chave é embutida. Sem autenticação porque os dados são públicos. Um proxy seria necessário para segredos, mas não há segredos nesta integração.

Reutilizar o núcleo de interface do painel IBGE reduz duplicação. SVG nativo resolve o gráfico pequeno sem uma biblioteca de visualização. Um framework reativo seria alternativa para uma interface maior; não é necessário para três seletores. A API externa é preferível a inventar previsões. Sua disponibilidade e condições de uso permanecem dependências reais.

## Execução, testes e diagnóstico

Node 24.18+, `npm test` e `npm start` na pasta do painel. Na raiz do repositório, `node --test projects/dashboard-kit/test-data.mjs` verifica o transporte. `PORT` é opcional; `settings.mjs` funciona como configuração de exemplo. Para atualizar somente dados públicos, execute `node ../dashboard-kit/capture.mjs` na pasta do painel, revise o JSON e sua data antes de versionar.

Resultados: dois testes do adaptador e dois do transporte aprovados. Verificam unidade/formato incorretos, números negativos, zero, ausência, filtro sem resultados, HTTP 503, falha de rede, nova tentativa e amostra sem data. Navegador consultou a fonte real, exibiu sete datas, mostrou filtro vazio e depois banner explícito de amostra. Falhas de rede foram exercitadas por funções injetadas, não por desligamento físico da conexão.

Se a porta estiver ocupada, altere `PORT`; se faltar arquivo, confirme que executou dentro da pasta do painel e manteve a pasta irmã. Erro de unidade deve ser investigado no contrato da API, não contornado mudando apenas o rótulo. HTTP 429 requer reduzir consultas e respeitar o fornecedor. Sem rede, use a amostra. Não há cache persistente ou atualização automática.

Limites: previsão muda; data de consulta não prova acerto. Só três cidades, sete dias e uso demonstrativo não comercial. Não testado em Android físico. Capturas foram inspecionadas na sessão, mas arquivo de screenshot ainda não integra esta versão. Não há implantação online desta aplicação.

## Estudo guiado

Leia `config.js` → `data.js` → `app.js` → `chart.js` → `server.mjs` → testes. Compare primeiro uma resposta em `sample.json` com uma linha normalizada.

Glossário: **contrato** é o formato esperado; **adapter** converte formatos; **payload** é o corpo de dados; **abort** cancela uma espera; **race condition** depende da ordem de conclusões; **SVG** descreve gráficos vetoriais; **null** representa ausência.

Exercícios: (1) acrescente uma quarta cidade; (2) crie filtro só de dias com chuva; (3) mostre a amplitude térmica no destaque; (4) diferencie visualmente valores indisponíveis sem confundi-los com zero.

Orientações de solução: (1) adicione coordenadas em `queries`, capture novamente e verifique a atribuição; (2) aplique o predicado após normalização, preservando tabela e gráfico iguais; (3) subtraia máxima/mínima apenas se ambas forem números; (4) use texto e estilo, sem depender só da cor. Inclua casos de ausência nos testes das alterações.

Perguntas: por que o relógio da amostra não é o da consulta? O que ocorre se Curitiba responder depois de São Paulo? Por que `0 || 'ausente'` seria incorreto? Onde se altera uma unidade e onde ela é validada? Você consegue acompanhar o clique até a tabela sem consultar este relatório?

Fontes: [documentação Open-Meteo](https://open-meteo.com/en/docs), [licença](https://open-meteo.com/en/license), [Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API), [AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController).
