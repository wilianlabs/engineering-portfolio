# 12 — Valor em contexto: relatório técnico e didático

Referência: aplicação/modelo 1.0.0, Python 3.12 e NumPy 2.5.3, avaliação em 04/12/2026. Hash normalizado do CSV nos artefatos permite relacionar modelo e amostra entre sistemas operacionais.

## Problema, utilização e aprendizagem

O projeto estima preços anunciados a partir de características tabulares e mede quanto erra em registros separados do ajuste. Abra a aplicação, selecione ano, fabricante, condição, combustível, transmissão, carroceria e tração. O resultado aparece em USD junto da referência simples e das limitações. Os nomes das categorias são preservados como aparecem na fonte; os rótulos dos controles estão em português.

Aprenda preparo de dados, separação por grupos, codificação categórica, normalização, regressão regularizada e avaliação. Assim como ajustar uma curva de um sensor exige observar o erro fora dos pontos de ajuste, um modelo de preços precisa de dados que não participaram da estimação dos coeficientes. Isso não dispensa validar outra população e outro período antes de qualquer uso prático.

## Arquivos e responsabilidades

```text
car-estimator/
  prepare.py              download/cache, checksum, seleção e CSV
  provenance.json         origem, licença, campos, hashes e contagens
  THIRD-PARTY-DATA.md      atribuição, licença e modificações
  sample.csv              976 anúncios selecionados
  train.py                rows, group, split, fit_transform, vector, fit, predict
  model.json              transformação e coeficientes treinados
  evaluation.json         MAE, referência, IDs e maiores erros
  server.py               HTTP local, opções e estimativa
  public/index.html       formulário, resultado, origem e erros
  public/style.css        layout responsivo e foco
  public/app.js           api, seletores e formatação monetária
  test_train.py           separação por grupo, vetores, validação e referência
  requirements.txt        NumPy fixado
  docs/                   este relatório
  data/                   fonte original opcional, ignorada pelo Git
```

`prepare` lê o original do cache ou da URL oficial, confere MD5 e gera os dois artefatos de dados. `rows` converte ano/preço. `group` identifica a descrição básica sem preço. `split` divide deterministicamente por hash do grupo com prefixo 42, reservando um de cinco baldes para avaliação. `fit_transform` calcula média/desvio do ano e categorias somente no treino. `vector` aplica essas regras; `fit` resolve os coeficientes; `predict` valida e estima. `train` calcula métricas e escreve JSON. Não há banco, contas ou chamadas externas ao estimar.

## Origem e preparação

A base **Modified Cars 1k for SimViz**, de Guillermo Jimenez-Diaz, foi publicada no Zenodo em 2025 sob CC BY 4.0, verificada por metadados oficiais. É uma amostra curada de anúncios usados dos EUA, com cadeia de origem registrada em `THIRD-PARTY-DATA.md`. O arquivo de 264035 bytes teve MD5 correspondente ao publicado. Este projeto selecionou dez campos e removeu 24 registros por duplicidade ou regras de validade, resultando em 976. Não há coleta nova, dados pessoais de vendedores ou localização precisa nesta seleção.

As regras são fixas: ano 1950–2025; preço US$500–200000; campos obrigatórios preenchidos; duplicata exata de todos os campos selecionados exceto ID descartada. Não removemos os maiores erros após conhecer a avaliação. O ano de publicação não é a data de cada anúncio; essas datas não estão disponíveis. Preço anunciado não é preço efetivamente negociado.

## Modelo e arquitetura

```mermaid
flowchart LR
  Fonte[JSON público com checksum] --> Preparo[976 linhas CSV]
  Preparo --> Separacao[Hash por grupo de descrição]
  Separacao --> Treino[767 linhas]
  Separacao --> Teste[209 linhas]
  Treino --> Transformacao[Categorias e escala do ano]
  Transformacao --> Ridge[Regressão em log-preço]
  Ridge --> Modelo[model.json]
  Teste --> Avaliacao[MAE e maiores erros]
  Modelo --> Avaliacao
  Formulario --> Modelo
  Modelo --> USD[Estimativa em USD]
```

Grupo: ano, fabricante, nome do modelo, condição, combustível, transmissão, carroceria e tração. Registros com essa descrição ficam no mesmo lado, mesmo se tiverem preço diferente. Não existe VIN para assegurar identidade física; descrições diferentes do mesmo carro ainda poderiam escapar da regra. É uma redução de risco, não prova de ausência de todo vazamento. Não há separação temporal possível sem datas individuais.

O nome do modelo ajuda a agrupar, mas **não é atributo preditor** nesta versão: ele é muito esparso na amostra. Os atributos preditores são ano e seis categorias. Ano é padronizado pela média/desvio do treino; o vetor inclui intercepto, ano padronizado e seu quadrado. Cada categoria frequente recebe uma coluna binária; valores com menos de cinco exemplos no treino caem em uma coluna de outros. Categorias não vistas na avaliação também usam essa coluna, sem reconstruir o vocabulário a partir do teste.

