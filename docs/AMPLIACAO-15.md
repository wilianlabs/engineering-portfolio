# Ampliação — entregas, verificações e limites

Estado do código em 04/12/2026. Quinze itens distribuídos em treze aplicações: 01/02/06 reaproveitam o Entre Folhas. Cada README contém execução; [índice de estudo](INDICE-ESTUDO.md) reúne os quinze relatórios. Não há novo deploy público das aplicações nesta ampliação.

| Item | Código | Evidência local | Pendência específica |
|---|---|---|---|
| 01 Agenda autenticada | [booking](../projects/booking) | Cadastro, sessão, criação/edição, conflito, isolamento e persistência | Sem nova implantação online |
| 02 E-mails em segundo plano | [worker da agenda](../projects/booking/worker.js) | Fila persistente, worker, retry e caixa local | Transporte real não integra a demonstração |
| 03 Stripe de teste | [checkout](../projects/checkout) | 4 testes de assinatura, estado, repetição e acesso; tela de configuração ausente | Credenciais de teste e sessão/webhook remoto ainda não validados |
| 04 Quadro de tarefas | [task-board](../projects/task-board) | 2 testes, CRUD, arrastar/soltar, seletor e reload | Persistência somente no navegador |
| 05 API pública | [public-dashboard](../projects/public-dashboard) | Fonte Open-Meteo consultada, amostra, filtros e testes de transporte/adaptação | Previsão muda; amostra é fotografia explícita |
| 06 Site de negócio | [booking](../projects/booking) | Formulário com destino local, identidade preservada, medição HTTP | Medição não é Lighthouse nem nota de produção |
| 07 Hábitos | [habits](../projects/habits) | 2 testes; servidor desligado, reload, fila de 3 ações e reconexão | Android físico/instalação não verificados |
| 08 Caminhadas | [walks](../projects/walks) | 2 testes; percurso fictício, pausa, 27 m/50 s, histórico offline | GPS real, recusa no aparelho e instalação Android pendentes |
| 09 Compras compartilhadas | [shared-shopping](../projects/shared-shopping) | 2 testes; dois clientes, conflito 409, revisão e marcação | Aviso real/Android pendentes; notificação somente com página aberta, sem Web Push |
| 10 Limpeza de planilhas | [sheet-cleaner](../projects/sheet-cleaner) | 3 testes; CSV/TSV, prévia e exportação | Datas ambíguas exigem decisão explícita |
| 11 IBGE | [ibge-dashboard](../projects/ibge-dashboard) | Fonte oficial, três cidades, gráfico, filtro e amostra | Censo 2022; não estimativa atual |
| 12 Carros usados | [car-estimator](../projects/car-estimator) | 2 testes; base licenciada, split 767/209, MAE USD 5.022,80 contra 9.755,43 | Estudo histórico dos EUA; não avaliação atual no Brasil |
| 13 XML para planilha | [invoice-importer](../projects/invoice-importer) | 3 testes; cinco e-mails sintéticos, validação, CSV e relatório | Sem caixa real, OCR ou autenticação fiscal |
| 14 Classificador | [review-classifier](../projects/review-classifier) | 2 testes; individual/lote, 19/24 frases sintéticas de avaliação corretas | Corpus pequeno; ironia/negação e erro documentados |
| 15 Busca semântica | [semantic-search](../projects/semantic-search) | 2 testes; importação, persistência, reconstrução, TF-IDF/LSA | Coleção pequena; ambas abordagens acertaram top 1 em 4/6 consultas fixas |

Os testes de agenda são compartilhados com a hospedagem existente; painéis compartilham seis testes de transporte/adaptadores. O workflow `.github/workflows/verify.yml` executa as verificações disponíveis no CI, além das aplicações anteriores do repositório. A aba Actions registra resultado por commit; isso é distinto de teste em aparelho físico.

As [treze capturas](images/README.md) foram obtidas das aplicações reais em execução, com dados sintéticos ou amostras públicas identificadas. Não são mockups. A tentativa de configuração de viewport de 390 px nesta rodada mobile não alterou a largura efetiva do navegador; portanto não foi contada como validação física/mobile. Layout possui regras responsivas, mas a conferência no Android continua necessária.

Para completar integrações: configurar chaves Stripe **de teste** localmente conforme README, verificar sessão e webhook sem cobranças reais; conectar Android autorizado por USB, encaminhar portas 3007–3009, conferir cache/sincronização, conceder ou recusar GPS conscientemente e ativar notificações de teste. Nenhuma dessas permissões foi concedida automaticamente.
