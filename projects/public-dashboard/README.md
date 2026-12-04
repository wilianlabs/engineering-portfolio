# Tempo em contexto

Projeto 05, versão 1.0.0. Painel de previsão para Curitiba, Florianópolis e São Paulo com máximas, mínimas e precipitação, gráfico, tabela e filtros. Fonte: [Open-Meteo](https://open-meteo.com/en/docs), dados sob [CC BY 4.0](https://open-meteo.com/en/license), reorganizados nesta visualização. Uso demonstrativo não comercial.

Requer Node 24.18+, sem pacotes externos. A pasta irmã `dashboard-kit` deve acompanhar este projeto.

```sh
cd projects/public-dashboard
npm test
npm start
# http://localhost:3005
# Opcional: atualizar a fotografia pública incluída (precisa de internet)
node ../dashboard-kit/capture.mjs
```

Configuração: `settings.mjs` define a porta padrão; a variável opcional `PORT` altera a porta. `public/config.js` define cidades, unidades e fonte. Não há credenciais.

Escolha cidade, dia em Destaque e indicador. O filtro atua no gráfico e tabela. Falhas permitem nova tentativa; o botão de amostra é explícito e mantém a data original de coleta. A amostra incluída foi obtida da API oficial, não é previsão atual garantida. Não há coleta de localização, contas ou persistência de preferências. Código publicado não significa hospedagem pública.

Dois testes do adaptador e dois do transporte compartilhado aprovados; consulta real, filtro vazio e modo amostra verificados no navegador em 04/12/2026. Falhas de rede/HTTP foram simuladas nos testes. Captura em arquivo e teste físico Android permanecem pendentes. [Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Tempo em contexto em execução local](../../docs/images/weather.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
