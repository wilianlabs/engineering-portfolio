# Triagem de dados e revisão de processos

Extensão demonstrativa do estudo Barbosa Capital: organizar uma entrada tabular antes da revisão humana. JavaScript com adaptador para Google Apps Script, dados sintéticos e regras testáveis localmente. Não cria lançamentos nem acessa contas financeiras.

## Processo atual e proposto

```mermaid
flowchart LR
  subgraph AS_IS[Processo manual de referência]
    A[Receber tabela] --> B[Conferir cada linha] --> C[Comparar duplicidades] --> D[Revisar e registrar decisão]
  end
  subgraph TO_BE[Processo proposto]
    E[Entrada fictícia] --> F[Validar formato e valor]
    F --> G{Linha válida?}
    G -->|Não| H[Corrigir origem]
    G -->|Sim| I[Comparar identificador e conteúdo]
    I --> J[Classificar repetição ou conflito]
    I --> K[Fila de revisão humana]
    K --> L[Decisão do responsável, fora desta automação]
  end
```

O AS-IS é uma hipótese didática, não uma descrição de processo de cliente. Objetivo: tornar exceções explícitas e preservar o controle sobre a decisão final. Não há medição de economia de horas ou retorno financeiro.

## Regras e critérios de aceite

| Entrada | Resultado | Responsável pela próxima ação |
|---|---|---|
| Identificador válido, data real ISO e valor não zero com duas casas | PENDENTE_REVISAO; valor convertido para centavos | Revisor valida origem/categoria |
| Mesmo identificador e mesmo conteúdo no lote | DUPLICADO | Revisor confirma repetição |
| Mesmo identificador e conteúdo diferente | CONFLITO | Operação investiga origem |
| Data inexistente, valor inválido ou identificador indevido | INVALIDO | Solicitante corrige a origem |

O identificador de referência continua sendo a primeira linha válida do lote. Um conflito não substitui essa referência. A detecção é intralote: não há persistência entre execuções. Idempotência persistente do livro financeiro pertence ao módulo Python existente, não a esta planilha.

## Executar e verificar

```sh
node --test test-triage.cjs
```

O lote `synthetic.csv` deve gerar 2 linhas pendentes, 1 duplicada, 1 conflito e 2 inválidas. São resultados de demonstração, não indicadores de uma operação real. Os quatro testes cobrem valores, duplicidades/conflitos, entradas inválidas e repetibilidade sem mutação.

Para experimentar o adaptador: criar uma planilha **exclusiva de demonstração** chamada `DEMO-SINTETICA-TRIAGEM`; importar o CSV em `Entrada`, preservando as três colunas como texto; copiar `triage.js` para o editor Apps Script e executar `prepareDemoReview`. O script cria uma nova aba de relatório a cada execução, usa lock de documento e não altera a entrada nem decisões anteriores. Não há gatilho automático, envio de e-mail ou conexão externa. Revisar as permissões solicitadas pela plataforma antes de autorizar.

**Limite de validação:** regras executadas localmente em Node; o adaptador não foi executado/autorizado no Google Sheets nesta entrega. Integração em planilha é demonstração proposta, não implantação concluída. Não usar dados pessoais ou extratos reais.

## Backlog e acompanhamento

1. P0: executar o adaptador em planilha sintética e comparar com o lote de referência.
2. P1: adicionar registro explícito da decisão e responsável, sem automatizar aprovação.
3. P1: definir política de identificadores e deduplicação entre lotes antes de persistir.
4. P2: medir volume por estado e tempo de revisão apenas quando existir operação observada.

Para reportar um defeito: entrada sintética, regra esperada, resultado obtido, reprodução e evidência. Não colocar dados reais na issue. O módulo financeiro Python permanece independente e preserva seu fluxo de importação → revisão → conciliação.
