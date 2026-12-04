# Linha clara — relatório técnico e didático

Projeto 10, versão **1.0.0**, 04/12/2026. Leia com o código do mesmo commit. O objetivo é revisar uma planilha exportada como texto, mantendo a origem e tornando cada decisão verificável.

## Uso, conceitos e organização

Execute `python server.py` e abra http://localhost:3010. Carregue a amostra, confira regras e gere a prévia. Veja contagem por estado, valores propostos e trilha antes/depois. Baixe CSV revisado, alterações ou JSON. A mudança de entrada/política invalida resultados antigos e desabilita downloads até nova prévia.

Conceitos: parsing, normalização, validação, precisão decimal, detecção de duplicidade, proveniência, funções puras, HTTP/JSON e separação entre processo automático e revisão humana. Na instrumentação, é importante separar sinal bruto, calibração e decisão de aceitabilidade; aqui mantemos uma distinção semelhante entre texto original, transformação e estado de revisão.

```text
projects/sheet-cleaner/
  cleaner.py                regras, preview, geração de CSV e CLI
  server.py                 HTTP em loopback; valida origem, limites e formato JSON
  sample.csv                seis linhas fictícias e casos adversos
  test_cleaner.py           três cenários de testes com várias asserções
  public/index.html         entrada, seletores, resumo e tabelas
  public/style.css          duas colunas, responsividade e estados visuais
  public/app.js             leitura File, chamada HTTP, prévia e downloads
  docs/RELATORIO-TECNICO-DIDATICO.md este relatório
  data/                     saídas locais da CLI, não versionadas
```

## Modelo e regras reais

Entrada: cabeçalho único com id/nome/data/valor e colunas adicionais opcionais. Cabeçalhos são normalizados para minúsculas, com espaços uniformes. `registro`, `estado`, `observacoes` são reservados para saída. CSV/TSV é interpretado com csv.reader, não com split: valores entre aspas podem conter delimitadores. O número registro é a posição lógica do registro CSV, incluindo cabeçalho; não é necessariamente a linha física quando há campos multilinha.

`text` aplica Unicode NFKC e uniformiza espaços. ID vira maiúsculo, nome usa title case. Isso resolve diferenças de escrita simples, sem afirmar equivalência semântica de nomes. `normalize_date` aceita ISO e DD/MM/AAAA; verifica calendário. Em modo review, dia e mês até 12 e diferentes são ambíguos e ficam intactos, com aviso. A política dmy é uma escolha explícita do operador. Datas impossíveis permanecem com aviso em português.

`normalize_amount` valida formato antes de usar Decimal. Brasil permite agrupamento de milhares com ponto e decimal com vírgula; dot permite ponto decimal sem agrupamento. Até duas casas; valores incompatíveis, NaN e infinito são rejeitados, sem arredondamento automático. Limite demonstrativo de magnitude: 999.999.999.999,99.

`preview` mantém a primeira assinatura de cada ID e compara conteúdo normalizado. Igual vira DUPLICADO; diferente vira CONFLITO. Registros com campos obrigatórios ausentes/ID inválido são INVALIDO; demais avisos geram REVISAO. Nada é removido. Duplicidade/conflito pode coexistir com aviso de data/valor; o estado principal não elimina as observações. Linhas completamente vazias são ignoradas; isso está restrito a registros sem conteúdo.

Saída: version, SHA-256 do texto recebido, policies, summary, rows, changes, cleaned_csv e changes_csv. Changes lista registro, coluna, antes, depois e regra, incluindo normalização de cabeçalho e prefixo seguro. O hash identifica o texto processado, não é certificado de autenticidade nem necessariamente hash dos bytes do arquivo com BOM.

## Operação completa e responsabilidades

```mermaid
flowchart LR
  A[Arquivo UTF-8 ou texto] --> B[Políticas explícitas]
  B --> C[POST api/preview]
  C --> D[Parsing e validação estrutural]
  D --> E[Normalização por campo]
  E --> F[Duplicidade, conflito e avisos]
  F --> G[Prévia e trilha antes/depois]
  G --> H[Exportação escolhida pelo usuário]
```

`app.js` lê o File escolhido ou sample.csv. Antes do pedido, invalida o resultado e registra uma cópia das regras. Após a resposta, compara com a entrada atual; se o usuário mudou algo enquanto aguardava, descarta o resultado antigo. Renderiza valores com textContent. `table` mostra até 200 registros para não travar a página; o relatório contém todas as linhas.

`server.py/Handler` aceita GET apenas para arquivos conhecidos. POST /api/preview exige JSON, cabeçalho `X-Requested-With: sheet-cleaner`, Host e Origin locais. Limite de requisição: 2 MB; limite do texto CSV: 1 MB; máximo de 5.000 registros. O corpo recebido é processado em memória e não é gravado como upload. Sem autenticação: acesso é somente loopback, para demonstração individual.

