# Processamento em segundo plano

Uma fila persistente registra tarefas para execução posterior. O produtor responde à solicitação sem esperar o envio da mensagem. Um worker consome tarefas e processa e-mails em segundo plano.

Se o envio falhar, a tarefa pode ser tentada novamente com limite de tentativas. A idempotência evita repetir efeitos quando uma mensagem reaparece. Um identificador único distingue repetição de uma nova operação.
