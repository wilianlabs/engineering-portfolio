# Validação da distribuição pública

## Ponte — WhatsApp Cloud API — 04/12/2026

17 testes Python aprovados, incluindo concorrência, HMAC, duplicidades, estados fora de ordem, retentativas limitadas, resultados incertos, callback antecipado, persistência e HTTP real em loopback. O teste HTTP exigiu permissão de loopback fora do sandbox; a repetição passou sem alteração para ocultar a restrição. Demonstração sintética gera relatório HTML local. Transporte Meta substituído nos testes; nenhum envio real, credencial Meta, telefone físico ou endpoint HTTPS público foi validado. [Escopo e reprodução](../projects/whatsapp-bridge/README.md).

## Ampliação Entre Folhas 2.0.0 — 04/12/2026

7 testes Node aprovados (agenda/contas/fila e regressão das reservas/React). Isolamento entre usuários, concorrência, versões, logout, persistência, deduplicação, recuperação de lease e limite de três tentativas verificados. Cadastro, criação e edição de visita conferidos no navegador, inclusive layout de uma coluna em largura de 390 px. Worker separado entregou mensagens na caixa local. Não houve envio de e-mail externo nem teste em aparelho Android.

[Relatórios e evidências](../projects/booking/docs/RELATORIO-TECNICO-DIDATICO.md) · [Medição HTTP local](../projects/booking/docs/http-measurement.json). Medição não equivale a renderização/Core Web Vitals. Versão local ampliada, sem novo deploy público.

## Atualização de 04/12/2026

- Build React concluído com React/React DOM 19.3.1 e esbuild 0.28.2, versões fixadas no lockfile.
- Reservas: 3 testes de topo aprovados, incluindo cliente HTTP da interface contra servidor real em memória; sucesso, conflito 409 e atualização de disponibilidade.
- Triagem tabular: 4 testes aprovados para valores, duplicidades, conflitos, entradas inválidas e repetibilidade; proteção contra interpretação de fórmulas na saída da planilha.
- Navegador: consulta de 2 noites, seleção, envio com dados fictícios, protocolo pendente de R$ 560 e nova consulta mostrando o quarto indisponível. Alteração de datas invalida os resultados anteriores; saída anterior à entrada foi bloqueada pelo formulário.
- Não foi executada autorização/integração no Google Sheets. O adaptador Apps Script é código demonstrativo com regras locais testadas.
- Os testes de Python/PWA abaixo são resultados históricos; a CI deste commit executa também essas suítes. Testes locais de build/loopback exigiram execução fora do sandbox.

O teste automatizado do cliente HTTP não é um teste E2E de React; a interação React foi conferida separadamente no navegador.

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
