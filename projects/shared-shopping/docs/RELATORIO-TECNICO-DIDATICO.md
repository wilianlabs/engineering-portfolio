# Em comum — relatório técnico e didático

Referência: `projects/shared-shopping`, versão 1.0.0, projeto 09. Roteiros de execução, dois clientes e Android no README.

## Problema e conceitos

Duas pessoas podem abrir a mesma quantidade de um item e editar ao mesmo tempo. Aceitar ambas sem verificar versão faz uma sobrescrever a outra silenciosamente. O projeto usa controle otimista: cada item tem uma versão e a atualização informa a versão que foi lida. Se ela mudou, o servidor rejeita a edição antiga.

Crie uma lista, compartilhe o código e adicione nome/quantidade. Marque o checkbox ao comprar. O contador resume itens marcados, revisão da lista e apelido da última mudança. Notificações são opcionais e dependem de permissão, suporte e página aberta.

Aprendizados: HTTP, SQLite, transação, idempotência, controle otimista, estado de formulário, consultas periódicas e permissões do navegador. Comparando com automação, a versão se parece com um contador de sequência: evita aceitar um comando elaborado sobre um estado que já mudou.

## Arquitetura e árvore comentada

```text
shared-shopping/
├── package.json             # versão/scripts, sem dependências
├── server.js                # fronteira HTTP, limites, origem e estáticos
├── domain.js                # autorização por código, SQL e versões
├── public/
│   ├── index.html           # criação, convite, itens e edição
│   ├── style.css            # layout, estados e foco
│   ├── app.js               # identidade local, polling e formulários
│   ├── notifications.js     # regra e adaptador de notificação
│   ├── sw.js                # cache público e clique no aviso
│   ├── manifest.json        # metadados da PWA
│   └── icon.svg             # ícone autoral
└── test/domain.test.js      # concorrência, isolamento e avisos
```

```mermaid
sequenceDiagram
  participant A as Pessoa A
  participant B as Pessoa B
  participant S as Servidor SQLite
  A->>S: Ler item versão 1
  B->>S: Ler item versão 1
  A->>S: Atualizar quantidade, versão esperada 1
  S-->>A: Confirmado, item versão 2
  B->>S: Atualizar quantidade, versão esperada 1
  S-->>B: 409, revisar versão atual
```

## Dados e funções

`lists(id,title,revision,last_actor,last_alias)` representa cada lista. `id` é SHA-256 do código aleatório de 32 bytes, nunca o código em claro. `items(list_id,id,body)` tem chave composta; o JSON contém `{id,name,quantity,checked,version}`. `operations(list_id,id,payload)` registra IDs já aplicados e conteúdo normalizado. Uma lista possui vários itens e várias operações.

`domain.js` define `Problem` (erro com status), `text` (valida texto), `key` (valida código e calcula hash), `database` (cria tabelas), `snapshot` (fotografia da lista) e `execute` (despacha ações). `execute` aceita `get`, `create`, `add`, `update`. Requisições mutáveis exigem UUID de operação e participante. Nome do participante até 40 caracteres, título até 80, item até 100 e quantidade até 40. Quantidade é texto livre para “2 kg” ou “1 pacote”, não um campo para cálculo financeiro.

O banco só é acessado no servidor. `BEGIN IMMEDIATE` serializa mutações; transação confirma item, revisão e operação juntos. Uma repetição com mesmo ID/conteúdo retorna estado atual sem incrementar versão; mesmo ID com conteúdo diferente recebe 409. `update` compara versão antiga e atual antes de gravar:

```js
if (old.version !== op.version)
  throw new Problem(409, 'Outra pessoa alterou este item…');
// Só após essa verificação o item recebe version + 1.
```

O trecho abrevia a mensagem para evidenciar a regra; a mensagem completa está em `domain.js`.

## Fluxo completo de edição

“Editar Arroz” chama `loadEditor(item)` e copia a versão junto com nome, quantidade e marcação. O polling continua atualizando a lista, mas não muda silenciosamente o formulário em edição. Ao salvar, `mutate` cria `opId`, inclui identidade/apelido e envia `POST /api/list`.

`server.js` verifica Host permitido, Origin igual ao Host, cabeçalho `X-Demo-Request: 1`, JSON de até 12 KB e Bearer. `execute` valida campos, busca a lista pelo hash e verifica versão em transação. Sucesso devolve fotografia; `accept` rejeita fotografia de revisão inferior à já vista e `render` recria itens com `textContent`, evitando interpretar nomes como HTML.

Se duas pessoas salvaram sobre a versão 1, apenas a primeira atualização passa. A outra recebe 409; `mutate` lê o estado atual, preserva texto digitado, desabilita salvar e explica o conflito. “Carregar versão atual” copia explicitamente os valores novos para revisar. Cancelar fecha o formulário. Uma marcação também usa versão, pois é alteração do item.

## API, sincronização e notificações

Uma rota de dados: `POST /api/list`, com Bearer do código e corpo `{action,...}`. `get` devolve título, revisão, último participante e itens; não grava operação. `create` exige título; `add` exige itemId/nome/quantidade; `update` exige também versão e booleano checked. Comandos mutáveis incluem `opId`, `actor`, `alias`. Status: 400 inválido, 401 código malformado, 403 origem/Host, 404 lista/item ausente, 409 conflito, 413 limite e 500 erro interno sem detalhes do banco.

