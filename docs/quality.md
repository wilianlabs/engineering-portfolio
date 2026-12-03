# QA orientado a riscos

| Risco de negócio | Cenário verificável | Resultado esperado | Fonte |
|---|---|---|---|
| Dupla reserva | Duas requisições HTTP simultâneas | Uma criada, outra rejeitada com 409 | booking/test/flow.test.js |
| Perda de disponibilidade | Cancelar, bloquear e tentar reativar | Respeitar bloqueio; permitir após removê-lo | booking/test/flow.test.js |
| Perda de dados | Reiniciar a aplicação | Reservas persistem, sessão antiga não | booking/test/flow.test.js |
| Acesso indevido | Consultar administração sem sessão | 401 | booking/test/flow.test.js |
| Indicador incorreto | Compra e pagamento de cartão | Despesa contada uma vez | ledger/tests/test_finance.py |
| Duplicidade financeira | Repetir chave ou arquivo | Reutilização consistente ou rejeição | ledger/tests/test_finance.py |
| Alteração do histórico | UPDATE/DELETE de lançamentos selados | Banco rejeita | ledger/tests/test_finance.py |
| Vazamento no cache | Resposta privada na instalação | Instalação falha sem gravá-la | pwa/tests/test-sw.cjs |
| Download corrompido | Navegação em rota de arquivo | Worker não substitui arquivo por HTML | pwa/tests/test-sw.cjs |
| Exposição de parâmetros | Falha de rede em URL privada | Página genérica sem URL/token | pwa/tests/test-sw.cjs |

## O que ainda merece expansão

Testes de acessibilidade e interface automatizados para a pousada; carga e concorrência entre múltiplos processos; integração PostgreSQL da extração financeira; matriz real de navegadores e atualização PWA. Não há percentual de cobertura medido nem teste de carga nesta entrega.

Os testes atuais usam Node Test Runner e pytest. Não constituem evidência de Selenium, JMeter, Java, C# ou Power BI.
