# Ritmo — hábitos com sincronização offline

Projeto 07, versão 1.0.0. PWA demonstrativa: cadastrar/renomear/excluir hábitos, registrar dias, consultar histórico e sincronizar uma fila persistente com SQLite. Não requer serviços pagos ou dependências npm.

## Executar

Node.js 24.18.0 ou compatível com `node:sqlite`:

```sh
cd projects/habits
npm start
# http://localhost:3007
npm test
```

Configuração opcional por ambiente: `PORT=3007` e `DB_PATH=data/habits.sqlite` (padrões). O processo escuta somente loopback. O banco em `data/` não é versionado. Não é uma demo hospedada.

Crie “Ler por vinte minutos”, marque o dia e use o seletor para consultar outros dias. “Pausar sincronização” permite experimentar a fila. Para testar sem servidor: abra uma vez com conexão, aguarde o registro do service worker, recarregue; desligue o processo, recarregue e edite; reinicie o servidor e clique em “Sincronizar agora”. As operações confirmadas saem da fila. A primeira visita precisa do servidor.

Em “Usar o mesmo espaço em outro dispositivo”, copie o código para outro navegador conectado ao **mesmo servidor**. Quem conhece esse código controla o espaço; use apenas dados fictícios. Não há conta, recuperação ou revogação individual. `localhost` e `127.0.0.1` são armazenamentos distintos e podem simular dois clientes no computador. O código fica no navegador; o banco guarda somente seu hash.

## Conflitos e limites

A última operação recebida pelo servidor vence **no mesmo campo/dia**. Dias diferentes são preservados. Uma exclusão cria marca definitiva; alterações atrasadas não reativam o hábito. IDs de operação impedem reaplicação de uma retransmissão. A fila comporta 200 operações; lotes têm até 100. Sincronização ocorre na abertura, a cada 15 segundos, no evento `online` e por botão, enquanto a aplicação está aberta. Não há execução garantida em segundo plano.

Limpar os dados do navegador perde código e operações ainda não sincronizadas. Não há criptografia do banco, cadastro de usuários ou infraestrutura de produção. Não guardar dados sensíveis nesta demonstração.

## Android e verificações

Escolha PWA para reutilizar JavaScript e dispensar SDK nativo pesado no i5/16 GB. Navegador desktop verificado: criação, marcação, abertura com servidor desligado, persistência de três operações e posterior sincronização com fila zerada. Dois testes automatizados cobrem isolamento, repetição, conflitos, exclusão, rollback e alteração durante resposta em trânsito.

Android físico, instalação e dois aparelhos reais **ainda não verificados**. Para testar sem expor a rede: instale [Platform Tools oficiais](https://developer.android.com/tools/adb), habilite depuração USB no aparelho e autorize seu computador; execute `adb reverse tcp:3007 tcp:3007`. Abra `http://localhost:3007` no Chrome Android. O servidor precisa permanecer aberto no computador. Consulte [encaminhamento local do Chrome](https://developer.chrome.com/docs/devtools/remote-debugging/local-server). A opção de adicionar/instalar depende do navegador; não foi validada aqui.

[Relatório técnico e didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Ritmo em execução local](../../docs/images/habits.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
