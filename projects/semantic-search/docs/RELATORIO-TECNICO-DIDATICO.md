# 15 — Entre documentos: relatório técnico e didático

Referência: versão 1.0.0, Python 3.12, NumPy 2.5.3; validação em 04/12/2026.

## Problema, utilização e conceitos

Uma busca literal depende de palavras iguais; pessoas podem formular a mesma necessidade com vocabulários diferentes. A aplicação mostra duas abordagens lado a lado: TF-IDF e análise semântica latente (LSA). Digite uma consulta, compare os trechos e confira sua fonte. Importe exemplos colando texto simples ou Markdown; o índice é reconstruído e pode ser atualizado novamente pelo botão próprio.

O objetivo didático é estudar tokenização, segmentação, vetores, similaridade, decomposição matricial e avaliação. Como na decomposição de sinais em componentes, SVD encontra direções dominantes numa matriz. Aqui as direções representam padrões de coocorrência de termos nos documentos; não são compreensão humana nem conhecimento externo.

## Estrutura

```text
semantic-search/
  requirements.txt       NumPy fixado; cálculo matricial
  search.py              tokens, sources, chunks, build, search, evaluate
  server.py              estado, commit atômico, rotas e lock
  documents/*.md         oito documentos autorais de exemplo
  evaluation.json        comparação na coleção inicial
  test_search.py         recuperação contextual, reconstrução e limites
  public/index.html      consulta, comparação e importação por texto
  public/style.css       colunas responsivas e foco
  public/app.js          api, meta, show e eventos
  docs/                  este relatório
  data/store.json        índice e importações locais, ignorados pelo Git
```

`documents/` reúne agenda, acesso, backup, filas, pagamento, planilhas, sensores e glossário. O glossário foi escrito para demonstrar termos relacionados, não extraído de dados privados. `sources` lê os arquivos em ordem e acrescenta importações. `tokens` normaliza acentos e caixa, separa palavras e remove uma lista fixa de termos frequentes. `chunks` separa parágrafos e, quando longos, usa janelas de 120 palavras com passo 100 (sobreposição de 20). Títulos Markdown isolados não viram trechos sozinhos.

## Arquitetura e dados

```mermaid
flowchart LR
  Documentos --> chunks
  chunks --> TFIDF[Matriz TF-IDF]
  TFIDF --> SVD[Seis dimensões por SVD]
  TFIDF --> Lexical[Busca lexical]
  SVD --> Semantica[Busca LSA]
  Consulta --> Lexical
  Consulta --> Semantica
  Lexical --> Tela[Trecho, fonte e escore]
  Semantica --> Tela
```

Cada documento tem `id`, `title`, `text`. Um trecho acrescenta número à origem: `backup.md#1`. O índice contém versão, método, dimensões, vocabulário, IDF, matriz lexical, base de projeção, vetores latentes, trechos e hash dos documentos. O armazenamento JSON contém `imports` e `index`; não executa objetos serializados, como ocorreria ao carregar um pickle não confiável. Os IDs de importação são UUIDs, não caminhos fornecidos pelo usuário.

Limites: até 30 documentos no indexador, 20 importações na interface, 200 trechos, 4000 termos, 20000 caracteres por documento e 500 por consulta. São limites de demonstração para controlar memória e tempo na CPU. Não há conta ou isolamento entre usuários: é uma aplicação local de um único operador.

## Como os vetores são construídos

`build` conta ocorrências por trecho. A frequência documental conta em quantos trechos o termo aparece. O peso é `(1 + log(contagem)) × IDF`, com `IDF = log((1 + número de trechos)/(1 + frequência documental)) + 1`. Cada linha é normalizada pelo comprimento euclidiano, reduzindo a vantagem de trechos longos.

A matriz A passa por `numpy.linalg.svd(A, full_matrices=False)`. Usamos as seis primeiras direções de `Vt`; a projeção dos documentos é `A @ basis`. A consulta usa o mesmo vocabulário e IDF, depois a mesma projeção. O escore é o cosseno entre os vetores. Termos totalmente novos não recebem significado inventado: uma consulta sem correspondência produz lista vazia.

```python
basis = vt[:k].T
embedded = matrix @ basis
# A consulta passa pela mesma base, mantendo o espaço de comparação.
```

A versão lexical compara diretamente os vetores TF-IDF. A versão semântica compara o espaço reduzido. Isso pode aproximar trechos que compartilham contexto por intermédio de outros textos, mesmo sem palavras idênticas à consulta. Reduzir dimensões também pode misturar assuntos; por isso há trechos, fontes e comparação explícita, sem resposta gerada.

## Do clique ao resultado

Comparar buscas envia POST `/api/search` com `query`. O servidor valida origem/Host locais e cabeçalho `X-Demo-Request`, lê JSON limitado a 150 KB e executa `search` duas vezes sobre o mesmo índice. `search` valida consulta, cria vetor, calcula cossenos, ordena por escore e desempata pelo ID. Retorna até cinco trechos com escore positivo. O JavaScript usa `textContent` para títulos/textos, sem executar HTML dos documentos.

