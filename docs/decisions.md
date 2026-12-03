# Decisões técnicas para discutir

## 1. Reservas: SQLite com transação explícita

**Contexto:** projeto local, pequeno conjunto de quartos e regra de exclusão por período.

**Escolha:** `BEGIN IMMEDIATE` antes da checagem e inserção. A validação do frontend melhora o uso; o servidor e a transação decidem a gravação.

**Alternativa:** PostgreSQL com restrições de exclusão e coordenação entre instâncias para uma implantação distribuída. Isso exige outra estratégia operacional e testes de concorrência próprios.

**Consequência:** solução simples para demonstrar consistência local, com contenção de escrita e sem alegação de escala horizontal.

## 2. Finanças: centavos, histórico preservado e revisão

**Contexto:** diferenças de precisão ou duplicidades contaminam saldos e indicadores.

**Escolha:** valores em centavos inteiros; lançamentos balanceados; chaves idempotentes; correções por estorno; importação separada da contabilização.

**Alternativa:** ponto flutuante e atualização direta do saldo simplificam uma primeira tela, mas tornam rastreabilidade e reconciliação mais difíceis.

**Consequência:** mais regras e migrações, com histórico rastreável. Moedas diferentes são rejeitadas; câmbio não está implementado.

## 3. PWA: offline limitado ao shell público

**Contexto:** conteúdo autenticado e checkout não devem acabar em um cache genérico.

**Escolha:** lista explícita de recursos públicos; cache somente na instalação; navegação por rede; fallback genérico. Atualização sem substituir o worker no meio de uma sessão.

**Alternativa:** cache de páginas inteiras entrega mais disponibilidade offline, mas exigiria uma política completa de expiração, autorização, logout e conteúdo pago.

**Consequência:** login, aulas e pagamento continuam dependendo de rede. A perda de conectividade é comunicada sem prometer acesso offline aos cursos.
