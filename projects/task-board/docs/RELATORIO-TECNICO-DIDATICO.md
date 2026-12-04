# Passo a passo — relatório técnico e didático

Versão **1.0.0**, 04/12/2026. O relatório acompanha os arquivos do mesmo commit. Projeto 04: quadro pessoal, sem conta, servidor de dados ou sincronização entre aparelhos.

## Problema, conceitos e uso

O quadro transforma uma lista dispersa em etapas visíveis: A fazer, Em andamento e Concluído. Abra http://localhost:3004, carregue exemplos fictícios ou crie sua primeira tarefa. Título é obrigatório; descrição é opcional. Mova arrastando ou pelo seletor “Mover para”. O seletor nativo oferece operação com teclado e toque. A alternativa é necessária porque arrastar pode ser difícil ou indisponível em alguns dispositivos.

Conceitos trabalhados: estado de interface, funções puras, eventos DOM, composição de elementos, persistência local, serialização JSON, validação de dados e acessibilidade. Pense nas colunas como estados de uma máquina: a operação de movimentar altera um campo, enquanto a interface projeta esse estado em regiões visuais.

## Arquitetura e árvore comentada

```text
projects/task-board/
  package.json                   versão e scripts; sem dependências
  server.js                      servidor HTTP local, lista de arquivos permitidos
  public/index.html              estrutura, diálogo, toolbar e região de status
  public/style.css               cores, cartões, foco e layout responsivo
  public/model.js                regras puras, validação, decode e persist
  public/app.js                  eventos, render, formulário e integração com Storage
  public/sample.json             três tarefas fictícias
  test/model.test.js             comportamentos e riscos da persistência
  docs/RELATORIO-TECNICO-DIDATICO.md este documento
```

O servidor entrega somente arquivos estáticos. As tarefas não passam por ele. `model.js` pode ser importado pelo navegador e pelo Node, permitindo testar regras sem simular uma página. `app.js` conecta as funções às ações do usuário. CSS e scripts são locais, sem CDN ou fonte remota.

## Modelo de dados e responsabilidade das funções

Persistência na chave `wilian-task-board-v1`: objeto `{version:1,tasks:[...]}`. Cada tarefa tem `id`, `title`, `description` e `stage`. stage pertence a todo/doing/done; título tem 1–140 caracteres e descrição até 1.000. Não há usuário, projeto pai ou relacionamentos adicionais. IDs novos vêm de `crypto.randomUUID`; exemplos têm IDs fixos conhecidos.

`validate` verifica e normaliza uma tarefa. `decode` interpreta JSON, exige versão conhecida, até 500 itens e IDs únicos. Um arquivo inválido lança erro: não é silenciosamente tratado como lista vazia. `transition` recebe tarefas e uma ação add/edit/remove/move e devolve nova lista, sem mudar a entrada. Remove exige ID existente. Edit altera texto, mantendo coluna. Move altera coluna, preservando texto.

`persist` valida novamente a serialização e chama storage.setItem. Pode lançar por quota, política do navegador ou formato. `apply` somente atualiza tasks e renderiza depois que persist termina sem erro. Assim, uma falha de gravação não é anunciada como sucesso.

`render` reconstrói colunas e cartões. `node` cria elementos e atribui textContent; texto de tarefa não é inserido como HTML. `openEditor` preenche o diálogo; eventos submit chamam apply. `safely` transforma exceções de ações em mensagens de erro. `announce` usa regiões status/alert. A interface devolve foco a um controle útil após ações.

## Fluxo completo: mover pelo seletor

```mermaid
sequenceDiagram
  participant U as Usuário
  participant A as app.js
  participant M as model.js
  participant S as localStorage
  U->>A: Escolhe Em andamento
  A->>M: transition(tasks, move)
  M-->>A: Nova lista validada
  A->>M: persist(storage, lista)
  M->>S: setItem(JSON)
  S-->>A: Concluído ou erro
  A->>A: Atualiza estado e renderiza somente após sucesso
  A-->>U: Mensagem e foco no seletor
```

O arrasto chega à mesma operação: dragstart grava apenas o ID em dataTransfer; dragover habilita o destino; drop lê o ID e chama transition com a coluna. IDs desconhecidos são rejeitados. Reordenar cartões dentro da mesma coluna não faz parte desta versão.

```js
// app.js: não anunciar mudança persistida antes de gravar.
const next = transition(tasks, action);
persist(localStorage, next);
tasks = next;
render();
```

## HTTP, acesso e tratamento de erros

GET/HEAD `/`, `/index.html`, `/style.css`, `/app.js`, `/model.js`, `/sample.json`. Nenhuma rota de mutação ou autenticação existe. O servidor escuta 127.0.0.1 e rejeita Host estranho; uma lista explícita evita servir código, configurações e arquivos arbitrários. Content-Security-Policy usa apenas a própria origem. Não existem integrações externas nem credenciais.

