# 13 — Notas em ordem: relatório técnico e didático

Referência: `importer.VERSION = '1.0.0'`, Python 3.12, defusedxml 0.7.1. Verificação em 04/12/2026.

## Problema e utilização

Anexos recebidos podem ser repetidos, conter dados divergentes ou nem ser notas estruturadas. A automação lê uma pasta de e-mails de teste, consolida os XML aceitos em SQLite e exporta CSV para planilha. O HTML explica o que ocorreu com cada anexo. Execute os comandos do README, abra o relatório e compare os cinco e-mails gerados com a auditoria. Nenhuma caixa de e-mail é acessada; não há envio de mensagens.

Aprenda MIME, parsing, validação, transações, identidade e idempotência. Em automação industrial, receber duas vezes o mesmo comando não deve necessariamente executar duas vezes a operação; aqui duas mensagens contendo a mesma nota não geram duas linhas contábeis. O histórico, entretanto, registra ambas as tentativas.

## Estrutura e responsabilidades

```text
invoice-importer/
  requirements.txt     única dependência de parsing XML protegido
  importer.py          regras, persistência, exportação e CLI
  demo.py              xml, message, generate: exemplos sintéticos
  test_importer.py     testes de repetição, conflito, proteção e persistência
  README.md            instalação e reprodução
  docs/                este relatório
  data/                gerado e ignorado: inbox, banco e exportações
  .venv/               ambiente local ignorado
```

`open_db` cria as duas tabelas e configura linhas acessíveis por nome. `parse_invoice` transforma bytes XML em registro validado. A função interna `field` exige exatamente uma ocorrência não vazia de cada campo esperado. `record` insere auditoria com parâmetros SQL. `process_email` coordena leitura MIME, seleção de anexos e decisão de importação. `safe_cell` protege textos que poderiam ser interpretados como fórmulas. `export_report` cria uma nova pasta de saída e produz CSV/JSON/HTML. `main` interpreta argumentos e percorre `.eml` em ordem alfabética. Não há framework web: o HTML é um relatório estático.

## Arquitetura

```mermaid
flowchart LR
  EML[Pasta de e-mails sintéticos] --> MIME[BytesParser]
  MIME --> Anexo[Anexo XML]
  Anexo --> Parser[defusedxml + validação]
  Parser --> Chave[Comparar chave e digest]
  Chave --> SQLite[Notas e eventos]
  SQLite --> CSV[Planilha CSV]
  SQLite --> HTML[Auditoria HTML e JSON]
```

O e-mail limita-se a 2 MB e cada XML a 256 KB. Não há descompactação, execução de anexo ou OCR. Arquivos recebidos não são gravados novamente nem movidos. Seu nome é apenas um rótulo de auditoria. `defusedxml.fromstring` proíbe DTD, entidades e recursos externos, mesmo quando o anexo tem extensão `.xml` aparentemente normal.

## Modelo de dados

`invoices`: `key` é chave primária; `number`, `issued`, `issuer`, `recipient`, `cents`, `digest`, `source` armazenam os campos aceitos e a origem. `events`: `id`, `time`, `source`, `attachment`, `status`, `detail` registram cada resultado. O relacionamento é lógico por origem/chave descrita no evento, sem chave estrangeira: um erro também precisa existir quando nenhuma nota pôde ser criada.

Valores são convertidos de texto decimal para centavos inteiros, sem ponto flutuante. `123.45` vira `12345`; zero é aceito e negativo não. O XML precisa ter raiz/namespace previstos, um único `infNFe`, identificador `NFe` seguido por 44 dígitos, número, emissão com fuso, ambiente de teste, emitente, destinatário e total com dois decimais. Isso é validação de formato do projeto, **não autenticação fiscal**. O gerador usa chaves deliberadamente sintéticas.

O digest SHA-256 usa JSON canônico dos campos extraídos. Assim, mudar espaços de indentação do XML não cria nova nota. Mesma chave e digest significa DUPLICADO; mesma chave com digest diferente significa CONFLITO. Alterações em campos não extraídos não são detectadas como conflito: é uma limitação explícita deste subconjunto. A revisão de um conflito é humana, sem atualização automática da primeira versão.

## Uma operação completa

Ao executar `importer.py data/inbox --out data/primeira-validacao`, `main` valida os caminhos e abre SQLite. Para cada arquivo, `process_email` inicia `BEGIN IMMEDIATE`, verifica tamanho e interpreta MIME com política explícita. Partes multipart são percorridas; apenas partes declaradas como attachment entram no fluxo. Anexos sem extensão XML recebem IGNORADO. O XML aceito passa por `parse_invoice` e consulta a chave existente com parâmetro SQL.

```python
previous = db.execute('SELECT digest FROM invoices WHERE key=?',
                      (invoice['key'],)).fetchone()
# A chave identifica a nota; o digest decide se é repetição ou divergência.
```

