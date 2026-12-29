/* Register the offline shell once, without delaying page load.
 * Personal footprint data lives in IndexedDB and is never handled here. */
(function () {
  'use strict';
  if (!('serviceWorker' in navigator)) return;
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {
      // Offline support is optional; registration failure never blocks the site.
    });
  });
})();