`csv_output` usa DictWriter e aplica safe_cell inclusive aos cabeçalhos. Texto iniciado por =, +, - ou @ recebe apóstrofo, impedindo interpretação direta como fórmula em planilhas usuais. Os negativos são exportados como texto protegido; isso é intencional e aparece na trilha. O JSON mantém valores normalizados sem esse prefixo de exportação.

```python
# cleaner.py: a preservação é estrutural; não abrimos a origem para escrita.
result = preview(args.source.read_text(encoding='utf-8-sig'), ...)
with path.open('x', encoding='utf-8', newline='') as stream:
    stream.write(data)  # modo exclusivo recusa arquivo de saída existente
```

## Execução, testes e diagnóstico

Python 3.12, sem bibliotecas adicionais. `python -m unittest -v`; `python server.py`; ou CLI do README. A CLI exige --out e recusa saídas já existentes. Não existe banco, migração ou segredo. PORT pode ser alterada por ambiente. Use a mesma porta no navegador.

Três testes aprovados em 04/12/2026: amostra com resultados esperados e origem inalterada; políticas explícitas/TSV/datas impossíveis/NaN/casas excessivas; estruturas inválidas, vazio e proteção de cabeçalho que parece fórmula. A exportação CLI foi executada em data/primeira-validacao e gerou os três arquivos.

No navegador, amostra padrão gerou seis registros e onze alterações; modo DMY converteu 03/04/2026 em 2026-04-03, gerando doze alterações e três OK. Download normalizado.csv foi executado e seu conteúdo lido: seis registros, revisão de data aplicada e prefixos em fórmula/negativo. A mensagem de data inexistente foi traduzida depois da inspeção e os testes repetidos com sucesso.

Se campos aparecem deslocados, confira o separador e aspas. Se a data continuar igual, leia observações e política, não force conversão por suposição. Se o valor 1.00 falhar em Brasil, selecione dot quando esse for o formato real. Se houver 403, abra a página pelo próprio servidor. Se a CLI recusar saída existente, escolha outra pasta; não sobrescreva a auditoria anterior.

## Decisões, limites e alternativas

Reaproveitamos conceitos de triagem/ledger, sem depender do livro financeiro. CSV/TSV e biblioteca padrão reduzem instalação e custo no computador informado. pandas/openpyxl seriam úteis para XLSX e operações maiores, mas não são necessários ao escopo de texto tabular. Não houve OCR, acesso a nuvem ou leitura de caixa postal.

Não há XLSX, fórmulas executáveis, reconhecimento de formatos regionais arbitrários, fusão aproximada de pessoas ou aprovação automática. title case pode mudar siglas; o operador deve revisar. A duplicidade é somente no lote, não entre sessões. Relatórios contêm entrada original antes/depois e devem ser tratados com cuidado se o exemplo for adaptado para dados reais. O servidor local não foi homologado para internet.

## Estudo, glossário e exercícios

Leia sample.csv → normalize_date/normalize_amount → preview → csv_output → test_cleaner.py → Handler → app.js.

**Parsing:** interpretar estrutura; **normalização:** tornar representação consistente; **Decimal:** número decimal preciso; **assinatura:** conteúdo usado na comparação; **proveniência:** vínculo com origem e regras; **CSV injection:** célula interpretada como comando/fórmula; **ambiguidade:** mais de uma interpretação possível sem contexto.

1. Acrescentar formato de data DD-MM-AAAA sem aceitar datas impossíveis.
2. Tornar a normalização do nome opcional, preservando siglas.
3. Exportar somente OK em arquivo adicional, preservando relatório completo.
4. Introduzir persistência de IDs para detectar duplicidade entre lotes.

### Orientação de solução

1. Adicionar regex explícita e construir date; não usar parser que adivinhe ordem.
2. Criar opção validada na API/CLI e incluir em policies; testar nome original e formatado.
3. Filtrar uma cópia de rows; nunca substituir rows ou apagar exceções. Exibir contagens do subconjunto.
4. Definir escopo/chave de negócio e transação antes de inserir; conflito entre fontes deve exigir revisão, não atualizar registro anterior silenciosamente.

Perguntas: por que uma planilha “limpa” ainda contém duplicados? Onde fica registrada a escolha DMY? Por que não usar float para valor? Qual a diferença entre o CSV protegido e o JSON normalizado? Como comprovar que o original não foi alterado?

Fontes consultadas: [Python csv](https://docs.python.org/3.12/library/csv.html) e [Python Decimal](https://docs.python.org/3.12/library/decimal.html).
