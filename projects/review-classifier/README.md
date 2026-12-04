# Entre linhas — classificador de avaliações

Projeto 14, versão 1.0.0. Classificação individual ou em lote em positivo, neutro e negativo, usando Naive Bayes multinomial com palavras e pares de palavras. Python 3.12, biblioteca padrão, CPU e nenhuma API externa.

```sh
cd projects/review-classifier
python -m unittest -v
python server.py
# http://localhost:3014
# Reconstrução reproduzível dos artefatos incluídos:
python model.py
```

`PORT` é a única configuração opcional; padrão 3014. Use localhost. O servidor carrega `model.json` ao iniciar; reinicie depois de reconstruir. Não há credenciais ou instalação de pacotes. Uma linha equivale a uma avaliação, no máximo 100 entradas de 1000 caracteres. As entradas são processadas em memória e não são salvas.

O corpus incluído é **autoral e sintético**, com 54 frases de treino e 24 de avaliação. O vocabulário é construído somente no treino. Resultado observado: **19/24 acertos, 79,17% de acurácia, F1 macro 0,794**, contra 33,33% da referência de classe majoritária. Esses números **não estimam qualidade em clientes reais**. Cinco erros estão em `evaluation.json` e visíveis na interface, incluindo ironia e negação.

Dois testes automatizados aprovados; lote das três classes, entrada individual sem vocabulário conhecido, entrada vazia e painel de erros verificados no navegador em 04/12/2026. Escores não são probabilidades calibradas. Sem palavras conhecidas, o empate é exibido como neutro com aviso explícito de falta de evidência. Não use o resultado sem revisão humana.

[Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md) · [Fundamentos de Naive Bayes](https://scikit-learn.org/stable/modules/naive_bayes.html). A documentação da biblioteca é referência conceitual; o projeto não depende de scikit-learn. Não há demonstração online publicada nem validação em Android físico. Captura visual inspecionada, arquivo de screenshot ainda pendente.

## Captura real

![Entre linhas em execução local](../../docs/images/reviews.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
