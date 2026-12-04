# 03 — Oficina: relatório técnico e didático

Referência: aplicação 1.0.0, Node 24.18+, `stripe@23.2.0`, API padrão do SDK `2026-11-18.endive`. Validação local em 04/12/2026. Integração remota pendente de credenciais de teste; nenhum pagamento foi realizado.

## Problema, uso e aprendizagem

Um botão de pagamento precisa ligar o pedido local a uma confirmação confiável. O projeto apresenta uma oficina fictícia de R$ 49,00, cria uma Checkout Session de teste e mantém o pedido até a confirmação por webhook. O cartão é preenchido apenas na página hospedada do Stripe, nunca nesta aplicação. Sem configuração, o catálogo continua visível e a tela informa por que o botão está desativado.

Aprenda separação cliente/servidor, autoridade do preço, integração assíncrona, autenticação de mensagens, idempotência e estados. Como num circuito de comando e retorno, enviar o comando não comprova o efeito: retornar da página externa não comprova pagamento. O webhook assinado faz o papel de confirmação, associado à identidade correta do pedido.

## Estrutura e responsabilidades

```text
checkout/
  package.json / package-lock.json   versão, comandos e dependência fixada
  .env.example                      configuração sem credenciais
  core.js                           catálogo, validação, banco e regras
  server.js                         HTTP, cookie, origem e corpo do webhook
  public/index.html                 catálogo e região de estado do pedido
  public/style.css                  apresentação responsiva e foco visível
  public/app.js                     api, refresh, criação e redirecionamento
  test/checkout.test.js              regras e assinatura com dados sintéticos
  test/http.test.js                  servidor real local e persistência
  docs/                             este relatório
  data/                             banco gerado, ignorado pelo Git
```

Em `core.js`, `validateKey` recusa chaves fora do prefixo de teste; `database` cria tabelas; `getOrder` aplica isolamento; `checkout` associa tentativa a pedido e sessão; `applyEvent` valida e aplica eventos. `Problem` transporta código HTTP e mensagem pública. Em `server.js`, `body` lê o corpo com limite e `send` serializa JSON. O callback HTTP escolhe as rotas. `public/app.js` usa `api` para requisições e `refresh` para atualizar o pedido. Os testes injetam um cliente fake; essa substituição existe apenas nos testes, nunca como modo de pagamento da interface.

## Arquitetura e modelo

```mermaid
sequenceDiagram
  participant U as Navegador
  participant A as API local
  participant DB as SQLite
  participant S as Stripe teste
  U->>A: POST /api/checkout (produto, tentativa)
  A->>DB: Criar ou recuperar pedido
  A->>S: Criar Checkout Session (chave idempotente)
  S-->>A: Identificador e URL de teste
  A->>DB: Vincular sessão
  A-->>U: URL hospedada
  U->>S: Abrir Checkout e usar dados de teste
  S->>A: POST /webhook assinado
  A->>DB: Atualizar estado e registrar evento
  U->>A: GET /api/orders/id
  A-->>U: Estado persistido
```

`orders` armazena UUID, hash do proprietário, tentativa, produto, valor em centavos, moeda, estado, sessão, URL e instante de criação. `(owner, request)` é único; `session` também. `events` registra ID único, tipo, pedido e instante de processamento. Um pedido pode ter muitos eventos; o evento só é registrado após validar o pedido. A restrição e a transação impedem repetir efeitos.

O cookie contém 32 bytes aleatórios, HttpOnly e SameSite=Strict; o banco guarda seu hash SHA-256. Não é autenticação de identidade civil nem conta com senha. As consultas precisam do hash correspondente; outro visitante recebe 404. A configuração é restrita a localhost HTTP; não é uma receita de implantação em produção. HTTPS, cookie Secure, recuperação de conta e controles operacionais seriam necessários em outro ambiente.

## Fluxo principal explicado

O catálogo é carregado por GET `/api/catalog`, que informa também se chave e segredo foram configurados. Ao clicar, `app.js` conserva um UUID de tentativa em sessionStorage. Envia produto e tentativa, sem aceitar preço informado pelo cliente. O servidor verifica Origin e cabeçalho `X-Demo-Request`, identifica o visitante e chama `checkout`.

`checkout` procura o produto no catálogo e insere o pedido com `INSERT OR IGNORE`. Uma nova tentativa recebe UUID de pedido; uma repetição recupera o mesmo registro. A API do Stripe recebe `price_data` em centavos, metadado `order_id`, `client_reference_id`, URLs fixas de retorno e chave idempotente derivada do pedido. Falha de rede deixa o pedido preservado, permitindo repetir com a mesma chave. Tentativa ainda sem URL com mais de 23 horas exige revisão, evitando reuso além da janela de idempotência assumida.

```js
{idempotencyKey: 'portfolio-order-' + order.id}
// Repetir uma tentativa não cria deliberadamente uma nova sessão.
```

Somente sessão `livemode === false`, prefixo `cs_test_` e URL hospedada esperada são aceitos. Se um webhook chegou antes da resposta da criação e vinculou a sessão sem URL, uma nova tentativa recupera a sessão pelo SDK. O navegador então redireciona. Ele nunca possui a chave secreta.

No webhook, `body` entrega os bytes originais a `stripe.webhooks.constructEvent`; interpretar/recriar JSON antes da assinatura alteraria os bytes. Depois da verificação, `applyEvent` recusa modo live, sessão incompatível, pedido desconhecido, valor/moeda ou referência divergentes. Em `BEGIN IMMEDIATE`, verifica duplicidade do evento, atualiza o estado e insere auditoria. O mesmo evento retorna sucesso sem duplicar efeito.

