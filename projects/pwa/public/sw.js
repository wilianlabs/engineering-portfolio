/* Oficora PWA V1. Public shell only; no courses, HTML pages, APIs or sessions. */
'use strict';
const VERSION = '20261122.1';
const PREFIX = 'oficora-pwa-shell-';
const CACHE = PREFIX + VERSION;
const SHELL = [
  '/pwa/offline.html', '/pwa/icons/icon-192.png', '/pwa/icons/icon-512.png',
  '/pwa/icons/maskable-512.png', '/pwa/icons/apple-touch-icon.png',
  '/pwa/pwa.css?v=' + VERSION, '/pwa/app.js?v=' + VERSION
];
function shellRequest(request) {
  const url = new URL(request.url);
  return request.method === 'GET' && url.origin === self.location.origin &&
    !request.headers.has('authorization') && SHELL.includes(url.pathname + url.search);
}
function safeResponse(response) {
  return response.ok && !response.redirected && response.type === 'basic' &&
    !/no-store|private/i.test(response.headers.get('cache-control') || '');
}
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    // Stage atomically from credential-free requests. Failed install leaves active worker intact.
    const responses = await Promise.all(SHELL.map(async path => {
      const response = await fetch(new Request(path, {credentials:'omit', cache:'reload', redirect:'error'}));
      if (!safeResponse(response)) throw new Error('Public shell unavailable: ' + path);
      return response;
    }));
    const cache = await caches.open(CACHE);
    await Promise.all(responses.map((response, i) => cache.put(SHELL[i], response)));
  })());
  // Deliberately no skipWaiting: never replace a worker mid-lesson or checkout.
});
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith(PREFIX) && name !== CACHE) await caches.delete(name);
    }
  })());
  // No clients.claim / forced reload; next navigation uses the activated worker.
});
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (shellRequest(request)) {
    event.respondWith((async () => {
      const hit = await (await caches.open(CACHE)).match(url.pathname + url.search);
      // Cache writes happen only at installation, never from authenticated runtime traffic.
      return hit || fetch(new Request(request, {credentials:'omit', cache:'no-store'}));
    })());
    return;
  }
  // Let Moodle, its File API, media, payment requests and non-navigation APIs work normally.
  // Download responses must not be substituted with a branded HTML file.
  if (/\/(?:pluginfile|draftfile)\.php(?:\/|$)|\/oficoramp\/downloads\.php|\/customcert\/view\.php/.test(url.pathname)) return;
  if (request.mode !== 'navigate') return;
  event.respondWith((async () => {
    try {
      // Neither HTTP nor CacheStorage persists private HTML through this worker.
      // Keep server redirects, 401, 403, 404 and 500 responses unchanged.
      return await fetch(new Request(request, {cache:'no-store'}));
    } catch (_) {
      const cache = await caches.open(CACHE);
      const offline = await cache.match('/pwa/offline.html');
      if (!offline) return new Response('Sem conexão. Reconecte-se e abra a Oficora novamente.', {status:503});
      return new Response(await offline.text(), {status:503, headers:{
        'Content-Type':'text/html; charset=utf-8', 'Cache-Control':'no-store',
        'Referrer-Policy':'no-referrer', 'X-Content-Type-Options':'nosniff'
      }});
    }
  })());
});
