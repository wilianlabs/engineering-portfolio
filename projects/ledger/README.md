# Barbosa Capital · Integridade financeira e importação de dados

**Extração demonstrativa do núcleo contábil**, independente da aplicação operacional. Python, SQLAlchemy, Alembic, SQL e SQLite. Somente dados fictícios. Não inclui a interface React ou API FastAPI da aplicação de origem.

Extensão de processos: [triagem tabular e revisão humana](process-automation). Contém fluxos AS-IS/TO-BE, critérios de aceite, lote fictício, regras JavaScript testadas e adaptador de demonstração para Google Apps Script. A integração Google Sheets ainda requer validação na plataforma; não é implantação concluída.

## Problema

Importar o mesmo arquivo duas vezes, somar dinheiro com ponto flutuante ou contar pagamento de cartão como nova despesa altera indicadores de negócio. Este módulo trata esses riscos antes da visualização dos dados.

```mermaid
flowchart LR
  A[CSV / OFX sintético] --> B[Validação e normalização]
  B --> C[Identificação de duplicidades]
  C --> D[Área de revisão]
  D --> E[Conciliação explícita]
  E --> F[Livro de partidas balanceadas]
  F --> G[Saldos calculados com SQL]
  F --> H[Auditoria e estornos]
```

## Evidências técnicas

- `ledger.money`: recebe texto decimal, rejeita float, valores não finitos e precisão excedente; armazena centavos inteiros.
- `ledger.post`: exige partidas que somem zero e chave idempotente; repetir a chave com outro conteúdo é erro.
- Migrações 001/002: proteções no banco contra edição do histórico e lançamentos inválidos.
- `importers/statements.py`: perfis CSV, valores localizados e leitura OFX; nomes de instituições são modelos de formato, não integrações homologadas.
- `import_service.py`: importar não contabiliza automaticamente; conciliar exige conta e valor compatíveis.
- `tests/test_finance.py`: 31 casos incluindo parametrizações, com bancos temporários e fixtures sintéticas.

## Rodar em poucos minutos

```sh
python -m venv .venv
# Ative o ambiente, conforme seu sistema operacional.
python -m pip install -r requirements.txt
python -m pytest -q
python demo.py
```

A demonstração usa banco em memória, cria contas fictícias, importa um CSV sintético, mostra saldo antes e depois da conciliação e repete a importação. Não lê `.env`, não usa credenciais e não acessa bancos reais.

## Limites da extração

Validação publicada em SQLite. Scripts de migração PostgreSQL estão incluídos como fonte, mas esta extração não recebeu teste de integração PostgreSQL. O módulo não é produto financeiro pronto para uso, não realiza transações bancárias e não produz recomendações de investimento. Modelos adicionais da aplicação original permanecem no arquivo de modelos, mas não fazem parte da demonstração nem das migrações 001/002.

Os avisos de depreciação observados vêm de `ofxparse`/BeautifulSoup. Atualização ou substituição do parser exige revalidar os casos OFX.
