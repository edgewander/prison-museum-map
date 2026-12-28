/* Install only on direct user interaction. No storage, account, cache or service worker. */
(() => {
  const box = document.getElementById('pwa-install');
  if (!box) return;
  const button = document.getElementById('pwa-button');
  const help = document.getElementById('pwa-help');
  if (!button || !help) return;
  const ua = navigator.userAgent || '';
  const ios = /iPhone|iPad|iPod/i.test(ua) || (/Mac/i.test(navigator.platform || '') && navigator.maxTouchPoints > 1);
  const android = /Android/i.test(ua);
  const platform = ios ? 'ios' : android ? 'android' : /Edg\//i.test(ua) ? 'edge' : /Chrome\//i.test(ua) && !/OPR\//i.test(ua) ? 'desktop' : 'other';
  help.querySelectorAll('[data-platform]').forEach(p => { p.hidden = p.dataset.platform !== platform; });
  const standalone = window.matchMedia('(display-mode: standalone)');
  let installed = false;
  let pendingPrompt = null;
  let busy = false;
  const sync = () => { box.hidden = installed || standalone.matches || navigator.standalone === true; };
  const setHelp = show => {
    help.hidden = !show;
    button.setAttribute('aria-expanded', String(show));
  };
  sync();
  if (standalone.addEventListener) standalone.addEventListener('change', sync);
  else if (standalone.addListener) standalone.addListener(sync);
  window.addEventListener('beforeinstallprompt', event => {
    if (ios) return;
    event.preventDefault();
    pendingPrompt = event;
  });
  const markInstalled = () => {
    installed = true;
    pendingPrompt = null;
    setHelp(false);
    sync();
  };
  window.addEventListener('appinstalled', markInstalled);
  button.addEventListener('click', async () => {
    if (busy || installed) return;
    if (!pendingPrompt) { setHelp(help.hidden); return; }
    const prompt = pendingPrompt;
    pendingPrompt = null;
    busy = true;
    button.disabled = true;
    setHelp(false);
    try {
      // Invoke synchronously from the click before awaiting, preserving user activation.
      await prompt.prompt();
      const choice = await prompt.userChoice;
      if (choice && choice.outcome === 'accepted') markInstalled();
    } catch (_) {
      if (!installed) setHelp(true);
    } finally {
      busy = false;
      button.disabled = false;
    }
  });
})();
