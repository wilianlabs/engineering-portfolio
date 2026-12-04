# Roteiro de implantação e diagnóstico

## Homologação controlada

1. Execute os testes e a demonstração local; leia os limites do README.
2. No seu ambiente Meta, prepare um app com WhatsApp, seus IDs WABA/phone number e um token com `whatsapp_business_messaging` para envio. Confirme requisitos atuais de permissão e acesso dos ativos na documentação oficial.
3. Use um destinatário de teste autorizado e um template sem parâmetros disponível no seu ambiente. `hello_world/en_US` é uma referência comum do fluxo de teste, não garantia de disponibilidade em qualquer conta.
4. Defina `WA_MODE=live`, `WA_API_VERSION`, `WA_PHONE_NUMBER_ID`, `WA_WABA_ID`, `WA_ACCESS_TOKEN`, `WA_APP_SECRET`, `WA_VERIFY_TOKEN`, `WA_ALLOWED_RECIPIENTS` e `WA_DB`. Token e segredos devem vir de armazenamento seguro. Não cole credenciais em issues, README, screenshots ou comandos compartilhados. O verify token é um segredo escolhido por você, distinto do app secret.
5. Configure HTTPS público com certificado válido e um proxy para o listener privado. Exponha somente `/webhook` e, se necessário, um healthcheck restrito. A CLI e o banco não são endpoints públicos. Configure timeout, limite de corpo e taxa no proxy. O servidor de demonstração não substitui infraestrutura de produção.
6. No painel Meta, configure a callback URL terminada em `/webhook`, informe seu verify token e assine o campo `messages` da conta apropriada. Valide o desafio GET. Nunca desabilite TLS para resolver erro de certificado.
7. Registre consentimento real em um sistema apropriado e use apenas um identificador opaco em `--consent-ref`. Adicione o destinatário à allowlist (dígitos internacionais, separados por vírgula). O programa não administra consentimento/revogação; a lista deve ser revisada antes de cada sessão.
8. Enfileire uma única mensagem com `enqueue`, confirme configuração/destinatário/template e execute `worker --allow-live`. Isso realiza uma chamada externa e pode ter custo conforme conta/categoria. Não executado durante a criação deste case.
9. Observe `accepted` e o ID da resposta. Aguarde webhook `sent`/`delivered`/`read` quando aplicável. Confira no aparelho autorizado. Gere o relatório local e registre evidências sem dados pessoais.
10. Simule uma falha de configuração em ambiente de teste, verifique diagnóstico e restauração. Defina supervisão de worker, backup e retenção antes de uso continuado.

O aplicativo não faz login, cadastra número, cria conta, aceita termos nem concede permissões por você. Nenhuma credencial real é necessária para estudar o código e executar a demonstração.

## Matriz de suporte

| Sintoma | Verificação inicial | Ação orientada por evidência |
|---|---|---|
| Handshake 403 | Token/mode/challenge | Conferir o verify token do ambiente sem registrá-lo em logs |
| POST 401 | Assinatura e bytes | Conferir app secret e transformação de corpo no proxy |
| POST 400 | Estrutura/IDs/timestamp | Usar fixture sintética para reproduzir; não relaxar a assinatura |
| POST 503 | Disco, locks, permissões | Restaurar persistência; evento só deve ser reconhecido após commit |
| accepted sem entrega | Eventos da conta e ID da mensagem | Conferir assinatura de `messages`, HTTPS e associação de WABA/número |
| http_400/http_401/http_403 | Token, ativos, template | Diagnosticar no ambiente Meta; resposta bruta não é gravada neste case |
| http_429 | Limite do provedor | Respeitar pausa e orçamento local; revisar cadência antes de ampliar |
| transport_unknown/interrupted_send | Possível envio sem resposta | Aguardar callback correlacionado; não reenviar cegamente |
| correlation_conflict | IDs contraditórios | Inspecionar histórico privado e origem dos callbacks |

## Checklist de aceite do case

- [x] Testes sem credenciais externas, com HTTP em loopback.
- [x] Persistência, deduplicação, tratamento de concorrência e exceções.
- [x] Demonstração e relatório local reproduzíveis.
- [ ] Credenciais/ativos de teste configurados pelo responsável.
- [ ] Callback HTTPS verificado pela Meta.
- [ ] Template aceito pela API e evento remoto autenticado registrado.
- [ ] Recebimento verificado no telefone autorizado.
- [ ] Infraestrutura e controles operacionais de produção homologados.
