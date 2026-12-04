# 14 — Entre linhas: relatório técnico e didático

Referência: modelo e aplicação 1.0.0, Python 3.12. Métricas geradas em 04/12/2026, corpus identificado por SHA-256 nos artefatos.

## Problema e uso

O projeto demonstra como transformar texto em atributos e prever uma classe de sentimento. Digite uma avaliação por linha e clique Classificar. Cada resultado apresenta classe, escores normalizados, cobertura lexical e aviso de revisão. A seção de avaliação mostra métricas de frases separadas do treinamento e os erros reais. O resultado descreve o texto fornecido; não avalia personalidade ou pessoas.

Conceitos: aprendizagem supervisionada, treino/avaliação, tokenização, frequências, suavização, logaritmos e métricas. A separação lembra a calibração de um instrumento: ajustar e medir com exatamente os mesmos sinais poderia esconder o erro. Aqui a avaliação é separada, mas ainda sintética e pequena; isso limita o que se pode concluir.

## Estrutura e responsabilidades

```text
review-classifier/
  corpus.json           origem, frases de treino e avaliação por classe
  model.py              tokens, fit, predict, evaluate, train
  model.json            vocabulário, contagens, totais e versão treinados
  evaluation.json       métricas, matriz de confusão e erros
  server.py             HTTP local, validação de lote e entrega de arquivos
  public/index.html     formulário, resultados e avaliação
  public/style.css      apresentação e foco acessível
  public/app.js         submissão, apresentação segura e exemplos
  test_model.py         isolamento do treino e limites de inferência
  docs/                este relatório
```

`tokens` normaliza Unicode, remove acentos, separa palavras e cria bigramas adjacentes. `fit` constrói vocabulário e contagens somente do treino. `predict` valida o texto e calcula escores. `evaluate` gera métricas sem modificar o modelo. `train` verifica sobreposição entre conjuntos, treina, avalia e grava artefatos. Em `server.py`, `Handler.reply` prepara resposta e cabeçalhos, `allowed` valida Host, `do_GET` entrega uma lista fixa de arquivos e `do_POST` processa lote. Não há banco, autenticação ou persistência de entradas do usuário.

## Arquitetura e modelo

```mermaid
flowchart LR
  Corpus[corpus.json / treino] --> fit
  fit --> Modelo[model.json]
  CorpusTeste[corpus.json / avaliação] --> evaluate
  Modelo --> evaluate
  evaluate --> Relatorio[evaluation.json]
  Texto[Texto do formulário] --> API[POST /api/classify]
  API --> predict
  Modelo --> predict
  predict --> Tela[Classe, escores e cobertura]
```

O JSON de modelo contém `version`, `alpha=1`, três rótulos, vocabulário ordenado, contagens de termos por classe, totais de ocorrências, quantidades de documentos, origem e hash do corpus. Não são armazenados vetores de grandes modelos ou dependências de GPU. O corpus é uma coleção autoral de exemplos de serviço/produto, e não uma base de avaliações reais.

Cada palavra e bigrama é um atributo. Por exemplo, `não gostei` gera `nao`, `gostei` e `nao_gostei`. Isso preserva alguma informação de ordem, porém não interpreta ironia ou negação geral. Nenhuma informação do conjunto de avaliação é acrescentada ao vocabulário durante o ajuste.

## Cálculo explicado

Para cada classe, o modelo soma o logaritmo da frequência prévia da classe ao logaritmo da probabilidade de cada atributo observado. Com suavização de Laplace:

`P(termo | classe) = (contagem + 1) / (total de termos da classe + tamanho do vocabulário)`.

O `+1` impede probabilidade zero para termos conhecidos no vocabulário mas ausentes naquela classe. Usar logaritmos troca produtos muito pequenos por somas numericamente estáveis. Palavras fora do vocabulário são ignoradas, e sua proporção aparece na cobertura lexical. Os escores finais passam por exponenciação após subtrair o maior valor; divididos pela soma, ficam entre zero e um. Essa normalização **não calibra a chance de acerto**.

```python
score += n * math.log((model['counts'][label].get(term, 0) + model['alpha']) / total)
# n conta quantas vezes o atributo aparece no texto analisado.
```

O maior escore determina o rótulo. Em empate, neutro é preferido; com nenhum atributo conhecido e classes equilibradas, todos os escores ficam em 1/3. A tela informa ausência de evidência. Essa decisão facilita uma demonstração com três rótulos, mas não equivale a comprovar neutralidade: uma evolução adequada seria um estado explícito de abstenção.

## Uma operação completa

Ao clicar Classificar, `public/app.js` divide o texto em linhas não vazias, desativa o botão e faz POST JSON em `/api/classify`. O servidor exige Host/Origin locais e `X-Demo-Request: 1`, limita o corpo a 120 KB e o lote a 100 entradas. Cada texto deve ser string não vazia, conter palavras e ter até 1000 caracteres. Uma linha inválida produz erro associado à posição, sem ocultar as outras.

