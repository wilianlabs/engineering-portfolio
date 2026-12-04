# Índice de estudo — ampliação do portfólio

Os relatórios descrevem o código da versão indicada em cada documento. Estude com o checkout correspondente, execute os testes e altere os exemplos em banco de demonstração. Não use dados reais.

| Ordem | Projeto | Conceitos | Relatório |
|---|---|---|---|
| 0 | 04 — quadro de tarefas | DOM, funções puras, drag/drop, armazenamento e acessibilidade | [Passo a passo](../projects/task-board/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 1 | 06 — site Entre Folhas | HTML/CSS, formulário, HTTP, validação, desempenho | [Site e formulário](../projects/booking/docs/06-SITE-E-FORMULARIO.md) |
| 2 | 01 — agenda autenticada | Sessão, autorização, SQL, transação e versão | [Agenda e contas](../projects/booking/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 3 | 02 — fila de mensagens | Produtor/consumidor, outbox, lease, retentativa e idempotência | [Fila persistente](../projects/booking/docs/02-FILA-DE-EMAILS.md) |
| 4 | 10 — limpeza de planilhas | CSV/TSV, Decimal, políticas, duplicidade e trilha de alterações | [Linha clara](../projects/sheet-cleaner/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 5 | 05 — API pública | HTTP, estados assíncronos, adaptação, unidades e SVG | [Tempo em contexto](../projects/public-dashboard/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 6 | 11 — IBGE | Metadados, séries, chaves municipais e período de referência | [Municípios em contexto](../projects/ibge-dashboard/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 7 | 13 — notas para planilha | MIME, XML, persistência, idempotência e auditoria | [Notas em ordem](../projects/invoice-importer/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 8 | 03 — checkout de teste | Sessões hospedadas, assinatura, estado e idempotência; validação remota pendente | [Oficina](../projects/checkout/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 9 | 14 — classificador | Atributos textuais, contagens, avaliação, erros e limites | [Entre linhas](../projects/review-classifier/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 10 | 15 — busca semântica latente | TF-IDF, SVD, vetores, ranking e reconstrução | [Entre documentos](../projects/semantic-search/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 11 | 12 — estimativa de carros | Licença, preparo, grupos, regressão e erro absoluto | [Valor em contexto](../projects/car-estimator/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 12 | 07 — hábitos offline | Fila local, confirmação, conflitos por campo e exclusão persistente | [Ritmo](../projects/habits/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 13 | 08 — caminhadas | Máquina de estados, sensor, incerteza, Haversine e histórico | [Passos](../projects/walks/docs/RELATORIO-TECNICO-DIDATICO.md) |
| 14 | 09 — compras compartilhadas | Código de acesso, versões, concorrência, polling e notificações | [Em comum](../projects/shared-shopping/docs/RELATORIO-TECNICO-DIDATICO.md) |

Os quinze itens têm código e relatório. Integração remota Stripe e verificações físicas Android/GPS/notificações permanecem pendentes, conforme [matriz de entregas](AMPLIACAO-15.md). A preparação individual para entrevistas permanece fora deste repositório público.

## Case adicional — implantação de mensageria

[Ponte — WhatsApp Cloud API](../projects/whatsapp-bridge): [arquitetura e leitura do código](../projects/whatsapp-bridge/docs/ARQUITETURA.md), [implantação e diagnóstico](../projects/whatsapp-bridge/docs/IMPLANTACAO.md). Dezessete testes locais aprovados; validação remota Meta pendente. Integração oficial de templates, assinatura de webhook, persistência, deduplicação e resultados incertos.
