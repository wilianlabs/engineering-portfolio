# Confirmação de pagamento

Um pedido aguarda confirmação assinada do provedor de pagamento. Voltar da página de checkout não prova pagamento. O webhook validado associa sessão, moeda e valor ao pedido correto.

Eventos repetidos não devem duplicar uma entrega. O identificador do evento é registrado junto da alteração de estado. Um pedido pago permanece pago mesmo que uma notificação antiga de falha chegue depois.
