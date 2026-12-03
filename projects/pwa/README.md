# Oficora · PWA com cache público restrito

**Estudo de caso de uma camada PWA aplicada a uma plataforma educacional.** JavaScript, Service Worker, Cache API, instalação e experiência offline. Site: [oficora.com.br](https://oficora.com.br).

## Problema

Uma plataforma com login, conteúdo pago e checkout não pode tratar todas as respostas como arquivos públicos. O desafio é oferecer instalação e uma mensagem offline útil preservando o comportamento de autenticação, pagamentos e downloads.

## Solução no código

O service worker possui uma lista explícita de **7 recursos públicos**. Na instalação, busca esses recursos sem credenciais e recusa respostas privadas, `no-store` ou redirecionadas. Durante o uso, não grava novos recursos no cache.

| Requisição | Comportamento |
|---|---|
| Recurso público exato do shell | Cache de instalação; rede sem credenciais se faltar |
| Navegação online | Rede, `no-store`; mantém status HTTP e redirecionamentos |
| Navegação sem rede | Mensagem genérica, status 503 |
| POST, APIs e origem externa | Não intercepta |
| Download de conteúdo pago | Não substitui por HTML offline |
| Atualização | Aguarda o ciclo normal; sem `skipWaiting`, `clients.claim` ou recarga forçada |

## Verificar sem acessar a produção

```sh
node --test tests/test-sw.cjs
```

**10 testes isolados** executam o service worker em um contexto JavaScript controlado. A rede e o armazenamento são simulados. Os casos exercitam instalação, falha, cache privado, redirecionamento, ativação, downloads, autorização, erro HTTP e recuperação offline.

## Escopo

Esta pasta é uma extração de código público, não uma cópia da plataforma inteira. Não contém Moodle, material de cursos, pedidos, dados de alunos, configuração Nginx, ícones ou manifesto de produção. Não deve ser implantada isoladamente como se fosse o site completo.

O caso demonstra a política de cache e seus testes. Não promete cursos offline, sincronização de dados, publicação na Play Store ou homologação iOS. Testes unitários não substituem verificações em navegadores e aparelhos reais.
