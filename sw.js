/* Prison Journey service worker.
 * Caches only lightweight shell pages and the shared data/scripts needed for
 * offline viewing of the place list and personal footprints.
 * It NEVER touches IndexedDB, localStorage or any personal footprint data.
 * Full-size photos, responsive images, Leaflet assets, atlas.html and map tiles
 * are intentionally NOT cached.
 */
const CACHE = 'prison-journey-v1';
const SHELL = [
  '/', '/en/', '/index.html', '/en/index.html',
  '/journey.html', '/en/journey.html',
  '/places.html', '/en/places.html',
  '/home.css', '/assets/journey/journey.css',
  '/assets/journey/journey-store.js', '/assets/journey/journey-ui.js',
  '/assets/journey/journey-page.js', '/assets/journey/journey-sw.js',
  '/data/search-index.js',
  '/manifest.webmanifest', '/en/manifest.webmanifest',
  '/prison-planet-logo.webp'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k.startsWith('prison-journey-') && k !== CACHE).map(k => caches.delete(k))
    )).then(() => self.clients.claim())
  );
});

function isCacheable(url) {
  if (url.origin !== self.location.origin) return false;
  if (/\.(webp|jpg|jpeg|png|gif|svg|ico)$/i.test(url.pathname)) {
    return url.pathname === '/prison-planet-logo.webp';
  }
  if (url.pathname.startsWith('/assets/vendor/') ||
      url.pathname.startsWith('/assets/responsive/') ||
      url.pathname.startsWith('/assets/places/') ||
      url.pathname.startsWith('/assets/heritage/') ||
      url.pathname.startsWith('/assets/merch/') ||
      url.pathname.startsWith('/assets/routes/') ||
      url.pathname === '/atlas.html' || url.pathname === '/en/atlas.html' ||
      url.pathname === '/sw.js') return false;
  return true;
}

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (!isCacheable(url)) return;

  // HTML: network first so updates are visible, fall back to the cached shell.
  if (req.mode === 'navigate' || /\.html?$/.test(url.pathname) || url.pathname.endsWith('/')) {
    event.respondWith(
      fetch(req).then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => caches.match(req).then(r => r || caches.match('/journey.html')))
    );
    return;
  }
  // Small shared assets: cache first, refreshed in the background.
  event.respondWith(
    caches.match(req).then(cached => {
      const network = fetch(req).then(res => {
        if (res && res.ok) caches.open(CACHE).then(c => c.put(req, res.clone())).catch(() => {});
        return res;
      }).catch(() => cached);
      return cached || network;
    })
  );
});
