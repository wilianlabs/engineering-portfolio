# Mensagens em segundo plano — projeto 02

Referência: Entre Folhas **2.0.0**, 04/12/2026; código e relatório no mesmo commit. Este módulo é executável pelo worker separado, utilizando o banco da aplicação. Não precisa de serviço externo ou Redis. Sua entrega é uma caixa de demonstração local, não uma integração SMTP validada.

## Uso e aprendizado

Inicie `npm start`, crie uma conta fictícia em `/pousada/agenda` e abra `/pousada/mensagens`. Entre nesta última com a senha administrativa do terminal. A tarefa aparece como pending. Em outro terminal da mesma pasta execute `npm run worker`. Clique em Atualizar: a tarefa passa a sent e a mensagem aparece na caixa local. `node worker.js --once` executa no máximo uma tarefa e termina.

O exemplo ensina produtor/consumidor, fila persistente, transação, idempotência, lease, retentativa e tratamento de falhas. Na automação industrial, seria como registrar uma ordem numa memória durável antes de acionar o equipamento: a tela de comando não precisa ficar aguardando a ação física, mas deve conseguir informar em que estado ela está.

## Arquitetura e arquivos

```text
customer.js             produtor: cadastro/agenda e enqueue na mesma transação
jobs.js                 installQueue, enqueue, createWorker
worker.js               executável: banco, ciclo de 1 s, --once, encerramento
store.js                openStore e transaction; reuso do SQLite existente
public/mail.html        painel administrativo local
public/assets/mail.js   login e GET /api/admin/mail; renderização escapada
test/customer.test.js   falhas, deduplicação, lease e persistência
data/reservas.sqlite    estado privado; nunca versionado
```

`mail_jobs` armazena id, chave única de evento, destinatário, assunto/corpo, estado, tentativas, disponibilidade, lease/token e erro. `demo_mailbox` referencia job_id como chave primária. A unicidade impede duas entradas locais para a mesma tarefa. Não existe consumidor remoto. O GET administrativo mostra as cem tarefas e entregas mais recentes; contas de clientes recebem 401 nessa rota.

```mermaid
flowchart LR
  A[Cadastro ou alteração de visita] --> B[Transação: negócio e outbox]
  B --> C[Resposta HTTP]
  B --> D[Fila SQLite]
  D --> E[Worker: claim]
  E --> F[Caixa local e status sent na mesma transação]
  E --> G[Falha: backoff ou failed]
```

## Funções e fluxo completo

`installQueue` cria esquema e índice de seleção. `enqueue` usa event_key única: welcome:cliente ou visit:agendamento:versão. Repetir o mesmo evento não cria outra tarefa. É chamado dentro da transação de cadastro/agenda: se o negócio falha, a mensagem também não existe.

`createWorker` recebe o store e um relógio injetável. `claim` inicia uma transação, recupera leases expiradas, escolhe uma tarefa disponível, aumenta attempts e grava token aleatório com vencimento de 30 segundos. Outro worker não consegue reivindicar essa mesma tarefa enquanto a lease está vigente. Três tentativas são o limite, inclusive quando o processo morre durante o processamento.

`complete` confere estado, token e prazo, grava em demo_mailbox e marca sent na mesma transação. Um consumidor antigo, cujo prazo já expirou, não consegue finalizar a tarefa recuperada por outro consumidor. `reject` registra erro, limpa lease e calcula próxima disponibilidade em `1000 * 2 ** attempts` ms: após a primeira falha espera 2 s; após a segunda, 4 s; terceira vira failed. Não há reenvio manual automático de failed.

`runOnce` junta claim e complete/reject. `worker.js` chama uma vez ou a cada segundo. O HTTP nunca chama runOnce. A mensagem pode ficar pendente enquanto o worker estiver parado, sem bloquear o cadastro.

```js
// jobs.js: chave única do evento transforma repetição em operação sem nova inserção.
INSERT INTO mail_jobs(event_key,recipient,subject,message,available_at,created_at)
VALUES(?,?,?,?,?,?) ON CONFLICT(event_key) DO NOTHING
```