Em `app.js`, `refresh` consulta a cada 3 s, no evento online e manualmente. `busy` impede sobreposição local. A origem `localhost` tem armazenamento separado de `127.0.0.1`, útil para demonstrar duas identidades sem abrir contas. `request` usa timeout de 10 s. `mutate` tenta uma segunda chamada com o mesmo payload quando há falha de transporte; resultado desconhecido após duas falhas exige atualização antes de novo comando manual. Criação da lista não tem retransmissão automática.

`shouldNotify(previous,next,actor)` exige fotografia anterior, revisão crescente e autor diferente. Assim, abrir uma lista já preenchida não dispara aviso. `notify` chama `registration.showNotification`; o adaptador pode ser simulado em teste sem conceder permissão. A UI pede permissão apenas no botão; autorização vale para avisos desta sessão da página. `sw.js` trata clique no aviso abrindo/focando o app. Não há Web Push nem servidor enviando avisos para aplicativo fechado.

## Acesso e decisões

O código da lista é uma chave de acesso compartilhada, não uma autenticação individual. O apelido pode ser escolhido livremente, não serve como auditoria de identidade. Quem recebe o código pode alterar todos os itens; não existe revogação por pessoa. Hash protege o segredo em claro no banco, mas não os dados de um banco copiado. Não compartilhar código por link público e não colocar dados sensíveis nesta demonstração.

Consideramos sincronização por serviço externo, WebSocket e banco remoto. Consultas periódicas/SQLite atendem ao pequeno volume demonstrativo, sem serviços pagos ou infraestrutura adicional. Um app nativo exigiria ferramenta de compilação/ambiente mais pesado; PWA reutiliza JavaScript e permite teste por USB no Android. Notificações push completas exigiriam HTTPS, inscrição por aparelho, chaves/servidor e tratamento do ciclo de entrega; isso não foi apresentado como implementado.

## Verificação e diagnóstico

Node 24.18.0, `npm start`, `npm test`. `PORT` e `DB_PATH` opcionais; defaults no README. Dois testes passaram em 04/12/2026. Primeiro: lista por código, repetição sem duplicata, versão incrementada, conflito rejeitado sem alterar dados/revisão, ID reutilizado rejeitado. Segundo: regra de relevância e chamada do adaptador de notificação com serviço simulado.

Na interface, clientes independentes `localhost`/`127.0.0.1` compartilharam a lista. Pessoa A mudou Arroz de 1 kg para 2 kg; Pessoa B tentou 3 kg na versão antiga e recebeu 409 mantendo rascunho. Após carregar versão atual, salvou 3 kg e marcou; ambos mostraram revisão 5, item versão 4 e marcação confirmada. Isso valida dois clientes no mesmo computador, não dois aparelhos físicos. Notificação real e Android ainda pendentes.

Para “lista não encontrada”, conferir código e se ambos apontam ao mesmo servidor/banco. Para código inválido, copiar pelo botão Mostrar código, sem espaços. Para falha de transporte, confirme processo/porta e atualize antes de repetir um comando incerto. Para ausência de aviso, confira suporte, permissão, botão ativado na sessão, outra identidade e página aberta. Permissão negada não impede usar a lista.

Limites: sem escrita offline, remoção de itens/listas, recuperação de código, backup, identidade verificada ou hospedagem. Cache serve interface, não fotografia dos itens. Consultas podem ser suspensas pelo sistema. Revisões intermediárias podem ser agrupadas e o último autor não representa todo histórico. Operações no banco crescem sem compactação. Essas escolhas mantêm o escopo de portfólio explícito.

## Ordem de leitura e glossário

Leia `domain.js` e testes → `server.js` → HTML/`app.js` → `notifications.js`/`sw.js` → CSS/manifest.

- Controle otimista: conferir versão ao salvar, em vez de bloquear enquanto alguém digita.
- CAS: comparar estado/versão esperado antes de substituir.
- Polling: consultar periodicamente em busca de mudanças.
- Capability/code: segredo cuja posse concede acesso.
- Idempotência: repetição identificada não repete efeito.
- Revisão: número de mudanças confirmadas na lista.
- Push: entrega iniciada pelo servidor; não implementada nesta versão.

## Exercícios

1. Acrescente filtro de itens pendentes sem alterar o banco.
2. Teste duas alterações simultâneas em itens diferentes.
3. Desenhe um histórico das últimas mudanças por revisão.
4. Proponha revogação de um único participante.

## Orientações de solução

1. Filtre `snapshot.items` somente em `render`; mantenha total/pendentes com legenda clara.
2. Cada item tem sua versão; atualizações independentes devem passar embora a revisão geral cresça.
3. Exige tabela de eventos com revisão, tipo e item; a última fotografia não reconstrói alterações intermediárias. Defina retenção antes de guardar indefinidamente.
4. Um código único não distingue titulares. É necessário modelo de membros/credenciais individuais e checagem por operação; remover um apelido da tela não revoga acesso.

## Perguntas de compreensão

Por que revisão da lista e versão do item são diferentes? O que ocorre se a resposta se perder depois do commit? Por que o formulário conserva sua versão enquanto o polling atualiza a lista? Qual a diferença entre esta notificação e Web Push com o app fechado?

Fontes: [Node SQLite](https://nodejs.org/api/sqlite.html), [showNotification](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification), [Geolocalização e contexto seguro](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts), [ADB](https://developer.android.com/tools/adb).
