# Passo a passo — quadro de tarefas

Projeto 04 da ampliação. Aplicação pessoal com três colunas, criação/edição/exclusão, drag and drop, seletor acessível de etapa, contagem, estados vazios e persistência em localStorage. Dados ficam no navegador desta origem. Versão **1.0.0**.

## Executar

Node 24.18+ da linha 24; sem dependências, instalação de pacotes ou build.

```sh
cd projects/task-board
npm start
# http://localhost:3004
npm test
```

Configuração opcional: variável `PORT` (padrão 3004). Mudar host/porta muda a origem e, portanto, o armazenamento do navegador. Não abrir via file://. Nenhuma credencial necessária.

Comece com “Carregar exemplo” em um quadro vazio ou crie sua tarefa. Arraste o cartão para uma coluna ou use “Mover para”; o seletor também funciona com teclado. Editar abre diálogo com título e descrição. Excluir pede confirmação. Exportar baixa uma cópia JSON; esta versão não importa backups pela interface.

## Verificação e limites

Dois testes automatizados de topo verificam CRUD sem mutar entrada, colunas inválidas, IDs duplicados, serialização, arquivo corrompido e erro de quota. Navegador: exemplos, criação, movimento pelo seletor e por arrasto, recarga persistente, edição e exclusão confirmados. Em largura de 390 px, uma coluna e sem transbordamento horizontal observado. Não houve teste em dispositivo móvel real nem auditoria completa com leitor de tela.

É um quadro pessoal, não colaborativo. Eventos storage atualizam outras abas, mas não há transação entre abas nem resolução completa de edições simultâneas; use uma aba de edição. Limite de 500 tarefas. Limpar dados do navegador apaga o quadro. localStorage não é cofre; não use informações sensíveis. Falhas de leitura preservam o original e bloqueiam edição, sem substituição automática por quadro vazio.

[Relatório técnico e didático](docs/RELATORIO-TECNICO-DIDATICO.md) · [Dados fictícios](public/sample.json). Aplicação validada localmente; não há demonstração online implantada nesta entrega.

## Captura real

![Passo a passo em execução local](../../docs/images/task-board.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
