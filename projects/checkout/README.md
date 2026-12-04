# Oficina — laboratório de Checkout

Projeto 03, versão 1.0.0. Catálogo fictício, criação de Checkout Session **somente teste**, pedido persistente e confirmação por webhook assinado. Preço calculado no servidor, idempotência por tentativa e evento, isolamento de consulta por cookie de visitante. Sem entrega comercial e sem cobrança real.

```sh
cd projects/checkout
npm ci
npm test
npm start
# http://localhost:3003
```

Node 24.18+, SQLite incorporado e SDK oficial `stripe@23.2.0` com lockfile. A versão padrão de API do SDK instalado é `2026-11-18.endive`, conferida em `node_modules/stripe/esm/apiVersion.js`. Não há chave pública necessária ao redirecionamento hospedado.

Sem credenciais, a aplicação mostra catálogo e pendência com botão desativado. **Quatro testes locais passaram**, inclusive assinatura gerada pelo SDK, HTTP, persistência e acesso por outro visitante. São testes sintéticos; **nenhuma sessão ou pagamento foi validado no Stripe remoto**.

Para validar a integração depois de configurar uma conta de teste:

1. Copie `.env.example` para `.env`, mantenha-o local e configure `STRIPE_SECRET_KEY=sk_test_...`. Chaves live são recusadas.
2. Na [CLI oficial Stripe](https://docs.stripe.com/stripe-cli), autenticada no ambiente de teste, execute `stripe listen --forward-to localhost:3003/webhook`. Copie o segredo de assinatura mostrado para `STRIPE_WEBHOOK_SECRET` local. Não publique nem envie credenciais no chat.
3. Reinicie `npm start`, abra o catálogo e crie uma sessão. Use somente [dados de teste Stripe](https://docs.stripe.com/testing) no formulário hospedado. Não forneça cartão real.
4. Volte ao pedido e clique Atualizar estado depois que o webhook chegar. Retorno/sucesso de navegação não altera pagamento. Confira reenvio do mesmo evento e mantenha a conta em modo teste.

`BASE_URL` precisa ser a origem localhost da porta configurada. `DB_PATH` define o banco local. Cookie HttpOnly/SameSite=Strict identifica o visitante por sete dias; perder o cookie impede consultar seus pedidos. Trata-se de identidade anônima de demonstração, não uma conta de usuário. A aba conserva a tentativa em sessionStorage; abrir nova sessão de navegador inicia outra tentativa. Não apague tentativas para contornar falhas: investigue pedidos existentes antes de repetir.

Eventos tratados: `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`. O segredo deve corresponder ao destino/CLI usados e ao ambiente de teste. Não há reembolso, assinatura, estoque, recuperação de conta ou reconciliação automática. [Relatório didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Oficina — laboratório de Checkout em execução local](../../docs/images/checkout.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
