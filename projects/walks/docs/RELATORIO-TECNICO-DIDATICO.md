# Passos — relatório técnico e didático

Referência: `projects/walks`, versão 1.0.0, projeto 08.

## Problema e uso

Registrar uma caminhada exige distinguir tempo ativo, pausas e amostras ruins do sensor. O aplicativo exibe distância aproximada, duração e desenho relativo das coordenadas; ao encerrar, salva no navegador. Há modo fictício reproduzível e modo de localização sujeito a autorização. A UI identifica os dois, sem misturar demonstração com percurso real.

Para estudo de eletrônica, a posição do navegador é uma medida de sensor com incerteza. Somar qualquer leitura sem filtragem pode transformar ruído em distância fictícia. Aqui filtros simples são explícitos; não equivalem a um sistema de navegação calibrado.

## Arquitetura e arquivos

```text
walks/
├── package.json          # versão e scripts start/test
├── server.js             # entrega somente arquivos públicos permitidos
├── public/
│   ├── model.js          # estados, Haversine, filtros e exemplo sintético
│   ├── app.js            # controles, Geolocation, SVG e histórico
│   ├── index.html        # botões, indicadores, trajeto e histórico
│   ├── style.css         # apresentação responsiva e desenho
│   ├── manifest.json    # metadados instaláveis
│   ├── icon.svg          # ícone autoral
│   └── sw.js             # cache do aplicativo
└── test/model.test.js    # testes das regras de percurso
```

Servidor → arquivos estáticos → interface. Sensor/demonstração → `addPoint` → estado em memória → SVG/indicadores. Encerrar → `finish` → `localStorage`. Não há API de dados, usuário remoto ou banco no servidor. `server.js` aceita GET na lista pública; não recebe coordenadas.

## Modelo e funções principais

`start(mode, now)` cria `{id,mode,status,created,activeSince,elapsed,meters,points,segment}`. `status` muda de recording para paused e finished. Cada ponto contém latitude, longitude, timestamp, precisão e segmento. `duration` soma tempo acumulado ao intervalo ativo; pausa transfere esse intervalo para `elapsed`. `resume` aumenta `segment` para não ligar o último ponto anterior à pausa ao próximo posterior.

`distance(a,b)` usa Haversine: converte graus em radianos, calcula separação angular e multiplica pelo raio terrestre aproximado de 6.371.000 m. Não é distância de ruas nem considera altitude. `addPoint` exige números finitos, latitude/longitude válidas, ordem temporal, precisão até 50 m e no máximo 5.000 amostras. Dentro do mesmo segmento, velocidade acima de 10 m/s é tratada como salto e rejeitada.

`pause`, `resume` e `finish` devolvem novo objeto. `locationError` traduz códigos 1/2/3 do navegador. `decodeHistory` verifica estrutura básica antes de usar o histórico; não tenta reparar automaticamente JSON corrompido. `demoPoints` gera 12 pontos sintéticos.

Em `app.js`, `draw` converte coordenadas em plano relativo e produz uma polyline SVG para cada segmento. Não baixa mapas nem consulta geocodificação. `render` atualiza botões, contadores e histórico. `readGps` chama `watchPosition`, usa `addPoint` para cada leitura e trata erros; `stopWatch` cancela a assinatura. `pagehide` interrompe o sensor e pausa o registro GPS para evitar continuidade implícita em outra página. Não há garantia de execução com tela bloqueada.

## Operação completa: pausa e retomada

1. Clique “Percurso fictício”: `start('demo')` inicia um relógio virtual.
2. “Avançar ponto” incrementa 10 segundos e envia uma coordenada a `addPoint`.
3. `addPoint` valida; soma distância somente se o ponto anterior tiver o mesmo segmento.
4. “Pausar” chama `pause`; duração congela e novos pontos não são aceitos.
5. “Retomar” chama `resume`, criando outro segmento.
6. “Encerrar” chama `finish`; o novo histórico é serializado antes de substituir o estado salvo.
7. Em erro de armazenamento, mantém percurso na tela e informa que não salvou.

