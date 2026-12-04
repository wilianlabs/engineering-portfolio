# Ponte — leitura técnica do case

## Responsabilidade de cada parte

| Arquivo | Papel | Decisão |
|---|---|---|
| `config.py` | Lê e valida ambiente, modo, versão e ativos | Segredos fora do código; valores de demonstração recusados no modo real |
| `client.py` | Monta template e envia POST HTTPS oficial | Host fixo, TLS verificado, redirects recusados, timeout e sem impressão de resposta bruta |
| `store.py` | Persiste solicitações e eventos, seleciona trabalho e reconcilia estados | Transações SQLite; chamada externa fora da transação; banco vinculado ao modo/conta/número |
| `webhook.py` | Expõe GET/POST, autentica e transforma eventos | Assina bytes antes de interpretar JSON; grava antes de responder 200; máximo 256 KiB |
| `report.py` | Produz HTML da operação | Sem destinatário, corpo ou token; escape de texto; relatório estático |
| `app.py` | CLI do operador | Preparação separada do envio; worker processa no máximo uma tarefa |
| `demo.py` | Reproduz cenários sintéticos | Não lê credenciais reais; banco temporário e transporte local |
| `test_bridge.py` | Exercita regras e fronteiras HTTP | Rede da Meta substituída; webhook também testado com servidor local real |

## Da solicitação ao aceite

`enqueue` recebe um ID de operação, destinatário, template, idioma e referência opaca de consentimento. O hash dos campos detecta reutilização indevida do ID. Duas execuções com conteúdo igual retornam a mesma tarefa; conteúdo diferente causa erro, sem alterar a primeira solicitação.

`BEGIN IMMEDIATE` serializa a seleção da próxima tarefa. O worker grava `sending` e incrementa tentativas antes de liberar o banco. Assim, outro worker não pega a mesma tarefa. A rede fica fora da transação para não manter o banco bloqueado durante a chamada externa.

Após o POST, um ID válido resulta em `accepted`. Essa palavra representa somente a resposta da API. O sistema aguarda evidência posterior de envio/entrega/leitura. Se o processo morre enquanto estava em `sending`, a execução posterior marca a tarefa como `uncertain` após 60 segundos; não presume que seja seguro retransmitir.

## Falhas e retentativas

| Resultado | Estado | Próximo passo |
|---|---|---|
| Aceite com ID | accepted | Esperar webhook |
| HTTP 429 | retry | Nova tentativa após 60 s, depois 120 s; máximo três chamadas |
| HTTP 4xx diferente de 429 | failed | Corrigir configuração/destinatário/template; não repetir automaticamente |
| Timeout/erro de rede, 5xx, redirect ou sucesso inválido | uncertain | Investigar e reconciliar; pode ter ocorrido efeito externo |
| Exceção inesperada no adaptador | uncertain | Preservar solicitação e diagnosticar |

O backoff é uma política conservadora local, não um cálculo universal de quotas do provedor; não implementa rate limiter distribuído nem respeita cabeçalhos de quota/Retry-After. O worker não tem agendador embutido: o operador ou um scheduler controlado o executa novamente.

## Webhook e consistência

No handshake, o servidor compara o verify token e retorna o challenge. Esse token não substitui o app secret: no POST, a validação usa HMAC-SHA256 sobre o corpo original e comparação constante. Alterar até um espaço após assinar invalida a assinatura.

O parser percorre todas as entradas e mudanças, restringe WABA/número e valida os eventos suportados. Só depois de validar o lote faz a gravação transacional. Uma falha de armazenamento retorna 503; uma falha de formato retorna 400. Um evento válido repetido recebe 200 sem gerar um segundo registro.

A chave de entrada combina tipo e ID da mensagem. Para status, inclui também estado e timestamp. As entradas recebidas não guardam nomes, números nem conteúdo; somente identificadores/timestamps necessários ao caso. Na saída, o banco precisa preservar o destinatário para executar a tarefa e deve ser protegido como dado privado.

Na reconciliação, `read` prevalece sobre `delivered`, que prevalece sobre `failed`, que prevalece sobre `sent`. Essa é uma política explícita do case: uma confirmação positiva de leitura/entrega não desaparece por evento atrasado de menor evidência. O histórico de eventos é preservado. Um status desconhecido é ignorado, nunca convertido arbitrariamente em sucesso.

O callback pode chegar antes da resposta HTTP ou depois de um timeout. Seu ID de correlação permite associá-lo à tarefa sem depender do instante da resposta do POST. Também é possível associar pelo ID do provedor já conhecido. Mais de um ID do provedor correlacionado à mesma tarefa gera `correlation_conflict`, exigindo análise.

## O que os 17 testes demonstram

Isolamento demo/rede; idempotência e conflito; concorrência de produtores/workers; HMAC e JSON; duplicatas e estados fora de ordem; minimização de entrada e conta incorreta; lote inválido sem gravação parcial; status desconhecido; falha do banco sem ACK; contrato de envio com transporte substituído e bloqueios live; erros HTTP/redirect; limite e intervalo de tentativas; timeout reconciliado sem reenvio; callback antecipado; interrupção e persistência; validação/configuração/relatório sem segredos; handshake e POST pelo HTTP local com assinatura, tamanho e rotas.

Esses testes não certificam a plataforma Meta, infraestrutura pública, throughput, recuperação de desastre ou operação multiempresa. Não foi medido percentual de cobertura. Alterações nesses limites exigem novos testes correspondentes.
