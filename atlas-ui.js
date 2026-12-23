/* Atlas navigation and responsive interaction; preserve the underlying dataset. */
(function () {
  'use strict';
  const params = new URLSearchParams(location.search);
  const embedded = params.get('embed') === '1';
  document.documentElement.classList.toggle('atlas-embed', embedded);
  // Keep the original atlas document and its check-in storage intact.
  const title = document.querySelector('#header h1');
  if (title && !embedded) {
    const link = document.createElement('a');
    link.href = 'index.html';
    link.textContent = title.textContent;
    link.title = '返回世界监狱博物馆首页';
    link.setAttribute('aria-label', '返回世界监狱博物馆首页');
    title.replaceChildren(link);
  }
  const narrow = matchMedia('(max-width: 768px)');
  const sidebar = document.getElementById('sidebar');
  const dock = document.getElementById('atlas-dock');
  const bottom = document.getElementById('bottom-panel');
  const menu = document.getElementById('hamburger-btn');
  const scrim = document.getElementById('sidebar-overlay');
  let openPanel = 'map';
  let previousSmallMarkers;
  let previousFocus;
  const panelNames = { events:'panel-events', routes:'panel-routes', history:'panel-history',
    travel:'panel-travel', giscus:'panel-giscus' };

  function resizeMap() {
    if (map) map.invalidateSize({pan:false, debounceMoveend:true});
  }
  function updateMenu() {
    const expanded = narrow.matches ? sidebar.classList.contains('drawer-open') : !sidebar.classList.contains('atlas-collapsed');
    menu.setAttribute('aria-expanded', String(expanded));
    sidebar.inert = !expanded;
    menu.textContent = narrow.matches ? '地点' : (expanded ? '收起地点' : '展开地点');
  }
  function closeDetails() {
    if (floatingPopup && floatingVisible) hideFloatingPopup();
  }
  window.setAtlasPanel = function (key) {
    if (key !== 'map' && !panelNames[key]) return;
    if (key === openPanel && key !== 'map') key = 'map';
    closeDetails();
    openPanel = key;
    bottom.classList.toggle('atlas-open', key !== 'map');
    bottom.querySelectorAll('.panel-col,.panel-sub').forEach(el => el.classList.remove('atlas-active'));
    const active = panelNames[key] && document.getElementById(panelNames[key]);
    if (active) {
      active.classList.add('atlas-active');
      const parent = active.closest('.panel-col');
      if (parent) parent.classList.add('atlas-active');
    }
    dock.querySelectorAll('[data-atlas-panel]').forEach(btn => btn.setAttribute('aria-pressed', String(btn.dataset.atlasPanel === key)));
    resizeMap();
  };
  dock.addEventListener('click', e => {
    const btn = e.target.closest('[data-atlas-panel]');
    if (btn) setAtlasPanel(btn.dataset.atlasPanel);
  });
  const originalOpen = openDrawer, originalClose = closeDrawer;
  window.openDrawer = function () {
    closeDetails();
    if (narrow.matches) {
      previousFocus = document.activeElement;
      originalOpen();
      updateMenu();
      document.getElementById('drawer-close-btn').focus();
    } else {
      sidebar.classList.toggle('atlas-collapsed');
      updateMenu();
      resizeMap();
    }
  };
  window.closeDrawer = function () {
    if (!narrow.matches) return;
    const wasOpen = sidebar.classList.contains('drawer-open');
    if (wasOpen && previousFocus && previousFocus.isConnected) previousFocus.focus();
    originalClose();
    updateMenu();
  };
  narrow.addEventListener('change', () => {
    sidebar.classList.remove('drawer-open','atlas-collapsed');
    scrim.classList.remove('active'); scrim.style.display='none';
    document.body.style.overflow='';
    closeDetails(); updateMenu(); resizeMap();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      if (sidebar.classList.contains('drawer-open')) closeDrawer();
      else if (floatingVisible) hideFloatingPopup();
      else if (openPanel !== 'map') setAtlasPanel('map');
    }
  });
  // Reflow map when layout changes; avoids clipped tiles at breakpoints.
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(resizeMap);
    observer.observe(document.getElementById('map'));
  }
  const originalIcon = createMarkerIcon;
  window.createMarkerIcon = function (museum, forceChecked) {
    if (!map || map.getZoom() > 4) return originalIcon(museum, forceChecked);
    const checked = forceChecked === undefined ? checkedSet.has(museum.id) : forceChecked;
    const color = checked ? '#6ca97b' : (museum.category === 'hotel' ? '#e5a56b' : getColor(museum.region));
    const size = checked ? 14 : 11;
    return L.divIcon({className:'atlas-map-dot', iconSize:[size,size],iconAnchor:[size/2,size/2],
      html:'<span style="display:block;width:100%;height:100%;border-radius:50%;background:'+color+';border:1px solid #fff;box-shadow:0 1px 3px #0009"></span>'});
  };
  function refreshMarkerScale() {
    if (!map) return;
    const small = map.getZoom() <= 4;
    if (small === previousSmallMarkers) return;
    previousSmallMarkers = small;
    Object.keys(markers).forEach(id => updateMarker(Number(id)));
  }
  function syncMapMarkers() {
    if (!map) return;
    const visible = new Set(getFilteredMuseums().map(m => m.id));
    Object.keys(markers).forEach(id => {
      const marker = markers[id];
      if (visible.has(Number(id))) {
        if (!map.hasLayer(marker)) marker.addTo(map);
      } else if (map.hasLayer(marker)) map.removeLayer(marker);
    });
  }
  const originalRender = renderList;
  window.renderList = function () {
    originalRender();
    syncMapMarkers();
    // Keyboard users can trigger the same existing item and check-in actions.
    document.querySelectorAll('.museum-item,.tl-item,.item-check,.tl-check,.tl-era-header,.tl-nav-node').forEach(el => {
      el.tabIndex = 0;
      el.setAttribute('role','button');
      if (el.matches('.item-check,.tl-check')) {
        el.setAttribute('aria-label','切换打卡状态');
        el.setAttribute('aria-pressed',String(el.classList.contains('checked')));
      }
      el.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); el.click(); }
      });
    });
  };
  const oldFly = flyToMuseum;
  window.flyToMuseum = function (id) {
    if (openPanel !== 'map') setAtlasPanel('map');
    oldFly(id);
  };
  for (const name of ['flyToEvent','flyToRouteStop','selectRoute']) {
    const original = window[name];
    window[name] = function (...args) {
      if (openPanel !== 'map') setAtlasPanel('map');
      return original(...args);
    };
  }
  const originalInit = window.onload;
  window.onload = function () {
    originalInit();
    updateMenu();
    if (narrow.matches) map.setView([25,10],1.5);
    else map.fitBounds([[-65,-175],[78,175]],{padding:[16,16],maxZoom:3});
    refreshMarkerScale();
    map.on('zoomend',refreshMarkerScale);
    resizeMap();
    const closer = document.querySelector('.floating-popup-close');
    if (closer) closer.setAttribute('aria-label','关闭地点详情');
    if (embedded) {
      // The parent page controls activation; keep vertical page scrolling available.
      sidebar.inert = true;
      map.scrollWheelZoom.disable();
      resizeMap();
      map.fitBounds([[-65,-175],[78,175]],{padding:[10,10],maxZoom:3});
    } else {
      const museumId = Number(params.get('museum'));
      const panel = params.get('panel');
      if (museumId > 0 && MUSEUMS.some(m => m.id === museumId)) {
        // Wait for the responsive map layout before opening a specific pin.
        setTimeout(() => flyToMuseum(museumId), 100);
      } else if (panel && panelNames[panel]) {
        setAtlasPanel(panel);
      }
    }
  };
  updateMenu();
})();

