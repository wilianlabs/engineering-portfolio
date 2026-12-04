# Entre documentos — busca lexical e semântica latente

Projeto 15, versão 1.0.0. Importa texto local, divide em trechos, indexa e compara TF-IDF lexical com LSA/SVD. Resultados mostram origem, trecho e similaridade. Sem modelo de linguagem remoto, GPU, geração de respostas ou conhecimento fora da coleção.

```sh
cd projects/semantic-search
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python server.py
# http://localhost:3015
# Reproduzir comparação na coleção inicial:
python search.py
```

Python 3.12, NumPy 2.5.3; porta opcional `PORT`. Oito documentos autorais de demonstração geram 16 trechos e seis dimensões latentes. Cole um texto/Markdown no formulário de importação para acrescentar documentos. O índice e os textos importados ficam em `data/store.json`, ignorado pelo Git. Reconstruir inclui os documentos atuais e preserva as importações; reiniciar também reconstrói a partir delas. Use somente exemplos fictícios.

Experimente **resgatar excluídos**: a busca lexical encontra o glossário; a LSA também recupera os trechos de backup, que não contêm essas duas palavras. O glossário aproxima os vocabulários na coleção. A LSA pode igualmente trazer trechos pouco pertinentes: similaridade não é garantia de relevância. Nas seis consultas didáticas fixas de `evaluation.json`, ambos os métodos acertaram o documento esperado em primeiro lugar em 4/6 casos; não houve ganho de top-1.

Dois testes aprovados. No navegador, foram verificados comparação, ausência de termos, importação, nova busca e reconstrução. Persistência do texto importado conferida no arquivo local. Captura visual inspecionada, screenshot exportado ainda pendente. Sem Android físico ou demo online. [Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Entre documentos em execução local](../../docs/images/semantic.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
