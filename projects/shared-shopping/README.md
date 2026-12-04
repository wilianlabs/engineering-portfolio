# Em comum — lista de compras compartilhada

Projeto 09, versão 1.0.0. PWA demonstrativa com listas, compartilhamento por código, inclusão/edição/marcação de itens, sincronização e controle de versões. Node.js 24.18.0 e SQLite embutido, sem dependências npm.

```sh
cd projects/shared-shopping
npm start
# http://localhost:3009
npm test
```

Configuração opcional: `PORT=3009`, `DB_PATH=data/shopping.sqlite`. O servidor escuta apenas loopback. Bancos e códigos locais ficam fora do GitHub. Código publicado não equivale a demonstração hospedada.

## Usar e compartilhar

Informe um nome fictício, crie uma lista, adicione “Arroz / 1 kg”. Em “Abrir ou compartilhar”, mostre o código e transfira para outra pessoa conectada ao mesmo servidor. O código concede leitura/alteração de toda a lista; nomes são apelidos, sem identidade verificada ou conta. Não existe revogação individual, recuperação de chave ou publicação de listas por pesquisa.

Para simular dois participantes no computador: abra um cliente em `http://localhost:3009` e outro em `http://127.0.0.1:3009`. Esses endereços usam o mesmo servidor e armazenamentos locais separados. Copie o código pela interface. Edite o mesmo item nos dois: quem salva por último usando uma versão antiga recebe conflito, mantém seu rascunho e precisa carregar a versão atual antes de revisar e salvar novamente. A lista é consultada a cada 3 segundos com a página aberta.

## Notificações e Android

O botão “Ativar notificações neste dispositivo” solicita permissão. Se autorizadas e suportadas, `ServiceWorkerRegistration.showNotification` avisa sobre uma revisão feita por outro participante. Não notifica a abertura inicial nem a própria alteração. O código dessa decisão é testado; **permissão e entrega real no Android ainda não foram verificadas**.

Limite explícito: as atualizações são detectadas por consultas enquanto a página está aberta; não há servidor Web Push nem notificação com o aplicativo fechado. Navegadores podem suspender consultas com tela bloqueada ou em segundo plano. Várias mudanças entre consultas podem virar um único aviso; a última revisão identifica apenas o último participante.

Para teste físico, instale [Platform Tools oficiais](https://developer.android.com/tools/adb), conecte Android por USB e autorize depuração no próprio aparelho. Com o servidor no computador, use `adb reverse tcp:3009 tcp:3009` e abra `http://localhost:3009` no Chrome Android. Compartilhe o código com o cliente desktop; ative notificações somente se desejar, mantenha a página aberta e altere um item no desktop. Não é necessário expor porta à rede. A instalação da PWA e notificações dependem do navegador/sistema. [Encaminhamento local do Chrome](https://developer.chrome.com/docs/devtools/remote-debugging/local-server).

## Verificação e limites

Dois testes automatizados: isolamento por código, repetição idempotente, conflito com rollback, regra de notificação e chamada ao adaptador simulado. Dois clientes desktop verificaram criar/compartilhar, editar, conflito, recuperação da edição e marcação refletida em ambos. O exemplo terminou em revisão 5, item versão 4, “Arroz / 3 kg”, marcado por Pessoa B.

Esta lista exige servidor para alterações; não possui fila de escrita offline. O cache armazena apenas a interface. Operações de item tentam uma retransmissão com o mesmo ID em falha de rede, evitando duplicação; depois de duas falhas, atualize a lista antes de repetir manualmente, pois o resultado pode ser incerto. Não há remoção de itens/listas, criptografia do banco, autenticação individual, hospedagem pública ou backup. Use dados fictícios.

[Relatório técnico e didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Em comum em execução local](../../docs/images/shopping.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
