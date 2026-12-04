# Entre Folhas — agenda autenticada (projeto 01)

Versão de referência: `pousada-entre-folhas` **2.0.0**, ampliação de 04/12/2026. Este relatório acompanha o código no mesmo commit; consulte o histórico Git para identificar o SHA da revisão lida. [Fila, projeto 02](02-FILA-DE-EMAILS.md) · [Site, projeto 06](06-SITE-E-FORMULARIO.md).

## Problema, uso e conceitos

Uma pousada fictícia precisa organizar visitas guiadas sem aceitar dois grupos no mesmo intervalo. O visitante cria uma conta, entra, agenda, altera ou cancela sua própria visita. A agenda usa horários; a hospedagem original continua usando noites e quartos. Esses dois calendários são independentes e isso é explícito na tela.

Abra `/pousada/agenda`, cadastre um nome fictício, e-mail como `visita@example.invalid` e senha de 12 a 128 caracteres. Escolha início/fim futuros com duração até três horas. A interface usa o fuso do dispositivo; transmite UTC. Alterar uma visita preserva seu identificador e incrementa a versão. Cancelar preserva o histórico e libera o intervalo.

Aprendizado: HTTP, validação no servidor, derivação de senhas, sessão/cookie, autorização por proprietário, índices, transações e concorrência otimista. Para quem trabalha com automação, a API se parece com uma interface de comandos: aceitar o formato elétrico do sinal não basta; o controlador ainda verifica se a transição de estado é permitida.

## Arquitetura e pastas

```text
projects/booking/
  server.js              HTTP, proteção de origem, administração, reservas e arquivos públicos
  store.js               SQLite, esquema original, transaction e conflict de hospedagem
  domain.js              quartos, preços e validação de intervalos por noites
  customer.js            contas, sessões e agenda por horário
  jobs.js                outbox, leases e entrega na caixa local
  worker.js              processo separado para consumir a fila
  public/agenda.html     formulários e regiões semânticas da agenda
  public/assets/agenda.js estado da interface e chamadas autenticadas
  public/assets/agenda.css layout responsivo reutilizando cores e tipografia
  public/assets/common.js api, message, escapeHTML e formatação compartilhada
  public/index.html      site da pousada e formulário original
  public/admin.html      administração da hospedagem
  public/mail.html       visualização administrativa da fila e caixa local
  public/assets/mail.js  login de administrador e leitura da fila
  react/                 interface alternativa React para reservas
  build.mjs              empacota a interface React com esbuild
  measure.mjs            mede respostas HTTP locais; não mede renderização
  test/customer.test.js  horários, isolamento, concorrência, sessões e fila
  test/flow.test.js       regressão de hospedagem/administração/persistência
  test/react-api.test.js contrato do cliente React contra API real
  docs/                  relatórios, contrato HTTP e medição
  data/                  SQLite local, ignorado pelo Git
```

`server.js/createApp` abre o banco, monta `customerRoutes` e aplica o mesmo controle de origem a toda mutação. O handler da agenda retorna `true` quando respondeu; as rotas antigas continuam no servidor. `store.js/transaction` usa `BEGIN IMMEDIATE`, chama uma função síncrona e confirma ou desfaz. Nunca coloque `await` dentro dessa função: a transação deve terminar antes de liberar o fluxo JavaScript.

## Modelo e permissões

```mermaid
erDiagram
  customers ||--o{ customer_sessions : possui
  customers ||--o{ appointments : agenda
  mail_jobs ||--o| demo_mailbox : entrega
```

`customers`: id aleatório, nome, e-mail único normalizado, salt e hash. `customer_sessions`: hash do token, customer_id e expiração. `appointments`: id, proprietário, início/fim como milissegundos UTC, status scheduled/cancelled e versão inteira. As tabelas antigas reservations/blocks continuam presentes.

A senha é derivada por `scrypt` assíncrono, com salt independente por conta; texto puro não é gravado. O token de sessão tem 24 bytes aleatórios, mas só seu SHA-256 fica no banco. Cookie `customer` usa HttpOnly, SameSite=Strict e validade de quatro horas; `Secure` depende de HTTPS/configuração. Logout apaga o hash no servidor e expira o cookie. A sessão administrativa antiga usa outro cookie e não concede acesso à agenda de clientes.

Autenticação responde “quem é”; autorização responde “pode acessar este registro?”. Cada leitura/edição/cancelamento inclui `customer_id` na consulta. IDs alheios recebem 404. A lista retorna somente registros do titular. SQL usa parâmetros. O cabeçalho obrigatório `X-Requested-With: pousada` e conferência de Origin/Host dificultam envio cruzado. Não há CORS liberado.

## Operação completa: salvar uma visita

1. `agenda.js` intercepta submit, lê FormData e converte horários locais para ISO UTC.
2. `common.js/api` envia JSON com o cabeçalho exigido e cookie same-origin.
3. `server.js` verifica origem e encaminha para `customerRoutes`.
4. `session` procura o hash do token e sua expiração. Sem sessão: 401.
5. `visitPeriod` aceita UTC explícito, minutos inteiros, data real, futuro e duração até três horas.
6. `transaction` trava a escrita. A consulta de conflito usa `starts_at < novoFim AND ends_at > novoInicio`; horários adjacentes são permitidos.
7. Agenda e tarefa de mensagem são inseridas na mesma transação. Se houver erro, ambas são desfeitas.
8. A API responde 201 sem executar o worker. A interface limpa o formulário, atualiza a lista e anuncia sucesso.

