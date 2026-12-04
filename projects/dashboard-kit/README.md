# Infraestrutura compartilhada dos painéis

Versão 1.0.0. Este diretório serve os projetos `public-dashboard` e `ibge-dashboard`; não é uma terceira aplicação de portfólio. Execute o servidor a partir da pasta do painel, conforme os respectivos READMEs.

`server.mjs` publica somente arquivos permitidos em loopback. `index.html` e `style.css` compõem a interface; `app.js` coordena os estados; `data.js` separa aquisição de apresentação; `chart.js` desenha SVG e filtra linhas. `capture.mjs` captura respostas públicas com data e fonte. `test-data.mjs` verifica falha, nova tentativa e preservação da data da amostra.

```sh
node --test projects/dashboard-kit/test-data.mjs
```

Um gráfico SVG simples evita dependência de biblioteca para apenas três indicadores. A tabela oferece os mesmos valores em texto. Não há banco, autenticação nem armazenamento de informações pessoais.