Na importação, título e conteúdo são validados, o servidor cria UUID e prepara uma lista candidata. `commit` constrói todo o novo índice antes de trocar o estado. Grava um arquivo temporário e usa `replace` para substituí-lo; só então atualiza `STATE`. Um lock impede duas mutações concorrentes de sobrescreverem importações. Erro de gravação mantém o estado anterior; a mensagem orienta investigar o disco. Ao reiniciar, são lidas as importações salvas e reconstruído o índice com os documentos atuais.

## Rotas, configuração e decisões

GET `/api/index` informa quantidades/dimensões/hash. POST `/api/search` consulta; `/api/import` acrescenta texto; `/api/rebuild` reconstrói. GET `/`, `/app.js`, `/style.css` entrega somente arquivos permitidos. Não há upload arbitrário, navegação pelo sistema de arquivos, remoção remota ou exposição de `data/`. O servidor escuta loopback. `PORT` é opcional e o endereço de uso é localhost.

LSA foi escolhida por custo baixo, transparência e ausência de download de um grande modelo. Um encoder pré-treinado poderia cobrir linguagem mais ampla, mas exigiria avaliar licença, tamanho, desempenho e privacidade. TF-IDF é mantido como referência simples; sua comparação ajuda a justificar se a complexidade adicional realmente traz benefício. NumPy é a única dependência, pois a SVD numérica deve usar uma implementação consolidada.

## Verificação e evidências

`python -m unittest -v` aprovou dois testes. Um confirma que `resgatar excluídos` recupera backup com LSA e não com a busca lexical, que a ordem é decrescente e que palavras desconhecidas produzem vazio. Outro verifica alteração de hash e busca após inclusão de documento, segmentação longa e rejeição de conteúdo inválido.

`python search.py` gerou seis comparações fixas na coleção inicial. Top-1 do documento esperado: 4/6 para ambos. Nos dois primeiros casos o glossário aparece antes do documento alvo; ele também é relevante, por isso a métrica simplificada não descreve toda a qualidade. Não afirmamos melhoria de precisão. A demonstração de diferença está na recuperação contextual de trechos adicionais. Nenhum ranking foi manualmente inserido na resposta.

No navegador, a coleção inicial apresentou oito documentos/16 trechos. Uma importação sintética de manutenção acrescentou um documento e trecho; a busca `cabos conectores` retornou a origem importada. Reconstrução e busca vazia foram verificadas; o arquivo salvo continha a importação. As comparações publicadas permanecem referentes à coleção inicial, porque importar outro texto muda a SVD e os escores. Screenshot inspecionado na sessão, exportação de imagem ainda pendente. Não testado em Android físico.

## Diagnóstico e limites

Instale a versão fixada de NumPy no ambiente virtual. Se `store.json` estiver inválido por edição manual, preserve uma cópia e corrija o JSON antes de reiniciar; não apague seus textos para contornar o erro. Se aparecer 403, use localhost e a porta configurada. Resultados vazios podem significar vocabulário desconhecido. Resultados pouco relacionados, mesmo com escore alto, podem decorrer de compressão e corpus pequeno; não interprete cosseno como probabilidade.

Não há stemming, modelo multilíngue, índice vetorial de grande escala, PDF/OCR, busca remota ou geração de respostas. Documentos da mesma fonte podem ocupar várias posições. A reconstrução integral é adequada ao limite atual. É um estudo de semântica latente, sem garantia de recuperação em coleções arbitrárias. A importação é por colagem de texto, sem seletor de arquivos nesta versão.

## Estudo e exercícios

Leia documentos → `tokens` → `chunks` → `build` → `search` → `evaluate` → `commit`/rotas → interface. Glossário: **TF-IDF** pondera frequência e raridade; **vetor** representa atributos numéricos; **norma** mede comprimento; **cosseno** compara direção; **SVD** decompõe uma matriz; **latente** é uma representação derivada; **chunk** é trecho; **hash** identifica uma versão do conteúdo.

Exercícios: (1) apresente só o melhor trecho por documento; (2) compare três e oito dimensões usando consultas novas; (3) acrescente um seletor de arquivo TXT; (4) mostre duração da reconstrução sem prometer desempenho em outro computador.

Orientações: (1) percorra o ranking e guarde a primeira ocorrência de cada `source`; (2) mantenha avaliação separada e reporte também pioras; (3) leia o conteúdo como texto no navegador e preserve limites do servidor, sem aceitar caminhos; (4) use relógio monotônico e registre quantidade de documentos/termos junto do tempo.

Perguntas: por que o glossário ajuda a relacionar backup com exclusão? Por que não há resultado para um termo totalmente novo? O que muda ao importar um documento? Por que a ordem lexical pode ser melhor? Onde o texto importado fica salvo e o que é publicado no Git?

Fonte técnica: [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html).
