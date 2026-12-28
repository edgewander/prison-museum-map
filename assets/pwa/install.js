/* Install prompt only after a deliberate user action. No service worker, storage, or caching. */
(() => {
  const box = document.getElementById('pwa-install');
  if (!box) return;
  const summary = box.querySelector('summary');
  const standalone = window.matchMedia('(display-mode: standalone)');
  const sync = () => { box.hidden = standalone.matches || navigator.standalone === true; };
  sync();
  if (standalone.addEventListener) standalone.addEventListener('change', sync);
  let pendingPrompt = null;
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    pendingPrompt = event;
  });
  window.addEventListener('appinstalled', () => {
    pendingPrompt = null;
    box.open = false;
    box.hidden = true;
  });
  summary.addEventListener('click', async event => {
    if (!pendingPrompt) return; // Normal <details> behavior shows platform instructions.
    event.preventDefault();
    const prompt = pendingPrompt;
    pendingPrompt = null;
    try {
      await prompt.prompt();
      const choice = await prompt.userChoice;
      if (choice && choice.outcome === 'accepted') box.open = false;
    } catch (_) {
      box.open = true;
    }
  });
})();
