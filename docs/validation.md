# Validação da distribuição pública

Data: **02/12/2026**. Execução local em Windows, Node.js 24.18.0 e Python 3.12.

| Componente | Comando, dentro da pasta | Resultado |
|---|---|---|
| Reservas | `node --test test/*.test.js` | 2 aprovados |
| Núcleo financeiro | `python -m pytest tests/test_finance.py -q -p no:cacheprovider` | 31 aprovados; 8 avisos de depreciação do parser OFX |
| Service worker | `node --test tests/test-sw.cjs` | 10 aprovados |

Os testes financeiros foram executados com um ambiente Python existente e dependências compatíveis; a receita de instalação independente está em `projects/ledger/requirements.txt`. As execuções de CI verificam a instalação em ambiente limpo quando disponíveis.

A primeira tentativa do teste HTTP encontrou bloqueio de loopback no sandbox (`EACCES`). A repetição autorizada fora desse bloqueio aprovou os dois testes. Não houve mudança de código para ocultar o erro.

As capturas da pousada são imagens reais da demonstração local anterior, com indicação de negócio e dados fictícios. Não representam clientes, receita ou uma implantação pública atual. Os testes da PWA usam rede simulada e não fazem alterações no site Oficora.

## Higiene da publicação

Seleção explícita de arquivos de código, testes e documentação. Nenhuma base operacional, `.env`, credencial, documento de identificação, extrato real ou registro hospitalar faz parte desta distribuição. O módulo financeiro foi ajustado para não ler variáveis de configuração operacional e usar banco padrão em memória.

## Interpretação

43 casos aprovados são uma evidência delimitada, não uma certificação de segurança, cobertura total, disponibilidade ou prontidão de produção. Consulte os limites em cada README.