```js
// customer.js: o proprietário vem da sessão, nunca do corpo enviado pelo cliente.
db.prepare('SELECT * FROM appointments WHERE id=? AND customer_id=?')
  .get(match[1], user.id);
```

No PATCH/DELETE o corpo precisa conter `version`. Uma segunda aba com versão antiga recebe 409, preservando a alteração mais recente. Não existe “última gravação vence” silenciosa. Visitas canceladas não podem ser reativadas pelo cliente; faça novo agendamento.

## Rotas, instalação e investigação

Contrato completo e exemplos: [API.md](API.md). Na pasta do projeto: `npm ci`, `npm run build`, `npm test`, `npm start`. Backend/agenda/fila usam apenas Node 24.18 da linha 24 e SQLite nativo; npm é necessário para a interface React. Em outro terminal, `npm run worker`. Banco padrão: `data/reservas.sqlite`.

`DB_PATH` permite escolher um banco; servidor e worker precisam apontar para o mesmo arquivo. `.env.example` mostra configuração, mas Node não carrega `.env` sozinho: use `node --env-file=.env server.js` e o equivalente para worker. Em loopback mantenha COOKIE_SECURE desligado. Sob HTTPS configure origem e cookie seguro. A senha administrativa temporária aparece no terminal e não deve ser publicada.

Erros comuns: 401 → entrar novamente; 403 → conferir Host/Origin/cabeçalho; 409 → atualizar a lista e revisar horário/versão; 400 → conferir UTC, duração e senha; SQLite busy → procurar transação longa ou outro programa segurando escrita. Pare os processos antes de copiar um banco para backup, ou use mecanismo de backup SQLite; copiar só o arquivo principal com WAL ativo pode perder dados recentes.

## Decisões e limites

Reutilizar Entre Folhas manteve identidade e domínio. SQLite evita servidor adicional; transações são suficientes para esta demonstração local, sem alegar escala distribuída. Sessões persistentes foram escolhidas em vez de JWT para permitir revogação direta. Hash assíncrono evita bloquear o event loop durante a derivação. Não adicionamos ORM porque consultas pequenas e explícitas favorecem o estudo.

Não há recuperação/verificação de e-mail, MFA, confirmação comercial, política de feriados/expediente, vínculo entre visita e estadia, proteção distribuída contra abuso, exclusão de conta ou retenção automática. A fila não envia à internet. A versão Cloudflare do projeto original não foi atualizada por esta entrega. Use apenas dados fictícios; não é uma aplicação aprovada para produção.

## Evidências de verificação

Node 24.18.0, Windows, 04/12/2026: sete testes de topo aprovados com várias asserções. `customer.test.js` verifica acesso indevido de outro usuário por GET/PATCH/DELETE, concorrência resultando em um 201 e um 409, adjacência, versão antiga, cancelamento, persistência após reinício e revogação no logout. As duas suítes antigas passaram sem mudança de comportamento esperado.

Navegador: cadastro fictício, login automático, criação e edição de visita verificados. Em viewport de 390 px, a grade passou a uma coluna, formulário com 339 px e sem transbordamento horizontal observado. Isso é emulação de largura; não é teste em aparelho Android real. Cancelamento e logout foram verificados pelos testes HTTP; não alegar clique manual para passos não executados.

## Roteiro de estudo e glossário

Leia `domain.js` → `store.js` → `customer.js/visitPeriod` → `customerRoutes` → `common.js/api` → `agenda.js` → `customer.test.js`. Execute um teste, altere uma condição e observe sua falha antes de restaurar.

- **UTC:** referência temporal comum; a apresentação pode usar outro fuso.
- **Hash/salt:** derivação não reversível e valor único que diferencia senhas iguais.
- **Cookie HttpOnly:** token enviado pelo navegador, inacessível ao JavaScript da página.
- **Transação:** conjunto de gravações que confirma inteiro ou desfaz inteiro.
- **Concorrência otimista:** versão esperada detecta uma edição feita por outro cliente.
- **Outbox:** registro de mensagem gravado junto da operação de negócio.

## Exercícios

1. Limitar visitas a 30–120 minutos e atualizar mensagens/testes.
2. Adicionar recurso “jardim” ou “oficina”, permitindo horários iguais em recursos distintos.
3. Mostrar o fuso de Curitiba em vez de usar o fuso do dispositivo, mantendo UTC na API.
4. Criar teste de duas edições simultâneas com a mesma versão.

### Orientação de solução

1. Alterar `visitPeriod`, não apenas HTML; testar limites inclusivos e minutos abaixo/acima.
2. Adicionar coluna validada, incluí-la no predicado de conflito e índices; migrar dados existentes com valor padrão. Não confiar em recurso arbitrário enviado pelo navegador.
3. Usar `Intl.DateTimeFormat` com America/Sao_Paulo para exibir; entrada em datetime-local exige conversão explícita, considerando regras de fuso, não somente concatenar `Z`.
4. Fazer duas requisições PATCH em Promise.all; uma deve retornar 200 e a outra 409. Conferir a versão e o intervalo finais.

Você consegue explicar por que uma consulta de disponibilidade antes da transação é insuficiente? Por que um identificador aleatório não substitui autorização? Por que logout precisa invalidar o servidor? Qual garantia o worker local oferece que um provedor externo não oferece automaticamente?

Fontes consultadas: [Node crypto/scrypt](https://nodejs.org/docs/latest-v24.x/api/crypto.html), [Node SQLite](https://nodejs.org/api/sqlite.html), [MDN Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie). A documentação corrente pode descrever versões posteriores; os comandos acima foram executados no Node 24.18.