```js
if (last && last.segment === track.segment) {
  extra = distance(last, point);
  // Tempo em milissegundos é convertido para segundos.
  if (extra / ((point.time - last.time) / 1000) > 10)
    throw Error('Salto de localização descartado.');
}
```

## Decisões, permissões e falhas

PWA aproveita Node/JavaScript existente e não requer emulador, SDK nativo ou GPU. Uma biblioteca de mapas facilitaria mapas geográficos, mas adicionaria tráfego e dependência desnecessários para visualizar um trajeto relativo. Desenvolver Haversine e a máquina de estados torna os conceitos estudáveis. No sensor real, sistema operacional/navegador escolhem a fonte disponível; não afirmar que cada posição veio exclusivamente de GPS.

Permissão só é pedida após clique em localização. Recusa permite usar demonstração; se houver pontos anteriores, erro pausa e preserva o percurso em memória. Há timeout de 10 s e alta precisão solicitada. Precisão de 50 m é um filtro simplificado: pode rejeitar locais fechados e ainda deixar ruído passar. Dados reais permanecem locais, sem criptografia adicional e sem backup.

Service worker guarda somente os arquivos do aplicativo. O cache permite abrir offline depois da primeira visita bem-sucedida; não persiste o percurso ativo. Atualizações do cache passam pelo ciclo normal de ativação; feche todas as páginas antigas para ativar uma nova versão. Não há `skipWaiting` forçado.

## Executar, verificar e investigar

No diretório: `npm start` e `npm test`, Node 24.18.0, sem instalação npm necessária. Porta opcional `PORT`; padrão 3008. Roteiro Android/USB no README. “Localização indisponível” pede verificar suporte, permissão e sinal; não é motivo para liberar localização automaticamente. “Falha ao salvar” exige preservar a tela, liberar armazenamento e tentar novamente. Histórico inválido deve ser preservado para análise, nunca apagado silenciosamente. O limite de 50 registros bloqueia novo salvamento sem remover os antigos.

Observado em 04/12/2026: dois testes passaram; no navegador cinco pontos fictícios em dois segmentos resultaram em aproximadamente 27 m e 50 s. O registro foi salvo, reapareceu após reload e abriu pelo service worker com servidor parado. Testes de regra cobrem códigos de recusa/indisponibilidade/timeout; não houve solicitação real de localização. Android físico, instalação e GPS real permanecem pendentes. Não há rastreamento em segundo plano, sincronização remota, exportação ou recuperação de caminhada ativa após reload.

## Leitura e glossário

Leia `model.js`, os testes, HTML, `app.js`, CSS, service worker e servidor. Distinga funções puras (cálculo) de efeitos (sensor/armazenamento).

- Haversine: aproximação de distância sobre uma esfera.
- Precisão: estimativa de incerteza fornecida pelo navegador, em metros.
- Máquina de estados: transições permitidas entre recording, paused e finished.
- Segmento: trecho contínuo sem pausa intermediária.
- Timestamp: instante representado numericamente, aqui em milissegundos.
- PWA: aplicativo web com manifesto/cache e possibilidade de instalação conforme navegador.

## Exercícios

1. Apresente duração em minutos e segundos.
2. Acrescente um teste de salto de localização após pausa.
3. Implemente exportação do percurso fictício como JSON.
4. Projete salvamento de rascunho da caminhada ativa.

## Orientações de solução

1. Use divisão inteira por 60 e resto; preserve milissegundos no modelo.
2. Após `resume`, um ponto distante em outro segmento não deve somar o intervalo da pausa; dentro do segmento seguinte, salto continua inválido.
3. Gere Blob somente após ação explícita e identifique `mode`; evite incluir localização real em material público.
4. Persista estado, versão e instante; após reload retome como pausado para não contar horas ausentes como caminhada. Teste restauração, quota e JSON inválido.

## Perguntas de compreensão

Por que tempo de parede difere de tempo ativo? Por que não desenhar uma linha única através da pausa? Um filtro de precisão elimina todo ruído? O cache do aplicativo guarda automaticamente a caminhada ativa?

Fontes: [Geolocation](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API), [Service workers](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API/Using_Service_Workers), [ADB](https://developer.android.com/tools/adb).
