# Referências oficiais consultadas em 04/12/2026

- [WhatsApp Business Platform — visão geral e exemplo de envio](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview/): endpoint Graph `/messages`, cabeçalho Bearer, template e idioma.
- [Criar endpoint de webhook](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/create-webhook-endpoint/): GET de verificação, HMAC-SHA256 no POST, HTTPS e assinatura de campos no painel.
- [Referência dos eventos de status](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/status/): IDs, timestamps, estados e `biz_opaque_callback_data`.
- [Eventos messages](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/): estrutura das notificações.
- [Versões Graph API](https://developers.facebook.com/docs/graph-api/changelog/versions?locale=en_US): versão explícita configurável. O projeto inicia com v26.0; confirme compatibilidade com seu app ao homologar.

As regras de fila, política para resultados incertos, limites de payload, relatório e testes são decisões deste projeto. Não são garantias adicionais fornecidas pela Meta. Páginas e requisitos do provedor podem mudar; conferir os links antes de uma implantação real.