Se a leitura inicial falha, blocked impede criar/carregar exemplo e o valor original fica intacto. Não há botão que apague automaticamente esse conteúdo. A exportação atual representa somente o estado carregado; para recuperar dados corrompidos, copie manualmente o valor original antes de corrigir o formato. Se a gravação falhar, a mudança fica sem salvar e a mensagem informa o erro. Evite modo privado para dados que deseja manter.

## Instalação e decisões

Node 24.18 da linha 24. Na pasta: `npm start`; `npm test` para verificar o modelo. Não é necessário npm install. PORT altera a porta: no PowerShell, `$env:PORT='3014'` antes de executar. Use sempre a mesma origem para acessar o mesmo localStorage.

Alternativas: React seria adequado para uma interface maior, mas este exemplo ensina DOM e eventos sem build; IndexedDB seria melhor para dados maiores e transações; backend seria necessário para compartilhamento entre pessoas. Escolhemos localStorage pela simplicidade deste quadro pessoal. Não copiar essa decisão para o projeto de compras compartilhadas, que tem requisitos diferentes.

## Testes e evidências

04/12/2026, Node 24.18/Windows: dois testes de topo aprovados com asserções de CRUD, imutabilidade, estado inválido, ID duplicado, ausência, título vazio, persistência recarregável, quota e JSON corrompido. Testes usam adaptador Storage pequeno e não alteram dados reais do navegador.

No navegador: estado vazio → carregar três exemplos → mover uma tarefa pelo seletor → criar quarta tarefa → recarregar e confirmar persistência → arrastar a quarta tarefa para Concluído → editar título → excluir após confirmação. Contagens e estados refletiram as ações. Viewport de 390 px gerou grade de uma coluna de 336 px; largura total observada sem transbordamento. Captura visual do quadro foi observada durante a verificação. Não foi feita medição formal de acessibilidade ou teste em aparelho físico.

## Limites e investigação

localStorage é por origem/perfil e pode ser apagado pelo navegador; não há backup automático. JSON exportado não pode ser reimportado pela interface atual. Outras abas recebem storage e recarregam a lista, mas gravações quase simultâneas podem sobrescrever mudanças: uso recomendado é uma aba de edição. Não há mecanismo colaborativo, vencimentos, anexos ou ordenação interna. Não armazenar senhas ou informações pessoais sensíveis em cartões.

Se o quadro aparentar ter sumido, confira host/porta/perfil antes de criar dados novos. Se arrastar não funcionar no aparelho, use o seletor. Se CSS não carregar, execute o servidor e abra http://, não file://. Se arquivo de exemplo falhar, confira `/sample.json`; o exemplo só entra em quadro vazio, preservando trabalho existente.

## Leitura, glossário e exercícios

Ordem: sample.json → model.js → testes → index.html → app.js → style.css → server.js.

- **Função pura:** saída depende dos argumentos; não altera estado externo.
- **Serialização:** conversão de objetos em texto JSON para armazenamento.
- **Origem:** combinação de protocolo, host e porta.
- **DOM:** representação da página em objetos manipuláveis.
- **dataTransfer:** conteúdo carregado durante um arrasto.
- **Quota:** limite de armazenamento imposto pelo navegador.
- **Região viva:** área anunciada por tecnologia assistiva quando muda.

1. Adicionar uma coluna Revisão e atualizar exemplos/testes.
2. Criar filtro de texto que não exclua dados persistidos.
3. Implementar importação de backup com prévia e confirmação de substituição.
4. Substituir localStorage por IndexedDB para escrever transações entre abas.

### Orientação de solução

1. Atualize stages/labels; render já percorre essa lista. Teste a nova etapa e mantenha rejeição das demais.
2. Filtre somente as linhas exibidas; tasks continua completo. Diferencie “nenhuma tarefa” de “nenhum resultado”.
3. Reuse decode antes de tocar no estado. Mostre contagens, preserve o quadro atual e ofereça exportação antes de substituir. Não aceite JSON arbitrário sem validação.
4. Crie object store por ID e realize uma mutação por transação readwrite. Eventos entre abas ajudam a atualizar a UI, mas a garantia deve ficar na transação.

Você consegue explicar por que a validação também ocorre na leitura? O que aconteceria se render viesse antes de setItem? Por que localStorage não serve como sincronização entre celulares? Como provar que o seletor e o arrasto usam a mesma regra?

Fontes consultadas: [MDN Drag and Drop](https://developer.mozilla.org/en-US/docs/Web/API/HTML_Drag_and_Drop_API) e [MDN localStorage](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage). Essas APIs não substituem verificação nos dispositivos alvo.
