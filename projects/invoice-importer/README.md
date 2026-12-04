# Notas em ordem

Projeto 13, versão 1.0.0. Lê e-mails locais `.eml`, extrai anexos XML de teste, valida campos, impede duplicação de notas e registra conflitos/falhas. Exporta planilha CSV, eventos JSON e relatório HTML. Os exemplos são inteiramente sintéticos e **não têm validade fiscal**.

```powershell
cd projects/invoice-importer
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest -v
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python importer.py data/inbox --out data/primeira-validacao
# Abra data/primeira-validacao/relatorio.html ou sirva só essa pasta:
python -m http.server 3013 --bind 127.0.0.1 --directory data/primeira-validacao
# http://localhost:3013/relatorio.html
```

Linux/macOS: use `.venv/bin/python` nos mesmos comandos. Python 3.12, `defusedxml==0.7.1`; sem OCR, credenciais ou serviço pago. `demo.py` cria cinco mensagens sem sobrescrever arquivos existentes. Para repetir a importação, use uma **nova** pasta `--out`: a base `data/invoices.sqlite` é mantida e notas repetidas não são reinseridas. `--db` permite escolher outra base de demonstração.

Resultado da primeira execução: uma nota importada de R$ 123,45, uma duplicada, um conflito de mesma chave, um total inválido e um anexo ignorado. Três testes passaram; relatório conferido no navegador em 04/12/2026. Dados gerados, bases e ambiente virtual ficam ignorados pelo Git; os exemplos são reproduzíveis pelo gerador incluído.

Escopo: subconjunto estrutural de XML com namespace NFe e `tpAmb=2`; não valida assinatura, XSD, autorização SEFAZ, chave fiscal ou tributos. Nome de anexo nunca vira caminho de extração. DTD/entidades externas são rejeitadas; tamanho de e-mail/XML é limitado. Notas com a mesma chave e dados divergentes exigem revisão: o original é preservado. Não há acesso à caixa real nem leitura de PDF/OCR. Exportações são retratos do histórico acumulado; não atualização automática de uma planilha em nuvem.

[Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md) · [Parser MIME Python](https://docs.python.org/3.12/library/email.parser.html) · [Segurança XML](https://docs.python.org/3.12/library/xml.html#xml-vulnerabilities) · [defusedxml](https://pypi.org/project/defusedxml/).

## Captura real

![Notas em ordem em execução local](../../docs/images/invoice.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