## Instalação, testes e diagnóstico

Node 24.18 da linha 24; nenhuma dependência adicional. `npm test` executa testes junto da agenda. `DB_PATH` precisa ser igual nos dois processos. Para falhar de propósito no PowerShell: `$env:MAIL_SIMULATE_FAILURE='1'`, depois `npm run worker`. Remova a variável com `Remove-Item Env:MAIL_SIMULATE_FAILURE` para voltar ao comportamento normal. Isso só afeta tarefas ainda processáveis; failed continua no histórico.

Se nada aparecer, confira banco e caminho absoluto; rodar em outra pasta com um DB_PATH relativo pode apontar para outro arquivo. pending futuro aguarda backoff. running com worker encerrado volta após a lease; na terceira tentativa expirada vira failed. Não apague erros apenas para mostrar tela limpa: eles são evidência do comportamento.

Testes de 04/12/2026 aprovados: evento duplicado gera uma tarefa; segundo claim não rouba lease; consumidor antigo não conclui; entrega repetida não duplica mailbox; três falhas e três interrupções limitam tentativas; fechar/reabrir SQLite preserva tarefa. No teste HTTP, a caixa fica vazia após cadastro até que um worker rode. Em execução separada, `node worker.js --once` entregou as duas primeiras mensagens fictícias e imprimiu estado sent.

## Alternativas e limitações

Escolhemos SQLite em vez de Redis/RabbitMQ pela escala local e pela transação atômica com o produtor. setTimeout dentro da requisição não serviria: ao encerrar o processo, a tarefa desapareceria. Um arquivo solto de e-mail permitiria janela entre gravação do arquivo e atualização de status; a caixa no mesmo banco demonstra entrega local idempotente de forma mais clara.

A garantia local não é promessa de “exactly once” em SMTP. Com provedor externo, pode haver falha depois de enviar e antes de registrar sent. Para evoluir: implementar adaptador com timeout menor que lease, usar chave idempotente se o provedor suportar, guardar identificador externo, verificar destinatários de teste, configurar credenciais por ambiente e testar webhooks/estado ambíguo. Nenhum provedor real está configurado/autorizado nesta entrega, portanto não há instrução de envio de mensagens reais.

## Leitura, glossário e exercícios

Leia enqueue → claim → complete → reject → runOnce → worker.js → testes. **Produtor** cria trabalho; **consumidor** executa; **outbox** acompanha transação de negócio; **lease** é posse temporária; **fencing token** identifica a posse atual; **backoff** adia nova tentativa; **idempotência** evita efeito extra da mesma operação repetida.

1. Alterar limite de tentativas de três para cinco de maneira consistente.
2. Incluir página de detalhes de uma tarefa sem expor a clientes.
3. Testar queda depois de claim e recuperação por um segundo worker.
4. Adicionar um adaptador fictício lento e discutir renovação da lease.

### Orientação das soluções

1. Extrair uma constante e revisar recuperação de lease, seleção e reject; testar última tentativa.
2. Proteger rota com a sessão administrativa existente; usar consulta parametrizada e escapar texto.
3. Usar relógio injetado: claim, avançar além do prazo, reivindicar novamente; complete do primeiro deve retornar false.
4. Lease não pode expirar durante processamento válido; renovação deve checar o mesmo token. Não aumentar prazo indefinidamente sem detecção de travamento.

Perguntas de revisão: por que enqueue e cadastro precisam da mesma transação? O que acontece se fechar o terminal? Por que uma chave de evento não pode ser a hora atual? Em que ponto um provedor externo enfraquece a garantia de entrega única?

Fontes: [SQLite transactions](https://www.sqlite.org/lang_transaction.html), [Node SQLite](https://nodejs.org/api/sqlite.html). A atomicidade demonstrada depende de usar o mesmo banco e transações curtas.
