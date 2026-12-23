/* The embedded atlas is non-interactive until requested, so scrolling never gets trapped. */
const preview = document.getElementById('map-preview');
const toggle = document.getElementById('map-toggle');
const tip = document.getElementById('map-tip');
function setMapActive(active) {
  preview.classList.toggle('active',active);
  preview.tabIndex = active ? 0 : -1;
  preview.inert = !active;
  toggle.setAttribute('aria-pressed',String(active));
  toggle.textContent = active ? '结束地图操作' : '操作地图';
  tip.textContent = active ? '可拖动、缩放并查看地点。' : '地图预览 · 可以正常向下滚动页面';
}
toggle.addEventListener('click',()=>setMapActive(toggle.getAttribute('aria-pressed')!=='true'));
window.addEventListener('pageshow',()=>setMapActive(false));