Se não existe, insere a nota e o evento IMPORTADO. Se existe, registra DUPLICADO ou CONFLITO sem sobrescrever. Erros de conteúdo produzem FALHA e permitem examinar outros anexos. Erros de banco/disco são relançados e desfazem a transação inteira daquele e-mail. O lock de escrita e a chave primária protegem contra duas importações concorrentes da mesma identidade. O contexto `with db` confirma a transação ao sair normalmente.

Depois, `export_report` lê o banco acumulado. CSV recebe BOM UTF-8, separador ponto e vírgula e total no formato brasileiro. Textos potencialmente interpretáveis como fórmula recebem apóstrofo; a chave é exportada como texto, mas alguns programas de planilha podem convertê-la em número: na importação, escolha tipo Texto para `key` e `number`. HTML usa `html.escape` para que nomes/detalhes não sejam interpretados como marcação. JSON preserva o histórico para inspeção. A pasta de saída deve ser nova para proteger exportações anteriores.

## Decisões e alternativas

Reutilizamos conceitos de idempotência e valores inteiros do núcleo financeiro sem acoplar a notas ao ledger. SQLite simplifica estado persistente local. CSV evita dependência de um editor de planilhas; XLSX seria uma extensão futura. MIME é interpretado pela biblioteca padrão, e XML por biblioteca consolidada de proteção. OCR não é necessário para os documentos estruturados e introduziria erros de leitura. IMAP/Gmail exigiriam acesso a caixa real e foram deixados fora do escopo autorizado. Nenhuma rota de API ou autenticação existe nesta versão; `http.server`, quando usado, é apenas visualizador local dos artefatos.

## Configuração, verificação e erros

Siga o README para criar `.venv` e instalar a dependência fixada. `--db` altera o banco; `--out` escolhe uma pasta nova. Não existem segredos ou variáveis obrigatórias. A saída do teste real foi: IMPORTADO 1, DUPLICADO 1, CONFLITO 1, FALHA 1, IGNORADO 1, uma nota de 12345 centavos. Três testes automatizados passaram: repetição/persistência/original intacto; XML perigoso/ambiente/valores; nome de anexo com caminho e fórmula inertes. O HTML foi aberto e inspecionado no navegador; o CSV foi produzido pelos testes e pela execução. Captura visual inspecionada, arquivo de screenshot ainda pendente.

Se `ModuleNotFoundError` aparecer, use o Python do `.venv`. Se `FileExistsError` ocorrer em `demo.py`, os exemplos já existem: preserve-os e use a mesma pasta de entrada. Para nova exportação, mude `--out`. Se o banco estiver bloqueado, aguarde outra execução terminar; não apague o banco para esconder o problema. Se FALHA indicar campo ausente, confira namespace e estrutura. Não reduza a validação apenas para aceitar um arquivo fora do contrato.

Limites: apenas subconjunto NFe de teste, sem XSD, assinatura, dígito verificador da chave, tributos ou consulta SEFAZ. Não deve ser usado como escrituração fiscal. Um lote muito grande pode gerar relatório HTML grande; não há paginação. Exportação pode ficar parcial se o disco falhar após a importação: o banco continua íntegro, e uma nova pasta permite exportar novamente. Sem conexão com e-mail real, OCR, Excel nativo ou Google Sheets.

## Leitura e exercícios

Leia `demo.xml` → `demo.message` → `parse_invoice` → `process_email` → `open_db`/`record` → `export_report` → testes. Glossário: **MIME** organiza partes de e-mail; **namespace** identifica um vocabulário XML; **digest** resume conteúdo; **idempotência** evita repetir efeito; **transação** confirma ou desfaz mudanças agrupadas; **parametrização SQL** mantém dado separado de comando; **OCR** reconhece texto em imagens.

Exercícios: (1) acrescente uma terceira nota válida; (2) adicione filtro por estado no relatório; (3) extraia outro campo demonstrativo e atualize o digest; (4) simule dois anexos no mesmo e-mail, um válido e um inválido.

Orientações: (1) gere uma chave distinta e espere duas notas persistentes; (2) filtre os eventos apresentados sem alterar SQLite e mantenha os totais claramente definidos; (3) altere modelo, migração, parser, CSV e testes, evitando perder bancos anteriores; (4) use duas chamadas `add_attachment` e confirme nota aceita e evento de falha. Um erro de conteúdo não deve apagar a nota válida.

Perguntas: o que muda ao executar duas vezes? Por que hash do XML bruto seria inadequado? Qual diferença entre conflito e duplicidade? Por que um nome `../../arquivo.xml` não escreve fora da pasta? Que verificações seriam necessárias antes de usar documentos fiscais reais?

Fontes oficiais: [email.parser](https://docs.python.org/3.12/library/email.parser.html), [sqlite3](https://docs.python.org/3.12/library/sqlite3.html), [segurança XML](https://docs.python.org/3.12/library/xml.html#xml-vulnerabilities), [defusedxml no PyPI](https://pypi.org/project/defusedxml/).
