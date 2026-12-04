# Site de negócio e formulário — projeto 06

Referência: Entre Folhas **2.0.0**, 04/12/2026. Reaproveita o negócio fictício, identidade visual e formulário de hospedagem existentes. Adiciona navegação para agenda; não cria outra pousada equivalente. [Relatório da agenda](RELATORIO-TECNICO-DIDATICO.md) e [fila](02-FILA-DE-EMAILS.md) aprofundam as novas funções.

## Problema e utilização

O site apresenta acomodações e transforma interesse em solicitação persistida, consultável pela administração. Em `/pousada/`, escolha datas e hóspedes, consulte disponibilidade, escolha um quarto e forneça contato fictício. O retorno mostra protocolo, total calculado no servidor e status pendente. `/pousada/admin` permite verificar o destino do formulário, confirmar/cancelar e bloquear períodos. O destino verificável é o banco e painel local; não há encaminhamento comercial nem pagamento.

## Conceitos, arquitetura e arquivos

```text
public/index.html           conteúdo, navegação, imagens, busca e formulário
public/assets/style.css     identidade, grid, espaços, foco e breakpoints
public/assets/booking.js    busca, cartões, diálogo e submissão
public/assets/common.js     api, escapeHTML, money, dateBR, message
public/assets/paisagem.svg  ilustração local leve do chalé
public/assets/quarto.svg    ilustração local de acomodação
public/admin.html          interface administrativa
public/assets/admin.js     consulta, status, bloqueios e autenticação
domain.js                  rooms, dates, today, fail
store.js                   conflito e transação; tabelas reservations/blocks
server.js                  validação, cálculo, gravação e resposta
measure.mjs                medição reprodutível de respostas HTTP
docs/http-measurement.json  resultado bruto com condições
test/flow.test.js           riscos de reserva, admin e persistência
```

O CSS mantém verde, papel claro, títulos serifados e ilustrações vetoriais. Fontes do sistema e SVGs locais eliminam chamadas externas de fontes/imagens. A página tem lang pt-BR, descrição, título, landmarks, labels, link de pular conteúdo e regiões de status. A alternativa React continua em `/pousada/react`, com outro relatório já existente; o site original não depende desse bundle.

Aprenda HTML semântico, CSS responsivo, event listeners, Fetch, renderização segura, validação em camadas e feedback. O navegador oferece uma primeira validação de campos; o servidor é o responsável pela integridade, assim como um intertravamento no controlador continua necessário mesmo que a interface do operador impeça comandos inválidos.

## Fluxo e modelo

Clique para reservar → `booking.js` envia JSON → `server.js` valida nome/e-mail/telefone/datas/capacidade → `dates` calcula noites → preço é buscado em rooms → transação consulta conflito → insere reservations → responde 201 → protocolo aparece na tela. O visitante não define o total. Se outro pedido ocupou o período, 409 pede nova escolha. A administração vê a mesma linha persistida.

reservations guarda id, quarto, entrada/saída, hóspedes, contato fictício, total em reais inteiros, status e criação. blocks guarda quarto, período e motivo. Não há relacionamento com contas de visitas: são fluxos diferentes. Pending/confirmada ocupa; cancelada libera. Saída é exclusiva, permitindo entrada no dia de saída.

Principais rotas e exemplos estão em [API.md](API.md). Administração exige cookie HttpOnly; arquivos públicos têm lista explícita. Dados como banco, .env e código do servidor não são servidos. O site informa que é demonstrativo e usa exemplos sintéticos.

## Execução, verificação e desempenho

Na pasta do projeto: `npm ci`, `npm run build`, `npm test`, `npm start`. Abra as URLs acima; use a senha administrativa temporária do terminal. Para medir respostas: em outro terminal execute `node measure.mjs`. O arquivo JSON é regravado com o resultado da sua máquina.

Em 04/12/2026, Node 24.18.0/Windows, loopback, uma requisição de aquecimento e dez amostras por recurso, sem simulação de rede/CPU: página principal **6.281 bytes**, mediana **8,98 ms** para baixar o corpo; CSS **17.765 bytes**, mediana **15,59 ms**; paisagem SVG **2.287 bytes**; quarto SVG **1.217 bytes**. Ver valores completos e timestamp UTC no JSON. Outros processos estavam ativos. Esses valores NÃO são tempo de renderização, Lighthouse ou Core Web Vitals, nem garantem o desempenho numa rede móvel.

Sete testes de topo passaram na suíte combinada, incluindo reserva concorrente (201/409), preço, capacidade, campos inválidos, período adjacente, bloqueio, cancelamento, autenticação e persistência. Navegador verificou cadastro/criação/edição na agenda e layout em largura de 390 px; não houve teste em dispositivo Android. Captura original do site está em `../../../docs/images/booking.jpg`; não representa recursos novos da agenda.

## Decisões, erros e limites

Reaproveitar a pousada cumpriu a necessidade sem duplicar produto. SVGs e fontes locais foram preferidos a banco de imagens externo. A reserva é persistida em SQLite antes da resposta; “mailto:” não atenderia o destino verificável. Não adicionamos rastreamento, dependências de marketing ou serviços pagos.

Se a disponibilidade não carregar: confira servidor e resposta de `/api/rooms`. Se retornar 409, pesquise novamente; não repita automaticamente um POST cuja resposta se perdeu. Se a administração não entrar: confira senha do processo atual, cookie e origem. Se o site abrir sem estilo: confirme `/assets/style.css` e se a URL está sendo servida pelo Node, não por file://.

Não há auditoria completa WCAG nem medição em rede real. Verificações de labels/foco/layout não substituem teste com leitor de tela. Não há pagamento, canais externos ou confirmação automática de hospedagem. A ampliação atual não foi implantada na versão Cloudflare antiga. Recuperação de senha, retenção de dados, backup operacional e revisão de segurança continuam necessários para produção.

## Leitura e exercícios

Ordem: index.html → style.css → common.js → booking.js → domain.js → trecho POST /api/reservations de server.js → store.js → flow.test.js.

Glossário: **DOM** é a árvore da página; **landmark** identifica regiões semânticas; **responsivo** adapta o layout; **endpoint** é um destino HTTP; **409** informa conflito; **latência** é tempo de resposta sob condições específicas; **SVG** descreve formas vetoriais.

1. Acrescentar filtro de capacidade sem ocultar mensagens de erro.
2. Criar teste que envie total adulterado e comprove cálculo no servidor.
3. Comparar tamanhos do SVG atual e uma imagem rasterizada, documentando condições.
4. Navegar só com teclado e registrar a ordem de foco no formulário.

### Orientação de solução

1. Reusar guests do contrato; validar novamente no servidor e exibir estado vazio.
2. Acrescentar total:1 no corpo de reserva e conferir noites × preço do catálogo no resultado.
3. Usar o mesmo conteúdo e dimensões; comparar bytes e qualidade visual, sem comparar fotos diferentes.
4. Usar Tab/Shift+Tab, confirmar foco visível e retorno do foco ao fechar diálogo; corrigir qualquer controle inacessível.

Você consegue mostrar onde os dados do formulário aparecem? Explicar a diferença entre validação HTML e servidor? Dizer por que uma mediana de HTTP local não equivale à experiência de um cliente em 4G?

Fontes: [MDN Service Workers](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API) para limites do recurso offline (não adicionado ao site); [Chrome — variabilidade de desempenho](https://developer.chrome.com/docs/lighthouse/performance/performance-scoring) para interpretar medições. Não há escore Lighthouse atribuído a esta entrega.
