const CACHE='habits-shell-v1',SHELL=['/','/app.js','/model.js','/style.css','/manifest.json','/icon.svg'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL))));
self.addEventListener('activate',event=>event.waitUntil((async()=>{for(const key of await caches.keys())if(key.startsWith('habits-shell-')&&key!==CACHE)await caches.delete(key);await self.clients.claim();})()));
self.addEventListener('fetch',event=>{const u=new URL(event.request.url);if(event.request.method==='GET'&&u.origin===self.location.origin&&SHELL.includes(u.pathname))event.respondWith(caches.match(u.pathname).then(hit=>hit||fetch(event.request)));});