Alvo: `log(1 + preço)`. O ajuste resolve `(XᵀX + penalidade) β = Xᵀy`, com penalidade ridge 10 fixa e intercepto não penalizado. Isso reduz coeficientes muito grandes e torna a solução estável. Não foi feita busca de hiperparâmetros usando a avaliação. A saída usa `expm1` e limite numérico; uma previsão não representa garantia individual. Prever no espaço log pode subestimar caudas caras e não é exatamente otimizar MAE em dólares.

## Uma operação completa

Ao abrir, GET `/api/options` retorna categorias/intervalo aprendidos e avaliação. O formulário não usa valores do teste para construir novas categorias. Ao clicar Estimar, o JavaScript envia JSON em POST `/api/estimate`. O servidor exige Host/Origin locais e cabeçalho próprio, limita o corpo a 10 KB e chama `predict`.

`predict` exige campos conhecidos, ano inteiro finito dentro do intervalo de treino e categorias que apareceram no treino. `vector` usa os mesmos parâmetros do ajuste, multiplica pelos coeficientes, inverte o log e retorna valor não negativo. A interface formata como USD, mostra mediana do treino e avisa que o MAE não é margem garantida. Entradas não são gravadas nem enviadas a terceiros. GET `/`, `/app.js`, `/style.css` serve somente a interface; outras rotas recebem 404.

```python
year = (float(row['year']) - transform['mean_year']) / transform['std_year']
# Reutiliza o ajuste do treino; não recalcula média com o veículo consultado.
```

## Verificação observada

767 registros de treino e 209 de avaliação; interseção dos grupos definida por `group` igual a zero. Referência simples: mediana do treino, US$13.500. MAE do modelo US$5.022,80; MAE da referência US$9.755,43. Mediana do erro absoluto US$3.114,86; percentil 90 US$10.892,43. Esse percentil é descritivo dos erros do conjunto, sem cobertura garantida de previsões futuras.

O maior erro foi um anúncio Jeep 1981 de US$95.000, estimado em US$4.318,89: erro US$90.681,11. Outros exemplos incluem Tesla e veículos antigos. Manter esses casos visíveis mostra a fragilidade em carros de características raras ou valor especial. Não há alegação de acerto percentual de preço.

Dois testes aprovados: grupos e réplica com preço alterado permanecem separados de forma coerente, transformação usa estatísticas de treino e vetores desconhecidos mantêm dimensão; previsões finitas, referência correta, entradas inválidas e modelo sem mutação. O navegador calculou US$8.761,21 para o formulário padrão (Toyota, 2015, good, gas, automatic, sedan, fwd) e abriu os maiores erros. O valor é exemplo do modelo, não uma avaliação de um carro identificado. Captura inspecionada; exportação de screenshot ainda pendente.

## Instalação, diagnóstico e escolhas

Siga o README para ambiente virtual, dependência fixada e servidor. `python train.py` reproduz os artefatos sem internet; `python prepare.py` só precisa de rede se faltar a fonte em cache. Reinicie o servidor depois de treinar. `PORT` é opcional; não há credenciais. Se checksum divergir, investigue versão da fonte antes de substituí-lo. Se uma categoria for recusada, use as opções do treino ou prepare uma nova versão validada. Não remova validações para forçar uma previsão fora de domínio.

NumPy e ridge foram escolhidos por custo baixo, inspeção dos coeficientes e reprodução com poucas dependências. Uma floresta ou boosting seriam alternativas; exigiriam comparar em validação adequada sem consumir repetidamente o mesmo teste. Uma fonte brasileira atual com quilometragem seria necessária para outro objetivo. Não há informação suficiente aqui para esse uso.

## Limites e estudo

Amostra pequena/curada, preços históricos dos EUA, ausência de quilometragem, datas, região, opcionais e identidade física; condição é declarada. O modelo do veículo não é preditor, e categorias raras são agrupadas. Não houve validação externa, temporal, Android físico ou demonstração online. O sistema é estudo de regressão, não serviço de avaliação comercial.

Leia atribuição/provenance → amostra → `group`/`split` → `fit_transform`/`vector` → `fit`/`predict` → avaliação → servidor/interface. Glossário: **one-hot** transforma categoria em indicadores; **ridge** penaliza coeficientes; **log-preço** comprime escala; **baseline** é referência simples; **MAE** é média dos erros absolutos; **grupo** mantém descrições relacionadas juntas; **cauda** contém valores extremos.

Exercícios: (1) exiba aviso para categoria agrupada como rara; (2) compare modelo sem termo quadrático usando uma validação nova; (3) inclua o nome do modelo com agrupamento de raridade e avalie sem alterar o teste existente; (4) adicione exportação do resultado com versão/hash e limites.

Orientações: (1) compare `known` e `categories` para explicar a coluna outros; (2) reserve validação dentro do treino antes da comparação; (3) construa vocabulário somente no treino e evite decorar modelos com uma linha; (4) exporte contexto e moeda, nunca apenas o número. Não apresente MAE como intervalo ±MAE.

Perguntas: qual diferença entre preço anunciado e negociado? Por que agrupar sem usar preço? Onde categorias do teste poderiam vazar? Por que um carro raro pode errar muito? Que dados faltam para aplicar no Brasil?

Fontes: [registro do dataset](https://zenodo.org/records/15006920), [metadados oficiais de licença](https://zenodo.org/api/records/15006920), [NumPy solve](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html).