`predict` tokeniza, calcula cobertura e três escores; a API devolve `results` e `model_version`. A interface cria elementos com `textContent`, evitando interpretar o texto inserido como HTML. Reabilita o botão e mostra quantidade processada. Nada é enviado a outro provedor nem gravado em disco. Restaurar exemplos apenas repõe o texto demonstrativo e limpa resultados.

## Avaliação observada

Treino: 18 frases por classe, 54 no total. Avaliação: oito por classe, 24 no total. Sem textos normalizados idênticos entre grupos. Parâmetros definidos antes da avaliação, sem ajustar o modelo para corrigir os erros observados. O corpus é pequeno e tem vocabulário semelhante entre conjuntos; as métricas servem para estudo, não certificação de generalização.

| Esperado / previsto | Positivo | Neutro | Negativo |
|---|---:|---:|---:|
| Positivo | 6 | 0 | 2 |
| Neutro | 0 | 7 | 1 |
| Negativo | 1 | 1 | 6 |

Acurácia: 19/24 = 79,17%. F1 macro: 0,7936. A referência escolhe a classe mais frequente no treino; com empate, a primeira classe fixa, positivo. Sua acurácia nesta avaliação equilibrada é 33,33%. Precisão mede acertos entre previsões da classe; recall mede recuperação entre exemplos esperados; F1 combina as duas; macro atribui peso igual a cada classe.

Cinco falhas documentadas: `Foi uma compra muito boa` e `Não foi ruim, gostei do resultado` foram negativas; `Ainda estou conhecendo as funções` também; `O pedido atrasou novamente` foi neutra; a ironia `Excelente, agora vou esperar mais um mês pelo conserto` foi positiva. Esses erros mostram ausência de flexão semântica, dependência de palavras frequentes e dificuldade com negação/contexto. Não foram removidos da avaliação para aumentar o resultado.

## Execução, testes e investigação

Sem dependências externas: Python 3.12, `python -m unittest -v`, `python server.py`, localhost:3014. `PORT` é opcional. `python model.py` reconstrói os dois JSON a partir do corpus local; reinicie o servidor para carregar o novo modelo. GET `/evaluation.json` expõe somente métricas e frases sintéticas; o vocabulário completo não é servido como rota pública. Rotas desconhecidas recebem 404.

Dois testes passaram: separação de conjuntos/vocabulário sem contaminação/avaliação sem mutação; resultados básicos, escores somando um, desconhecidos e entradas inválidas. O navegador processou as três classes em lote, uma frase de cobertura zero, entrada vazia e painel de erros. Não foram verificados concorrência pesada, Android físico ou implantação externa. Captura inspecionada na sessão; arquivo ainda pendente.

Se o servidor não iniciar por falta de `model.json`, execute o treinamento. Se métricas estiverem ausentes, confira `evaluation.json`. Se a API responder 403, abra pelo localhost da porta correta. Escore alto com resultado errado é possível: examine o corpus e a cobertura, não trate o número como certeza. Ao ampliar o treino, reserve um novo teste independente; não reutilize indefinidamente a avaliação conhecida como prova imparcial.

## Decisões, limites e estudo

Naive Bayes explícito foi escolhido pelo baixo custo e valor didático de inspecionar cada contagem. Uma biblioteca consolidada reduziria manutenção em um produto maior; modelos pré-treinados poderiam melhorar linguagem, mas acrescentariam download, licença e recursos. Este escopo não requer GPU ou serviço pago. A [documentação de Naive Bayes do scikit-learn](https://scikit-learn.org/stable/modules/naive_bayes.html) foi consultada como referência conceitual, sem tornar essa biblioteca dependência.

Limites: corpus sintético de apenas 78 frases, linguagem restrita, ausência de morfologia/contexto, ironia e escores não calibrados. Sem aprendizagem automática com novas entradas, armazenamento de avaliações reais ou decisões sobre clientes. A revisão humana é parte do uso demonstrado.

Leia corpus → `tokens` → `fit` → `predict` → `evaluate` → servidor → interface → testes. Glossário: **corpus** é coleção textual; **token** é unidade do texto; **bigrama** é par adjacente; **prior** é frequência prévia; **Laplace** evita zeros nas contagens; **log-score** soma evidências em log; **vazamento** leva informação de avaliação ao ajuste; **calibração** relaciona escores à frequência real de acerto.

Exercícios: (1) exiba explicitamente Sem evidência quando a cobertura for zero; (2) compare unigramas com unigramas+bigramas em um novo conjunto reservado; (3) acrescente exportação JSON do lote; (4) mostre matriz de confusão na interface.

Orientações: (1) mantenha escores e acrescente um estado de revisão, sem chamar toda ausência de neutra; (2) fixe antes os conjuntos e reporte ambos os resultados, sem escolher frases convenientes; (3) gere Blob local, sem enviar conteúdo a terceiros; (4) leia `confusion_actual_rows`, rotule eixo esperado e previsto e não transponha os valores por engano.

Perguntas: o que o modelo realmente aprendeu? Por que a frase irônica falhou? Onde é impedido o vazamento de vocabulário? Por que 99% de escore não significa 99% de chance de acerto? O que mudaria para trabalhar com dados reais autorizados?
