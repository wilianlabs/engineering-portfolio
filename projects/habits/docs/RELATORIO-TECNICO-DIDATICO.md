# Ritmo — relatório técnico e didático

Referência: `projects/habits`, versão 1.0.0. Projeto demonstrativo 07. O README contém os comandos de execução e roteiro Android.

## Problema, uso e conceitos

Uma conexão interrompida não deve apagar uma marcação de hábito. A tela grava primeiro no dispositivo e posteriormente transmite operações ao servidor. Cadastre um nome, selecione o dia e marque a realização; o contador mostra progresso no dia e pendências. O histórico lista até sete datas recentes e a quantidade total registrada.

Conceitos: estado imutável, validação, persistência, protocolo de confirmação, transação e conflitos. Para quem conhece automação, a fila é semelhante a comandos aguardando confirmação de um controlador; reenviar um comando não pode executar o efeito duas vezes.

## Arquivos e arquitetura

```text
habits/
├── package.json          # comandos e versão; sem dependências
├── server.js             # HTTP, origem, limites e arquivos permitidos
├── domain.js             # SQLite, autorização por código e transação
├── public/
│   ├── index.html        # formulários, lista e estados acessíveis
│   ├── style.css         # apresentação responsiva
│   ├── app.js            # DOM, armazenamento e sincronização
│   ├── model.js          # regras puras compartilhadas com servidor
│   ├── sw.js             # cache somente do aplicativo público
│   ├── manifest.json     # nome, escopo e ícone da PWA
│   └── icon.svg          # ícone autoral
└── test/sync.test.js     # testes de convergência e atomicidade
```

```mermaid
sequenceDiagram
  participant U as Interface
  participant L as localStorage
  participant S as HTTP + SQLite
  U->>L: Salva estado e operação com UUID
  U->>S: POST /api/sync (até 100 operações)
  S->>S: Valida, deduplica e aplica em transação
  S-->>U: Fotografia dos hábitos + IDs confirmados
  U->>L: Reaplica operações ainda pendentes e salva
```

## Modelo e funções

`model.js` define `validate`, `apply`, `enqueue`, `reconcile` e `load`. `validate` aceita somente UUIDs, quatro tipos de operação, nomes de 1–80 caracteres e dias reais no calendário. `apply` clona os hábitos antes de alterar; cada hábito tem `id`, `name`, `days` (mapa de datas verdadeiras) e `deleted`. Remover uma marca apaga aquela chave de `days`. `enqueue` limita a fila a 200 e adiciona a operação validada.

`reconcile(state, snapshot, ack)` retira apenas os IDs confirmados e reaplica a fila remanescente sobre a fotografia recebida. Assim, uma ação realizada enquanto a requisição estava em trânsito continua representada. `load` valida a estrutura básica do armazenamento; é defesa contra corrupção, não uma migração completa de versões.

`domain.js`: `owner` valida o código hexadecimal de 32 bytes e calcula SHA-256; `database` cria tabelas; `sync` abre `BEGIN IMMEDIATE`, procura operações já registradas, aplica novas mudanças e confirma tudo junto. Reutilizar um ID com conteúdo diferente rejeita e reverte o lote.

Tabelas: `habits(owner,id,body)` com chave composta, e `operations(owner,id,payload)` também com chave composta. `owner` isola espaços; `body` contém JSON do hábito, `payload` guarda a operação normalizada para verificar repetições. Não há relação com pessoa identificada, senha ou e-mail.

## Uma marcação do começo ao fim

O checkbox chama `change('mark', habit.id, {date,value})` em `app.js`. `change` cria UUID, chama `enqueue` e `persist`, que usa `localStorage.setItem` antes de atribuir o novo estado. `render` atualiza a tela e `synchronize` tenta enviar o lote. Se a rede falhar, o catch informa a falha e mantém a fila.

No servidor, `POST /api/sync` exige origem igual ao Host, cabeçalho `X-Demo-Request: 1`, Bearer válido e corpo de até 150 KB. `sync` aplica as operações em uma transação SQLite e devolve `{habits,ack}`. O cliente só retira o que foi confirmado:

```js
const queue = state.queue.filter(op => !ack.includes(op.opId));
// Novos cliques durante a requisição continuam na fila e na tela.
return {habits: queue.reduce(apply, snapshot), queue};
```

