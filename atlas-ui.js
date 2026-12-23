/* Atlas navigation and responsive interaction; preserve the underlying dataset. */
(function () {
  'use strict';
  const params = new URLSearchParams(location.search);
  const embedded = params.get('embed') === '1';
  document.documentElement.classList.toggle('atlas-embed', embedded);

  const english = params.get('lang') === 'en';
  const regions = {'全部':'All','东亚':'East Asia','东南亚':'Southeast Asia','南亚':'South Asia','西亚':'West Asia','中亚':'Central Asia','欧洲':'Europe','大洋洲':'Oceania','非洲':'Africa','北美':'North America','南美洲':'South America'};
  const countries = {'中国':'China','中国台湾':'Taiwan','中国香港':'Hong Kong','日本':'Japan','韩国':'South Korea','印尼':'Indonesia','印度尼西亚':'Indonesia','新加坡':'Singapore','柬埔寨':'Cambodia','泰国':'Thailand','缅甸':'Myanmar','菲律宾':'Philippines','越南':'Vietnam','马来西亚':'Malaysia','印度':'India','斯里兰卡':'Sri Lanka','乌兹别克斯坦':'Uzbekistan','哈萨克斯坦':'Kazakhstan','阿塞拜疆':'Azerbaijan','以色列':'Israel','伊拉克':'Iraq','伊朗':'Iran','土耳其':'Türkiye','格鲁吉亚':'Georgia','丹麦':'Denmark','乌克兰':'Ukraine','俄罗斯':'Russia','保加利亚':'Bulgaria','克罗地亚':'Croatia','冰岛':'Iceland','匈牙利':'Hungary','塞尔维亚':'Serbia','奥地利':'Austria','德国':'Germany','意大利':'Italy','拉脱维亚':'Latvia','斯洛文尼亚':'Slovenia','比利时':'Belgium','法国':'France','法国（新喀里多尼亚）':'New Caledonia','法国（法属圭亚那）':'French Guiana','法属圭亚那':'French Guiana','波兰':'Poland','爱尔兰':'Ireland','爱沙尼亚':'Estonia','瑞典':'Sweden','瑞士':'Switzerland','立陶宛':'Lithuania','芬兰':'Finland','英国':'United Kingdom','荷兰':'Netherlands','葡萄牙':'Portugal','西班牙':'Spain','阿尔巴尼亚':'Albania','加纳':'Ghana','南非':'South Africa','塞内加尔':'Senegal','尼日利亚':'Nigeria','摩洛哥':'Morocco','加拿大':'Canada','古巴':'Cuba','墨西哥':'Mexico','尼加拉瓜':'Nicaragua','美国':'United States','哥伦比亚':'Colombia','巴西':'Brazil','智利':'Chile','阿根廷':'Argentina','新西兰':'New Zealand','澳大利亚':'Australia','黑山':'Montenegro','约旦':'Jordan'};
  const names = {25:'CAPIC Prison Products Shop',27:'Museum Meiji-Mura',41:'Wirogunan Prison',55:'Pudu Prison Gate',166:'Oxford Castle & Prison',176:'Tower of London',177:'Clink Prison Museum',263:'Valparaíso Cultural Park',264:'Museum of Memory and Human Rights',274:'Fremantle Prison'};
  if (!embedded) {
    const switcher = document.createElement('a');
    const next = new URL(location.href);
    if (english) next.searchParams.delete('lang'); else next.searchParams.set('lang','en');
    switcher.href = next.href;
    switcher.textContent = english ? '中文' : 'EN';
    switcher.style.cssText = 'color:inherit;font-size:12px;white-space:nowrap;margin-left:6px';
    switcher.setAttribute('aria-label',english?'Switch to Chinese':'Switch to English');
    document.querySelector('#header .title-wrap').append(switcher);
  }
  if (english) {
    document.documentElement.lang = 'en';
    document.title = 'World Prison Museums | Atlas';
    const labels = {'#header h1':'World Prison Museums','#header .subtitle':'PRISON ART · World Atlas','#sidebar-header h2':'Explore places','#btn-all':'All','#btn-unchecked':'Not visited','#btn-checked':'Visited','#btn-timeline':'Timeline'};
    for (const [selector,label] of Object.entries(labels)) document.querySelector(selector).textContent=label;
    document.querySelectorAll('.stat-label').forEach((el,i)=>el.textContent=['Places','Visited'][i]||el.textContent);
    document.querySelectorAll('.region-btn').forEach(el=>el.textContent=regions[el.textContent.trim()]||el.textContent);
    const tabs={map:'Map',events:'Calendar',routes:'Routes',history:'History',travel:'Stories',giscus:'Comments'};
    document.querySelectorAll('[data-atlas-panel] span').forEach(el=>el.textContent=tabs[el.parentElement.dataset.atlasPanel]||el.textContent);
    const search=document.getElementById('search-box');
    search.placeholder='Search names, countries or regions';
    search.setAttribute('aria-label','Search places');
    const note=document.createElement('p');
    note.textContent='English navigation and selected place names. Full records are being translated.';
    note.style.cssText='font-size:11px;color:#adb5bd;margin:6px 0';
    search.after(note);
    const originalFilter=getFilteredMuseums;
    window.getFilteredMuseums=function(){
      const q=searchText.toLowerCase();
      if(!q)return originalFilter();
      const saved=searchText;searchText='';
      try{return originalFilter().filter(m=>[m.name,m.country,m.region,m.address,names[m.id],countries[m.country],regions[m.region]].some(v=>v&&v.toLowerCase().includes(q)));}
      finally{searchText=saved;}
    };
  }
  // Keep the original atlas document and its check-in storage intact.
  const title = document.querySelector('#header h1');
  if (title && !embedded) {
    const link = document.createElement('a');
    link.href = english ? 'en.html' : 'index.html';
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
    menu.textContent = english ? (narrow.matches ? 'Places' : (expanded ? 'Hide places' : 'Show places')) : (narrow.matches ? '地点' : (expanded ? '收起地点' : '展开地点'));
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
    if(english && currentView !== 'timeline'){
      for(const m of getFilteredMuseums()){
        const item=document.getElementById('item-'+m.id);
        if(!item)continue;
        const name=item.querySelector('.item-name');
        if(names[m.id])name.lastChild.textContent=names[m.id];
        item.querySelector('.item-meta').textContent=(countries[m.country]||m.country)+' · '+(regions[m.region]||m.region);
      }
    }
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

