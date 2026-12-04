# Passos — registro local de caminhadas

Projeto 08, versão 1.0.0. PWA com início, pausa, retomada, encerramento, desenho do percurso, tempo ativo, distância estimada e histórico. Inclui 12 coordenadas fictícias; não transmite localização ao servidor.

```sh
cd projects/walks
npm start
# http://localhost:3008
npm test
```

Node.js 24.18.0; sem dependências. `PORT` opcional (padrão 3008); servidor somente em loopback. Abra “Percurso fictício”, avance pontos (10 segundos por ponto), pause/retome e encerre. “Ver trajeto” recupera o desenho salvo. O percurso fictício é rotulado na tela e no histórico.

“Usar localização” pede permissão ao navegador. Recusa, sinal indisponível, timeout e precisão ruim produzem mensagens específicas. Use em primeiro plano: não é um rastreador em segundo plano. Distância usa Haversine, ignora pausas, amostras com precisão pior que 50 m e saltos acima de 10 m/s. A estimativa pode diferir da distância real. Não há mapa externo, navegação ou uso médico/esportivo validado.

O histórico fica em `localStorage`, com até 50 percursos e 5.000 pontos por percurso. O limite preserva registros antigos e recusa novo salvamento. A caminhada ativa só é gravada ao encerrar; recarregar antes disso a perde. Limpar dados do navegador perde o histórico. A primeira visita requer servidor; o service worker permite reabrir o aplicativo já carregado sem conexão.

## Verificação e Android

Dois testes automatizados passaram: geometria, pausa/retomada, duração, limites de coordenadas/sinal e erros de permissão/corrupção. Navegador desktop: percurso fictício de cinco pontos em dois segmentos, 27 m/50 s, salvo e recuperado; abertura sem servidor e leitura do histórico confirmadas. A localização real não foi solicitada durante os testes.

Android físico, instalação da PWA e GPS real **pendentes de dispositivo/permissão**. Com [Platform Tools oficiais](https://developer.android.com/tools/adb), depuração USB autorizada pelo proprietário e servidor aberto no computador: `adb reverse tcp:3008 tcp:3008`; abra `http://localhost:3008` no Chrome Android. Teste recusa primeiro, depois permita somente se quiser registrar sua própria localização. Não publique esse histórico. Consulte [encaminhamento local](https://developer.chrome.com/docs/devtools/remote-debugging/local-server). Não há demonstração online desta versão.

[Relatório técnico e didático](docs/RELATORIO-TECNICO-DIDATICO.md).

## Captura real

![Passos em execução local](../../docs/images/walks.jpg)

Captura desktop com dados de demonstração. [Contexto das imagens](../../docs/images/README.md).
