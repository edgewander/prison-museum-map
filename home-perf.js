/* PRISON ART · 首页加载性能：地图延迟初始化 + 图片提前预热
 * 两个 iframe 初始只有 data-src，接近视口时才注入 src；
 * 非首屏图片仍保持原生 loading="lazy"，进入视口前 450–700px 时切为 eager 预热，避免滑动后长时间等待。
 */
(function () {
  function bindLazyFrame(id, margin) {
    var frame = document.getElementById(id);
    if (!frame) return null;
    var target = frame.getAttribute('data-src');
    if (!target) return null;
    function load() {
      if (frame.getAttribute('src')) return;
      frame.setAttribute('src', target);
    }
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        if (entries.some(function (e) { return e.isIntersecting; })) {
          load();
          io.disconnect();
        }
      }, { rootMargin: margin });
      io.observe(frame);
    } else {
      load();
    }
    return load;
  }

  var loadArch = bindLazyFrame('architecture-map', '400px 0px');
  var loadAtlas = bindLazyFrame('map-preview', '300px 0px');
  var fsBtn = document.getElementById('architecture-fs');
  if (fsBtn && loadArch) fsBtn.addEventListener('click', loadArch);
  var mapToggle = document.getElementById('map-toggle');
  if (mapToggle && loadAtlas) mapToggle.addEventListener('click', loadAtlas);

  if (!('IntersectionObserver' in window)) return;
  var margin = (window.innerWidth < 768 ? '200px' : '280px') + ' 0px';
  var imgIO = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      var img = entry.target;
      imgIO.unobserve(img);
      if (img.loading === 'lazy') {
        img.loading = 'eager';
        if (img.decode) img.decode().catch(function () {});
      }
    });
  }, { rootMargin: margin });

  function observe(root) {
    if (root.nodeType !== 1) return;
    var list = root.matches && root.matches('img[loading="lazy"]') ? [root] : [];
    if (root.querySelectorAll) list = list.concat(Array.from(root.querySelectorAll('img[loading="lazy"]')));
    list.forEach(function (img) {
      // Hero 轮播的非当前张由 home.js 在切换时预热，避免首屏并发拉取三张图。
      if (img.closest('#hero-slider')) return;
      imgIO.observe(img);
    });
  }
  observe(document.body);
  new MutationObserver(function (muts) {
    muts.forEach(function (m) {
      m.addedNodes.forEach(observe);
    });
  }).observe(document.body, { childList: true, subtree: true });
})();
