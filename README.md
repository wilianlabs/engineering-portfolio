# Wilian Barbosa · Engineering portfolio

**Software que resolve problemas de operação — com regras de negócio, testes e decisões explicadas.**

Sou estudante de Engenharia de Computação e trago uma trajetória em diagnóstico técnico, testes funcionais e automação. Este portfólio reúne projetos de software com código disponível para inspeção e cenários reproduzíveis.

[LinkedIn](https://www.linkedin.com/in/wilianbarbosa/) · [Oficora](https://oficora.com.br) · [Testes e evidências](docs/validation.md) · [English overview](docs/overview-en.md)

Ampliação com **15 itens implementados e documentados**, incluindo reaproveitamento do Entre Folhas para agenda, fila e site. [Índice dos relatórios didáticos](docs/INDICE-ESTUDO.md) · [Matriz de entregas e pendências](docs/AMPLIACAO-15.md) · [Capturas reais](docs/images/README.md). Integração remota Stripe e verificações físicas Android/GPS/notificações permanecem pendentes. Código no GitHub não implica demonstração online disponível.

## Comece pelo problema que interessa à sua equipe

| Projeto | Problema resolvido | Evidência para explorar |
|---|---|---|
| [Ponte — integração WhatsApp Cloud API](projects/whatsapp-bridge) | Implantar mensageria com rastreabilidade de entrega e falhas | Python, API oficial, webhook assinado, fila SQLite e 17 testes locais; homologação Meta pendente |
| [Ritmo](projects/habits) | Registrar hábitos sem perder mudanças na interrupção de conexão | Cache PWA, fila local, SQLite, idempotência e conflito por campo |
| [Passos](projects/walks) | Separar tempo ativo, pausas e ruído de localização | Trajeto fictício, Haversine, histórico local; GPS físico pendente |
| [Em comum](projects/shared-shopping) | Compartilhar itens sem sobrescrever edições antigas | Código de acesso, versões, dois clientes e notificações condicionais |
| [Valor em contexto](projects/car-estimator) | Estudar estimativa de preço e limites de regressão | Base licenciada, treino/avaliação por grupo, ridge, MAE e interface em USD |
| [Entre documentos](projects/semantic-search) | Comparar recuperação lexical e semântica latente | TF-IDF, LSA, importação local, trechos/fontes e reconstrução |
| [Entre linhas](projects/review-classifier) | Estudar classificação de avaliações e seus erros | Naive Bayes, corpus sintético, lote, avaliação separada e métricas |
| [Oficina — Checkout de teste](projects/checkout) | Associar pedido a confirmação assinada sem duplicar eventos | Quatro testes locais; integração remota pendente de credenciais de teste |
| [Notas em ordem](projects/invoice-importer) | Consolidar anexos XML sem duplicar notas | E-mails sintéticos, SQLite, conflitos, CSV e auditoria HTML |
| [Tempo em contexto](projects/public-dashboard) | Explorar previsão com unidades e origem claras | API Open-Meteo, filtros, SVG, tabela e amostra explícita |
| [Municípios em contexto](projects/ibge-dashboard) | Comparar municípios sem misturar períodos ou unidades | Censo 2022, dados oficiais IBGE e tratamento de ausência |
| [Passo a passo — quadro de tarefas](projects/task-board) | Organizar tarefas por etapa com persistência pessoal | Arrastar e soltar, seletor acessível, localStorage, testes e relatório |
| [Linha clara — limpeza de planilhas](projects/sheet-cleaner) | Revisar formatos e exceções antes de analisar dados | CSV/TSV, prévia, normalização explícita, auditoria e exportação protegida |
| [Entre Folhas — reservas full stack](projects/booking) | Impedir duas reservas para o mesmo quarto e período | React, API HTTP, transação SQLite e teste de concorrência |
| [Barbosa Capital — núcleo financeiro](projects/ledger) | Preservar valores e histórico ao importar e conciliar dados | Python, SQL, centavos inteiros, idempotência, CSV/OFX, 31 testes |
| [Oficora — política de cache PWA](projects/pwa) | Oferecer instalação e recuperação offline sem armazenar conteúdo privado | Service worker real, cache restrito, 10 testes isolados |

![Interface real do projeto fictício Entre Folhas](docs/images/booking.jpg)

## O que está disponível aqui

- **Full stack / backend:** aplicação de reservas executável, API, persistência, autenticação e regras transacionais.
- **Dados / automação:** importação estruturada, revisão de duplicidades, conciliação e demonstração financeira com dados inteiramente fictícios.
- **QA:** testes que verificam conflitos, persistência, integridade, acesso não autenticado e comportamento offline. [Mapa de riscos e testes](docs/quality.md).
- **Engenharia:** [decisões e alternativas](docs/decisions.md), limites conhecidos e comandos para reproduzir cada entrega.
- **Processos:** [triagem de dados](projects/ledger/process-automation), fluxos AS-IS/TO-BE, critérios de aceite e regras JavaScript para revisão humana; adaptador Apps Script ainda não validado na plataforma.

## Executar

Requisitos: Node.js 24.18+ da linha 24; Python 3.12 para o núcleo financeiro.

```sh
# Reservas: testes e aplicação local
cd projects/booking
npm ci
npm run build
npm test
npm start
# Abra http://localhost:3000/pousada/ ou /pousada/react
```

```sh
# PWA: testes do service worker, sem acessar a produção
cd projects/pwa
node --test tests/test-sw.cjs
```

```sh
# Núcleo financeiro: ambiente independente
cd projects/ledger
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python demo.py
```

## Escopo e autoria

Entre Folhas é um negócio fictício e não recebe pagamentos. O núcleo financeiro é uma extração demonstrativa do Barbosa Capital; não contém contas, extratos reais ou conectores bancários. Oficora é uma plataforma existente; aqui está publicada somente a camada pública selecionada da PWA, e os testes não alteram o site.

Portfólio de projetos de Wilian Barbosa. O objetivo é tornar decisões, implementação e validação discutíveis em uma entrevista técnica. Não há alegação de clientes atendidos, receita, escala de produção ou domínio de stacks ausentes deste código.

Validação local em 02/12/2026: **43 testes aprovados** — 2 de reservas, 31 do núcleo financeiro e 10 de PWA. Consulte os limites da verificação em [validation.md](docs/validation.md). A execução no GitHub Actions tem seu próprio resultado, disponível na aba Actions.