Lotes seguintes são enviados enquanto houver pendências. `busy` evita concorrência dentro da mesma página; o timeout de 10 segundos não perde comandos. O evento `online` é uma tentativa adicional, não prova de acesso ao servidor.

## Conflito, acesso e escolhas

No mesmo dia/campo vence a ordem de recebimento pelo servidor, sem confiar em relógios de aparelhos. Dias distintos não se sobrescrevem. Exclusão é um tombstone permanente: não ressuscita com edição atrasada. Operações anteriores à criação de um hábito desconhecido são ignoradas; clientes normais preservam a ordem create/mark. Dois clientes alterando o mesmo dia podem perder a intenção anterior por essa política explícita.

O código aleatório funciona como uma chave física: compartilhar autoriza todo o espaço. Usar hash no banco não transforma o sistema em login com recuperação. HTTP local é suficiente para demonstração; implantação pública exigiria HTTPS, limitação de requisições, política de retenção, recuperação e gestão de acesso. Não publicar o código nem bancos locais.

Foram considerados app nativo, serviço de sincronização e biblioteca externa. PWA e SQLite aproveitam JavaScript/Node já usados, rodam sem GPU ou mensalidade e tornam o protocolo estudável. `sw.js` guarda apenas HTML/JS/CSS/manifest/ícone; não intercepta o POST. Cache do aplicativo e fila de dados têm responsabilidades diferentes.

## Execução, diagnóstico e evidência

`npm start` usa Node 24; `npm test` executa dois testes. `PORT` e `DB_PATH` são opcionais, sem `.env` obrigatório. Abra uma vez online para instalar o cache. Para erro de porta, encerre o processo anterior ou use outra porta (ela cria outra origem e outro armazenamento). Para fila parada, desmarque pausa, confirme servidor e código e use sincronização manual. Para armazenamento inválido, preserve os dados antes de corrigir; não apagar às cegas. Sem código, não há recuperação automática do espaço.

Observado em 04/12/2026: testes passaram em isolamento/repetição/conflito/tombstone e alteração em trânsito/rollback. No navegador, foram criados “Ler por vinte minutos” e “Revisar um circuito”; o primeiro foi marcado. Com processo desligado, a página abriu pelo cache e preservou três operações. Após reinício, o servidor confirmou todas, contador ficou `1/2` e fila `0`. Não houve teste físico Android ou sincronização entre dois aparelhos. Não há garantia de funcionamento fechado/em segundo plano, de armazenamento ilimitado ou de backup. Registro de operações cresce sem compactação.

## Ordem de estudo e glossário

Leia `model.js` → `test/sync.test.js` → `domain.js` → `server.js` → `app.js` → `sw.js`/manifest → HTML/CSS. Execute um teste antes de mudar a regra.

- UUID: identificador de operação ou hábito.
- Idempotência: repetir a mesma operação mantém o mesmo efeito.
- Ack: confirmação de recebimento durável.
- Snapshot: fotografia do estado no momento da resposta.
- Tombstone: marca de exclusão que evita retorno de registro antigo.
- Transação: conjunto que confirma inteiro ou é revertido.
- Service worker: componente do navegador que pode servir arquivos do cache.

## Exercícios

1. Exiba o total de hábitos com alguma realização na última semana.
2. Acrescente teste com duas renomeações recebidas em ordem inversa.
3. Faça o botão de sincronização apresentar estado “enviando”.
4. Projete uma recuperação de espaço sem expor o código atual.

## Orientações de solução

1. Calcule sete datas locais e use `some` sobre as chaves de `days`; não confunda total de dias com sequência consecutiva.
2. Envie UUIDs distintos e verifique que o último recebimento vence, independentemente do relógio do cliente.
3. Atualize o DOM em `try/finally` de `synchronize`; preserve a possibilidade de criar ações durante a resposta, pois `reconcile` foi projetado para isso.
4. É uma mudança de autenticação: exige identidade verificável e revogação; um botão que apenas mostra outro código não recupera acesso com segurança.

## Perguntas para explicar o projeto

Por que a fila e o hábito são gravados juntos no mesmo valor local? O que acontece se o servidor confirmar e a resposta se perder? Por que não substituir todo o estado local pelo remoto? O que o código de espaço permite e o que ele não protege?

Fontes: [Service workers](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API/Using_Service_Workers), [Node SQLite](https://nodejs.org/api/sqlite.html), [ADB](https://developer.android.com/tools/adb).