Estados: `pending`, `processing`, `paid`, `failed`, `expired`. Um completed ainda não pago significa processing; pagamento confirmado pode chegar depois. Paid é terminal. Um completed atrasado não apaga failed/expired, mas uma confirmação assinada de pagamento pode promover esses estados a paid. Falhas e expirações atrasadas não rebaixam paid. Nenhum parâmetro de retorno `?order=` confirma pagamento.

## Rotas e decisões

| Método/rota | Efeito |
|---|---|
| GET `/api/catalog` | Catálogo público e prontidão de configuração |
| POST `/api/checkout` | Criar/recuperar sessão de teste do visitante |
| GET `/api/orders/:id` | Consultar somente pedido do mesmo visitante |
| POST `/webhook` | Validar assinatura no corpo bruto e aplicar evento |
| GET `/`, `/app.js`, `/style.css` | Entregar interface local |

O webhook não exige Origin do navegador: sua autenticação é a assinatura. As outras mutações exigem origem e cabeçalho próprios. Host é verificado e o servidor escuta só loopback. Respostas não incluem chaves, dados de cartão ou erros internos do provedor. O corpo tem limite de 256 KB.

Reutilizamos Node e SQLite já existentes no portfólio. Checkout hospedado evita construir um formulário de cartão desnecessário; o SDK oficial evita implementar assinatura manualmente. Payment Links seriam mais simples para venda sem estado local, mas não demonstrariam a integração do pedido. Não usamos APIs legadas de Charges ou Tokens. Não habilitamos serviços pagos, conta ou cobrança real.

## Instalar e testar

`npm ci`, `npm test`, `npm start` na pasta. O README descreve `.env` local e encaminhamento com a CLI oficial. Não coloque segredos no código, Git ou relatórios. A variável `BASE_URL` precisa corresponder a localhost e `PORT`; `DB_PATH` seleciona a base. O SDK usa sua versão padrão de API fixada pelo lockfile; a versão foi conferida no pacote instalado, pois o texto da skill consultada mencionava uma versão anterior.

Quatro testes aprovados: (1) preço, tentativa, proprietário e evento repetido; (2) assinatura, modo live, divergências e ordem dos eventos; (3) falha remota simulada conserva chave e único pedido; (4) servidor HTTP real local valida assinatura, recusa outro visitante e origem ausente, confirma evento e conserva paid ao reabrir SQLite. Os valores/segredos desses testes são sintéticos e não acessam o Stripe remoto. O navegador mostrou catálogo de R$ 49,00, botão desativado e mensagem de credenciais ausentes. A captura visual foi inspecionada; arquivo exportado ainda pendente.

## Diagnóstico e limites

503 indica configuração ausente. 400 no webhook pode indicar segredo incorreto, corpo alterado ou evento divergente; compare a origem do segredo com a CLI/endpoint. 404 ao consultar pedido pode indicar perda do cookie ou visitante diferente. 409 em tentativa antiga exige revisar o pedido; não remova a proteção para forçar nova cobrança. 502 significa falha de integração; repetir preserva a tentativa. Consulte o Dashboard de teste somente quando houver acesso configurado.

Pendência concreta: faltam chave de teste e segredo de webhook autorizados/configurados, criação remota, uso de cartão fictício e entrega real do evento pelo Stripe. Código e testes locais não comprovam essa etapa. Sem reembolso, recorrência, estoque, reconciliação, histórico de todos os pedidos ou recuperação da identidade anônima. O serviço é fictício; não há entrega de produto ou pagamento real. Não implantado online.

## Estudo, exercícios e respostas

Leia catálogo e `database` → `getOrder` → `checkout` → `applyEvent` → rotas em `server.js` → interface → testes. Glossário: **webhook** é mensagem enviada pelo provedor; **assinatura** autentica corpo e instante; **idempotência** torna repetição sem efeito extra; **centavos** evitam arredondamento binário; **cookie HttpOnly** não pode ser lido por JavaScript da página; **estado terminal** não regride com eventos posteriores; **mock** é substituto controlado em teste.

Exercícios: (1) adicione um segundo serviço fictício; (2) mostre rótulos em português para estados; (3) simule valor de webhook incorreto; (4) teste a chegada do webhook antes de salvar a URL da sessão.

Orientações: (1) altere catálogo e seleção de produto, mantendo preço no servidor e chave de tentativa vinculada ao produto; (2) use um mapa de apresentação sem mudar os estados persistidos; (3) altere somente `amount_total` no evento sintético e espere rejeição sem evento gravado; (4) faça o stub chamar `applyEvent` antes de responder e confirme recuperação da sessão/URL na repetição. Nunca use chaves live para exercícios.

Perguntas: por que não confiar no retorno de sucesso? Por que existem duas idempotências, de tentativa e de evento? Como outro visitante é impedido de consultar? O que acontece após timeout? Que parte foi comprovada localmente e qual ainda depende do Stripe?

Fontes: [Checkout hospedado](https://docs.stripe.com/checkout/quickstart), [gerenciamento e assinatura de eventos](https://docs.stripe.com/events/manage-webhook-endpoints), [testes Stripe](https://docs.stripe.com/testing), [SDK oficial](https://github.com/stripe/stripe-node).
