# Linha clara — limpeza de planilhas

Projeto 10, versão **1.0.0**. Python 3.12, biblioteca padrão, interface web local e CLI. Importa CSV/TSV UTF-8, mostra prévia, normaliza com regras explícitas e exporta CSV revisado, trilha de alterações e relatório JSON. Não modifica a origem nem remove duplicatas silenciosamente.

```sh
cd projects/sheet-cleaner
python -m unittest -v
python server.py
# http://localhost:3010
```

Sem pip install. Configuração opcional: PORT (3010). No navegador, use o exemplo ou selecione arquivo de até 1 MB. Cabeçalhos obrigatórios: `id,nome,data,valor`; outras colunas são preservadas. Selecione separador, política de datas e formato decimal. A prévia limita a tabela a 200 registros; exportações incluem todos, até 5.000.

CLI:

```sh
python cleaner.py sample.csv --out data/minha-revisao
python cleaner.py sample.csv --out data/revisao-dmy --dates dmy
# Para TSV: --delimiter tab; para ponto decimal: --decimal dot
```

A saída não pode sobrescrever arquivos existentes nem a origem. `data/` é ignorada pelo Git. Política padrão deixa datas como 03/04/2026 para revisão. Confirmar DMY converte em 2026-04-03. Valores Brasil usam vírgula decimal; valores com ponto exigem política dot. Nenhum arredondamento silencioso de três casas.

Exemplo padrão: 2 OK, 1 duplicado, 1 conflito, 1 revisão e 1 inválido. Três testes aprovados; prévia e download real verificados no navegador. Células/cabeçalhos que possam iniciar fórmula recebem apóstrofo no CSV. Isso inclui valores negativos, exportados como texto: revise o tipo antes de cálculos em outra ferramenta.

Não lê XLSX, macros, imagens ou formatos proprietários. Não é deduplicação aproximada de pessoas nem validação contábil. Nome em title case pode alterar siglas; confira a trilha. Os dados ficam no servidor local e no navegador, sem integração externa.

[Relatório técnico e didático](docs/RELATORIO-TECNICO-DIDATICO.md) · [Amostra sintética](sample.csv). Aplicação local; sem deploy público.

## Captura real

![Linha clara em execução local](../../docs/images/sheet-cleaner.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
