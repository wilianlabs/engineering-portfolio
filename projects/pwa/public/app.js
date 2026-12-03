/* Shared by public pages and Moodle. No analytics, session data or offline course storage. */
(() => {
  'use strict';
  if (window.__oficoraPwa) return;
  window.__oficoraPwa = true;
  const viewport = document.querySelector('meta[name="viewport"]');
  if (viewport && !viewport.content.includes('viewport-fit')) viewport.content += ',viewport-fit=cover';
  const installed = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const publicSuggestion = ['/', '/loja/', '/cursos/', '/area-do-aluno/'].includes(location.pathname);
  const campus = location.pathname.startsWith('/campus/');
  const dismissalKey = 'oficora:pwa:sugerir-depois';
  let deferredPrompt = null;
  let panel = null;
  let busy = false;
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  function dismissed() {
    try { return Number(localStorage.getItem(dismissalKey)) > Date.now(); } catch (_) { return false; }
  }
  function hide() {
    if (panel) panel.hidden = true;
    document.querySelectorAll('[data-pwa-install], [data-pwa-help]').forEach(el => {el.hidden = true;});
  }
  function status(message) {
    const output = document.querySelector('[data-pwa-status]');
    if (output) output.textContent = message;
  }
  async function install() {
    // Must run in a user gesture; never promise automatic installation.
    if (!deferredPrompt || busy) return;
    busy = true;
    const prompt = deferredPrompt;
    deferredPrompt = null;
    try {
      await prompt.prompt();
      const result = await prompt.userChoice;
      if (result.outcome === 'accepted') status('Solicitação enviada ao navegador. Conclua a instalação por ele.');
      else status('Você pode instalar depois pelo menu do navegador.');
      if (panel) panel.hidden = true;
    } catch (_) { status('Use a opção de instalação no menu do navegador.'); }
    finally {
      busy = false;
      document.querySelectorAll('[data-pwa-install]').forEach(button => {button.hidden = true;});
    }
  }
  function offer() {
    if (installed()) {hide(); return;}
    // Never promote in lessons, quizzes, authentication, payments or private account screens.
    if (!publicSuggestion || dismissed()) return;
    if (!deferredPrompt && !ios) return;
    if (!panel) {
      panel = document.createElement('aside');
      panel.className = 'oficora-install';
      panel.setAttribute('aria-label','Instalar a Oficora');
      panel.innerHTML = '<img src="/pwa/icons/icon-192.png" width="56" height="56" alt="Brasão da Oficora">' +
        '<div><h2>Instale a Oficora no seu celular</h2><p>Acesse seus cursos e materiais diretamente pela tela inicial do seu celular.</p>' +
        '<button type="button" data-pwa-install hidden>Instalar Oficora</button> ' +
        '<a href="/instalar/">Ver como instalar</a></div>' +
        '<button class="oficora-dismiss" type="button" aria-label="Dispensar sugestão de instalação">Agora não</button>';
      const footer = document.querySelector('body > footer');
      if (footer) footer.before(panel); else document.body.append(panel);
      panel.querySelector('.oficora-dismiss').addEventListener('click', () => {
        panel.hidden = true;
        try {localStorage.setItem(dismissalKey, String(Date.now() + 14*86400000));} catch (_) {}
      });
      panel.querySelector('[data-pwa-install]').addEventListener('click', install);
    }
    panel.hidden = false;
    panel.querySelector('[data-pwa-install]').hidden = !deferredPrompt;
  }
  document.querySelectorAll('[data-pwa-install]').forEach(button => button.addEventListener('click',install));
  document.querySelectorAll('[data-pwa-help]').forEach(link => {link.hidden = installed();});
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    deferredPrompt = event;
    // Installation page always exposes the button when the browser offers it.
    if (!campus && !installed()) document.querySelectorAll('[data-pwa-install]').forEach(b => {b.hidden = false;});
    offer();
  });
  window.addEventListener('appinstalled', () => {deferredPrompt = null;hide();status('Oficora instalada. Abra pelo ícone na sua tela inicial.');});
  matchMedia('(display-mode: standalone)').addEventListener?.('change', () => {if (installed()) hide();});
  // Keep ordinary same-origin links inside the installed app. Preserve intentional popups,
  // downloads, named windows, modified clicks, Moodle activity handlers and all external URLs.
  document.addEventListener('click', event => {
    if (!installed() || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const a = event.target.closest?.('a[href]');
    if (!a || a.target !== '_blank' || a.hasAttribute('download') || a.hasAttribute('onclick') ||
        a.hasAttribute('data-action') || a.hasAttribute('data-keep-new-tab') || a.hasAttribute('aria-haspopup')) return;
    const url = new URL(a.href, location.href);
    if (url.origin === location.origin && /^https?:$/.test(url.protocol)) a.target = '_self';
  }, true);
  if (installed()) hide(); else offer();
  if ('serviceWorker' in navigator && window.isSecureContext) {
    navigator.serviceWorker.register('/sw.js', {scope:'/',updateViaCache:'none'}).then(registration => {
      // Default lifecycle activates when old clients close, never reloads a working screen.
      const updateNotice = () => {
        if (!publicSuggestion || !registration.waiting) return;
        const footer = document.querySelector('body > footer');
        if (footer && !footer.querySelector('[data-pwa-update]')) {
          const message = document.createElement('p'); message.dataset.pwaUpdate = '';
          message.className = 'oficora-update';
          message.textContent = 'Uma atualização está pronta. Ela será usada depois que você fechar as janelas da Oficora e abrir novamente.';
          footer.append(message);
        }
      };
      updateNotice();
      registration.addEventListener('updatefound', () => {
        registration.installing?.addEventListener('statechange',updateNotice);
      });
    }).catch(() => {
      // Enhancement failure never blocks login, classes, navigation or payment.
      status('A instalação está indisponível neste momento. Você pode continuar usando o site.');
    });
  }
})();
