# Valor em contexto — estimativa de carros usados

Projeto 12, versão 1.0.0. Regressão ridge em log-preço com ano e características categóricas, interface local e comparação com mediana do treino. Amostra histórica dos EUA em **USD**, sem conversão para reais ou promessa de preço atual.

```sh
cd projects/car-estimator
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python server.py
# http://localhost:3012
# Reconstruir modelo e avaliação a partir do CSV incluído:
python train.py
# Opcional: obter novamente a fonte e preparar CSV (requer internet):
python prepare.py
```

Python 3.12 e NumPy 2.5.3. `PORT` opcional, padrão 3012. O servidor carrega os JSON ao iniciar; reinicie após treinar. Sem credenciais, GPU, serviços externos durante inferência ou salvamento de consultas.

Origem: **Guillermo Jimenez-Diaz, Modified Cars 1k dataset for SimViz**, [Zenodo](https://zenodo.org/records/15006920), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformação e atribuição completas em [THIRD-PARTY-DATA.md](THIRD-PARTY-DATA.md). 976 registros após preparo; 767 treino e 209 avaliação, separados por grupos de descrição do veículo. Vocabulários e normalização ajustados somente no treino.

Resultado observado: MAE **US$ 5.022,80** versus **US$ 9.755,43** da mediana simples; mediana do erro absoluto US$ 3.114,86 e percentil 90 US$ 10.892,43. Há erros individuais muito maiores, publicados em `evaluation.json` e na interface. MAE não é intervalo de confiança. Não inclui quilometragem ou valor específico do modelo do carro como atributo preditor.

Dois testes aprovados; previsão padrão e painel de erros conferidos no navegador em 04/12/2026. Nenhum conjunto externo/temporal ou Android físico foi validado. Captura visual inspecionada, exportação em arquivo ainda pendente. [Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Valor em contexto em execução local](../../docs/images/cars.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
