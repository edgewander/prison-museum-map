/* Load optional integrations only after the visitor requests them. */
let shareLibrary;
function renderShareImage(card, options) {
  if (!shareLibrary) shareLibrary = new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = '/assets/vendor/html2canvas-1.4.1.min.js';
    script.onload = () => window.html2canvas ? resolve(window.html2canvas) : reject(new Error('Missing renderer'));
    script.onerror = reject;
    document.head.appendChild(script);
  }).catch(error => { shareLibrary = null; throw error; });
  return shareLibrary.then(render => render(card, options));
}
function loadAtlasComments() {
  const box = document.querySelector('#panel-giscus .giscus');
  if (!box || box.dataset.started) return;
  box.dataset.started = '1';
  const client = document.createElement('script');
  client.src = 'https://giscus.app/client.js';
  Object.assign(client.dataset, {repo:'edgewander/prison-museum-map', repoId:'R_kgDOSsUqQA',
    category:'General', categoryId:'DIC_kwDOSsUqQM4C-XlB', mapping:'pathname', strict:'0', reactionsEnabled:'1',
    emitMetadata:'0', inputPosition:'bottom', theme:'dark', lang:document.documentElement.lang === 'en' ? 'en' : 'zh-CN'});
  client.crossOrigin = 'anonymous';
  client.async = true;
  client.onerror = () => { delete box.dataset.started; client.remove(); };
  box.appendChild(client);
}
