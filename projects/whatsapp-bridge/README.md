# Ponte — implantação com WhatsApp Cloud API

Uma aplicação Python para preparar mensagens de template, integrar com o endpoint oficial da Meta e acompanhar confirmações por webhook. O problema central é operacional: saber o que foi solicitado, o que a API aceitou, o que foi entregue e o que precisa de investigação.

**Estado do case:** código executável e 17 testes locais aprovados em 04/12/2026, incluindo servidor HTTP real em loopback. Transporte da Meta simulado nos testes. Envio e recebimento remotos com conta real **ainda não validados**. Não há cliente, vínculo com empresa contratante ou operação de produção atribuídos ao projeto.

## Experimentar em três comandos

Python 3.12+, apenas biblioteca padrão. Execute dentro desta pasta:

```sh
python -m unittest -v
python demo.py
python app.py --help
```

Abra `data/demo-report.html`. A demonstração cria um banco temporário separado, simula três mensagens e confirmações, repete eventos, apresenta um timeout e deixa uma solicitação na fila. Usa explicitamente configuração de demonstração, mesmo que haja variáveis de ambiente live no terminal. Nenhuma chamada externa é feita.

### Operação local passo a passo

```sh
python app.py enqueue --key onboarding-001 --to 15555550100 --template hello_world --language en_US --consent-ref synthetic-consent
python app.py worker
python app.py status
python app.py report
python app.py serve
```

O número acima é uma amostra fictícia. O padrão é `WA_MODE=demo`; o comando `worker` aceita a tarefa no transporte simulado, sem contato com a Meta. O listener atende `127.0.0.1:8787`, com `GET /health`, verificação `GET /webhook` e notificações `POST /webhook`. O listener nunca dispara mensagens automaticamente. O relatório HTML é uma fotografia local, não um painel em tempo real.

## O que foi implementado

| Necessidade de implantação | Comportamento demonstrado |
|---|---|
| Conectar um provedor oficial | Adaptador HTTPS para `graph.facebook.com/{version}/{phone_number_id}/messages`, token Bearer e templates sem parâmetros |
| Receber e autenticar eventos | Handshake com verify token; HMAC-SHA256 dos bytes originais; conta e número restritos à configuração |
| Evitar duplicação na operação | Chave idempotente local com conflito de conteúdo; eventos deduplicados por ID e estado |
| Explicar o andamento | Fila SQLite, aceite separado de entrega, eventos `sent`, `delivered`, `read`, `failed` e correlação por ID opaco |
| Tratar falhas sem repetir cegamente | HTTP 429 recebe até três tentativas com intervalo crescente; timeout, 5xx e resposta ambígua ficam para conferência |
| Receber mensagens | Registra ID e timestamp de entrada; não armazena remetente, nome ou corpo recebido e não responde automaticamente |
| Apoiar suporte e treinamento | Relatório local sem destinatários, roteiro de implantação, cenários de diagnóstico e documentação por módulo |

```mermaid
flowchart LR
    O[Operador: enqueue] --> Q[(SQLite: outbox)]
    Q --> W[Worker: uma solicitação]
    W --> A[WhatsApp Cloud API]
    A --> H[Webhook: autenticar e validar]
    H --> E[(Eventos deduplicados)]
    E --> Q
    Q --> R[Relatório local]
    W --> U[Resultado incerto: conferência]
```

## Habilitar o modo real

Siga o [roteiro de implantação](docs/IMPLANTACAO.md). São necessários app e ativos WhatsApp próprios, token com permissão aplicável, WABA ID, phone number ID, app secret, verify token, destinatário de teste autorizado e template disponível/aprovado para esse número. Guarde credenciais no ambiente; `.env.example` é referência, **não é carregado automaticamente**.

`enqueue` não transmite. `worker --allow-live` transmite **uma** solicitação elegível somente quando `WA_MODE=live` está configurado e o destinatário está na lista permitida. Um registro opaco de consentimento é obrigatório; o programa não prova nem coleta esse consentimento. Revise destinatário e template antes de executar. Use banco separado para demo e live; o programa verifica essa separação.

O aplicativo usa versão explícita `v26.0` como configuração inicial, não como promessa de versão mais recente. Confirme a versão admitida no seu app antes de homologar.

## Limites importantes do resultado

- Não há teste com Meta, telefone físico, certificado público ou cobrança real neste case. Um ID simulado não comprova entrega de WhatsApp.
- Idempotência é local. `biz_opaque_callback_data` correlaciona o webhook; não é uma garantia de deduplicação da API. O serviço não promete exactly-once na fronteira de rede.
- Templates suportados nesta versão: sem componentes/parâmetros. Não há mensagens livres, mídia, campanhas, chatbot, gestão de templates ou Embedded Signup.
- HTTP 200 com `wamid` significa aceite da API. Entrega/leitura dependem de eventos posteriores; falhas permanecem visíveis.
- O webhook mantém metadados mínimos, não um arquivo completo de conversas. Campos/eventos não suportados são ignorados. Bancos contêm números de destino e referências de consentimento; são privados, não criptografados pelo programa e excluídos do Git.
- Servidor da biblioteca padrão serve ao case e à homologação controlada. Para produção: servidor de aplicação adequado, proxy HTTPS com limites, gestão de segredos, autenticação administrativa, retenção, backup, monitoramento, controle de acesso e revisão de carga. Não exponha esta pasta com servidor de arquivos quando houver banco real.
- Não há reenvio automático de operações incertas nem comando que apague essa evidência. Investigue primeiro; se decidir reenviar, use nova solicitação consciente do risco de duplicidade.

[Como o código funciona](docs/ARQUITETURA.md) · [Implantação e suporte](docs/IMPLANTACAO.md) · [Fontes oficiais](docs/FONTES.md)
