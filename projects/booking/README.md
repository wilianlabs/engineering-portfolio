# Entre Folhas · Reservas com consistência transacional

**Uma experiência de reserva completa para uma pousada fictícia.** React, JavaScript, Node.js HTTP, SQLite e HTML/CSS responsivo. Backend baseado nas bibliotecas do Node; interface React empacotada localmente.

## Ampliação 2.0.0: contas, visitas e mensagens locais

Além das reservas de hospedagem, `/pousada/agenda` oferece cadastro/login/logout e agenda de visitas por horário. Cada conta consulta e altera somente suas visitas. Conflitos são verificados em transação; versões detectam edições simultâneas. As visitas não ocupam quartos e são independentes das estadias.

Cadastro e alterações geram tarefas persistentes. Em outro terminal, execute `npm run worker`; consulte `/pousada/mensagens` com a senha administrativa. A entrega é feita exclusivamente em caixa local: nenhum e-mail é enviado à internet. `node worker.js --once` processa uma tarefa; `.env.example` explica configuração.

- [Projeto 01: relatório didático e arquitetura](docs/RELATORIO-TECNICO-DIDATICO.md)
- [Projeto 02: fila, retentativas e demonstração](docs/02-FILA-DE-EMAILS.md)
- [Projeto 06: site, formulário e medição](docs/06-SITE-E-FORMULARIO.md)
- [Rotas e requisições de exemplo](docs/API.md)

Validação da versão 2.0.0: **7 testes de topo aprovados**, incluindo regressões, autorização entre contas, concorrência, versões, persistência e fila. Navegador verificou cadastro/criação/edição e largura móvel; aparelho Android não testado. A aplicação continua local; esta ampliação não foi implantada em hospedagem pública.

### Interface React de reservas

Uma interface alternativa em React utiliza a mesma API em `/pousada/react`. Inclui busca por datas/hóspedes, seleção de acomodação, envio e protocolo pendente. Exibe erros do servidor, descarta respostas de consultas obsoletas e solicita nova busca quando o servidor retorna conflito 409. O preço enviado pelo navegador não participa do cálculo do servidor.

```sh
npm ci
npm run build
npm test
npm start
# Abra http://localhost:3000/pousada/react
```

React e React DOM são empacotados localmente com esbuild; a página não depende de CDN. O backend continua usando Node HTTP e SQLite, sem Express. O bundle gerado não é versionado: o build é parte da instalação e da CI. O fluxo administrativo original permanece em `/pousada/admin`.

Código: `react/main.jsx` contém estados e componentes; `react/api.js` centraliza o contrato HTTP; `build.mjs` gera o bundle; `public/react.html` e `public/assets/react.css` entregam a página. `test/react-api.test.js` executa o cliente HTTP contra um servidor real em memória, incluindo sucesso, recusa por conflito e disponibilidade atualizada. Não é teste automatizado de cliques no navegador.

Não há React no backend, JWT/OAuth, MySQL, implantação cloud ou demonstração de escala distribuída. O frontend bloqueia reenvio enquanto aguarda resposta, mas não garante idempotência de rede: se a conexão cair depois da gravação, orienta a conferir a administração antes de reenviar. Os dados devem ser fictícios.

![Página inicial](../../docs/images/booking.jpg)

## Problema e fluxo

Um quarto não pode ser vendido duas vezes para datas sobrepostas. O visitante consulta disponibilidade, escolhe datas e envia uma solicitação. Um administrador autenticado confirma, cancela ou bloqueia períodos. Reservas pendentes já ocupam o período; cancelamento o libera.

```mermaid
sequenceDiagram
  participant V as Visitante
  participant A as API Node.js
  participant D as SQLite
  V->>A: POST /api/reservations
  A->>A: Valida datas, capacidade e contato
  A->>D: BEGIN IMMEDIATE
  A->>D: Verifica sobreposição
  alt Quarto disponível
    A->>D: Insere reserva e confirma transação
    A-->>V: 201 + protocolo + total calculado
  else Conflito
    A-->>V: 409
  end
```

## Decisões que fazem diferença

| Decisão | Motivo | Onde verificar |
|---|---|---|
| Intervalo de hospedagem com saída exclusiva | Permite entrada de outro hóspede no dia da saída | `store.js`, `domain.js` |
| Checagem e gravação na mesma transação | Evita a janela entre consulta e inserção | `server.js`, `store.js` |
| Preço calculado no servidor | Não confiar em valores enviados pelo navegador | `server.js` |
| Sessão HttpOnly e SameSite Strict | Reduz exposição da sessão a scripts e requisições cruzadas | `server.js` |
| Arquivos públicos por lista de rotas | Banco e código do servidor não devem ser servidos | `server.js` |

## Reproduzir

```sh
npm test
npm start
```

Abra `http://localhost:3000/pousada/` e `http://localhost:3000/pousada/admin`. A senha temporária de desenvolvimento aparece **somente no terminal local** e muda ao reiniciar. Opcionalmente configure `ADMIN_PASSWORD` com 12 a 256 caracteres. O servidor escuta apenas em loopback. Use somente contatos fictícios.

O teste HTTP cria seu próprio banco temporário e cobre duas requisições simultâneas (uma recebe 201, outra 409), datas adjacentes, cancelamento, bloqueios, reativação, persistência após reiniciar, autenticação e limitação de tentativas. São **2 testes de topo**, com várias asserções; não equivalem a uma medição de cobertura.

## Limites

Não inclui pagamento, envio de e-mail externo, integração com canais de reserva, múltiplos administradores, recuperação de senha ou operação de alta disponibilidade. Sessões administrativas ficam em memória; as sessões de clientes da agenda persistem no SQLite e expiram em quatro horas. O projeto não foi qualificado para produção pública. Os vídeos do projeto original não integram esta distribuição; veja o [portfólio público com apresentação](https://www.freelancer.com/portfolio-items/13646954-guesthouse-booking-website-and-admin).

## Captura real

![Agenda de visitas do Entre Folhas em execução local](../../docs/images/agenda.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
