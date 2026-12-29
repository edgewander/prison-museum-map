/* Atlas navigation and responsive interaction; preserve the underlying dataset. */
(function () {
  'use strict';
  const params = new URLSearchParams(location.search);
  const embedded = params.get('embed') === '1';
  document.documentElement.classList.toggle('atlas-embed', embedded);

  const english = document.documentElement.lang === 'en' || params.get('lang') === 'en';
  function atlasLangTarget(url, toEnglish) {
    const target = new URL(url);
    target.pathname = toEnglish ? '/en/atlas.html' : '/atlas.html';
    target.searchParams.delete('lang');
    return target;
  }
  const regions = {'全部':'All','东亚':'East Asia','东南亚':'Southeast Asia','南亚':'South Asia','西亚':'West Asia','中亚':'Central Asia','欧洲':'Europe','大洋洲':'Oceania','非洲':'Africa','北美':'North America','南美洲':'South America'};
  const countries = {'中国':'China','中国台湾':'Taiwan','中国香港':'Hong Kong','日本':'Japan','韩国':'South Korea','印尼':'Indonesia','印度尼西亚':'Indonesia','新加坡':'Singapore','柬埔寨':'Cambodia','泰国':'Thailand','缅甸':'Myanmar','菲律宾':'Philippines','越南':'Vietnam','马来西亚':'Malaysia','印度':'India','斯里兰卡':'Sri Lanka','乌兹别克斯坦':'Uzbekistan','哈萨克斯坦':'Kazakhstan','阿塞拜疆':'Azerbaijan','以色列':'Israel','伊拉克':'Iraq','伊朗':'Iran','土耳其':'Türkiye','格鲁吉亚':'Georgia','丹麦':'Denmark','乌克兰':'Ukraine','俄罗斯':'Russia','保加利亚':'Bulgaria','克罗地亚':'Croatia','冰岛':'Iceland','匈牙利':'Hungary','塞尔维亚':'Serbia','奥地利':'Austria','德国':'Germany','意大利':'Italy','拉脱维亚':'Latvia','斯洛文尼亚':'Slovenia','比利时':'Belgium','法国':'France','法国（新喀里多尼亚）':'New Caledonia','法国（法属圭亚那）':'French Guiana','法属圭亚那':'French Guiana','波兰':'Poland','爱尔兰':'Ireland','爱沙尼亚':'Estonia','瑞典':'Sweden','瑞士':'Switzerland','立陶宛':'Lithuania','芬兰':'Finland','英国':'United Kingdom','荷兰':'Netherlands','葡萄牙':'Portugal','西班牙':'Spain','阿尔巴尼亚':'Albania','加纳':'Ghana','南非':'South Africa','塞内加尔':'Senegal','尼日利亚':'Nigeria','摩洛哥':'Morocco','加拿大':'Canada','古巴':'Cuba','墨西哥':'Mexico','尼加拉瓜':'Nicaragua','美国':'United States','哥伦比亚':'Colombia','巴西':'Brazil','智利':'Chile','阿根廷':'Argentina','新西兰':'New Zealand','澳大利亚':'Australia','黑山':'Montenegro','约旦':'Jordan'};
  const catalogue = window.ATLAS_EN || {};
  const names = Object.fromEntries(Object.entries(catalogue).map(([id, record]) => [id, record.name]));
  if (!embedded) {
    const switcher = document.createElement('a');
    switcher.href = atlasLangTarget(location.href, !english).href;
    switcher.textContent = english ? '中文' : 'EN';
    switcher.style.cssText = 'color:inherit;font-size:12px;white-space:nowrap;margin-left:6px';
    switcher.setAttribute('aria-label',english?'Switch to Chinese':'Switch to English');
    document.querySelector('#header .title-wrap').append(switcher);
    const guide=document.createElement('a');
    guide.href=english?'/en/routes.html':'/routes.html';
    guide.textContent=english?'Travel guide':'旅行指南';
    guide.style.cssText='display:block;color:inherit;font-size:12px;margin-top:4px;text-decoration:underline;text-underline-offset:3px';
    document.querySelector('#sidebar-header').append(guide);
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
    note.textContent=`${MUSEUMS.length} places · English summaries and visitor notes.`;
    note.style.cssText='font-size:11px;color:#adb5bd;margin:6px 0';
    search.after(note);
    const originalFilter=getFilteredMuseums;
    window.getFilteredMuseums=function(){
      const q=searchText.toLowerCase();
      if(!q)return originalFilter();
      const saved=searchText;searchText='';
      try{return originalFilter().filter(m=>[m.name,m.country,m.region,m.address,names[m.id],catalogue[m.id]?.location,countries[m.country],regions[m.region]].some(v=>v&&v.toLowerCase().includes(q)));}
      finally{searchText=saved;}
    };
  }

  // Editorial verification standard: three states readers can scan at a glance.
  // Detailed visitor arrangements stay as a secondary label; access is never inferred from opening hours alone.
  const detailLabels = {
    open:['可参观（资料显示）','Public access listed'],
    guided:['预约／导览','Booking / guided tour'],
    exterior:['仅公共外部','Public exterior only'],
    partial:['局部开放（曾实访）','Partial access (observed)'],
    closed:['暂停开放','Closed to visitors'],
    construction:['施工中','Under construction'],
    lost:['建筑已拆除','Demolished historic site'],
    unknown:['参观方式未标注','Visitor arrangements not listed']
  };
  const accessIds = {
    open:[27,57,176,177,263,264,286,287,293,366,104,368,369,373,374,375,377,378,379,380,103,384,389,109,108,390,111,105,107,110,391,207,407,409,411],
    guided:[28,166,274,367,370,371,372,376,381,382,383,385,386,387,388,392,393,394,395,396,206,397,205,398,400,204,401,402,403,405,406,202,408,410,412,413,415,416,417,106,112,418],
    exterior:[41,55,399],
    partial:[],
    closed:[62,268,203,404,414,434],
    construction:[174,295],
    lost:[178]
  };
  const accessById = Object.fromEntries(Object.entries(accessIds).flatMap(([status,ids])=>ids.map(id=>[id,status])));
  const detailOf = id => accessById[id] || 'unknown';
  const closedTrustIds = new Set([...accessIds.closed, ...accessIds.construction, ...accessIds.lost]);
  const verifiedTrustIds = new Set(MUSEUMS.filter(m => m.verifiedAt || catalogue[m.id]?.visitChecked).map(m => m.id));
  const trustOf = id => window.PLACE_INFO?.[id]?.status || (closedTrustIds.has(id) ? 'closed' : (verifiedTrustIds.has(id) ? 'verified' : 'unconfirmed'));
  const trustLabels = {
    all:['全部核验状态','All verification states'],
    verified:['已核','Verified'],
    unconfirmed:['待核','To confirm'],
    closed:['暂停开放','Closed']
  };
  const trustLong = {
    verified:['已核：参观信息经官方或实地来源核对（标注日期），出行前仍请复核。','Verified: visitor details checked against an official or field source (dated); reconfirm before travel.'],
    unconfirmed:['待核：沿用原目录资料，尚未独立复核，出行前请确认。','To confirm: catalogue record not yet independently re-checked; confirm before travel.'],
    closed:['暂停开放：已知关闭、施工中或建筑已不存，请勿据此安排行程。','Closed: known closure, construction or lost building; do not plan a visit on this record.']
  };
  const trustLabel = key => trustLabels[key][english?1:0];
  const localNotes = {
    41:['作者实访：仅公共外墙；不进入现役监狱。','Author visit: public murals only; no prison admission.'],
    62:['作者2026年8月未获准入内；最新状态待确认。','Author denied entry in August 2026; reconfirm current status.'],
    174:['住宿专题资料：2026-12-23，翻修，计划2027年重开；须向经营方确认。','Accommodation guide, 2026-12-23: renovation, planned 2027 reopening; confirm with operator.'],
    178:['历史位置仍予保留，并非现存监狱建筑。','Historic location retained in the atlas; prison building no longer survives.'],
    268:['原目录记录因结构及地震风险评估关闭，重开日期待确认。','Catalogue records closure for structural and earthquake-risk assessment; reopening unconfirmed.'],
    295:['作者实访：施工中，未开放。请勿进入施工区域。','Author visit: construction in progress, no public entry.']
  };
  let accessFilter = 'all';
  for (const key of ['status', 'access']) {
    const value = params.get(key);
    if (value && value !== 'all' && Object.hasOwn(trustLabels, value)) { accessFilter = value; break; }
  }
  const trustCounts = {all: MUSEUMS.length, verified:0, unconfirmed:0, closed:0};
  MUSEUMS.forEach(m => { trustCounts[trustOf(m.id)]++; });
  const accessControl = document.createElement('div');
  accessControl.id = 'access-filter';
  const accessSelect = document.createElement('select');
  accessSelect.id = 'access-select';
  accessSelect.setAttribute('aria-label',english?'Filter by editorial verification':'按资料核验状态筛选');
  Object.keys(trustLabels).forEach(key=>{
    const option=document.createElement('option');option.value=key;option.textContent=trustLabel(key)+' · '+trustCounts[key];accessSelect.append(option);
  });
  accessSelect.value=accessFilter;
  const resultCount=document.createElement('span');
  resultCount.id='access-count';resultCount.setAttribute('aria-live','polite');
  const resetAccess=document.createElement('button');
  resetAccess.type='button';
  resetAccess.textContent=english?'Reset':'清除';
  resetAccess.setAttribute('aria-label',english?'Clear verification filter':'清除核验状态筛选');
  resetAccess.style.cssText='font:inherit;font-size:12px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;padding:4px 8px;cursor:pointer';
  resetAccess.hidden=accessFilter==='all';
  resetAccess.addEventListener('click',()=>{accessSelect.value='all';accessSelect.dispatchEvent(new Event('change'));});
  accessControl.append(accessSelect,resultCount,resetAccess);
  document.getElementById('view-toggle').after(accessControl);
  const trustLegend=document.createElement('p');
  trustLegend.className='trust-legend';
  trustLegend.textContent=english
    ? 'Verified: checked against an official or field source, dated. To confirm: catalogue record not yet re-checked. Closed: known closure, construction or lost building. Reconfirm before travel.'
    : '已核：参观信息经官方或实地来源核对并标注日期；待核：原目录资料尚未独立复核；暂停开放：已知关闭、施工或建筑不存。出行前请再次确认。';
  accessControl.after(trustLegend);
  accessSelect.addEventListener('change',()=>{
    accessFilter=accessSelect.value;
    resetAccess.hidden=accessFilter==='all';
    const next=new URL(location.href);
    next.searchParams.delete('access');
    if(accessFilter==='all')next.searchParams.delete('status');else next.searchParams.set('status',accessFilter);
    history.replaceState(history.state,'',next);
    const switcher=document.querySelector('#header .title-wrap a[aria-label^="Switch to"]');
    if(switcher){switcher.href=atlasLangTarget(next.href,!english).href;}
    if(floatingVisible)hideFloatingPopup();
    renderList();
  });
  function badgeFor(id) {
    const badge=document.createElement('span');
    const status=trustOf(id);
    badge.className='access-badge';badge.dataset.status=status;badge.textContent=trustLabel(status);
    badge.title=trustLong[status][english?1:0];
    return badge;
  }

  const filterBySearch=getFilteredMuseums;
  window.getFilteredMuseums=function(){
    const items=filterBySearch();
    return accessFilter==='all'?items:items.filter(m=>trustOf(m.id)===accessFilter);
  };
  // Keep the original atlas document and its check-in storage intact.
  const title = document.querySelector('#header h1');
  if (title && !embedded) {
    const link = document.createElement('a');
    link.href = english ? '/en/' : '/';
    link.textContent = title.textContent;
    link.title = english ? 'Back to World Prison Museums' : '返回世界监狱博物馆首页';
    link.setAttribute('aria-label', link.title);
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
    articleRequest++;
    openPanel = key;
    if (key === 'giscus') loadAtlasComments();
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
  const groups = [];
  function syncMapMarkers() {
    if (!map) return;
    while (groups.length) groups.pop().remove();
    const zoom = map.getZoom();
    const radius = narrow.matches ? 43 : 35;
    const bins = [];
    const singles = new Set();
    for (const m of getFilteredMuseums()) {
      const pin = markers[m.id];
      if (!pin) continue;
      if (zoom >= 12) { singles.add(pin); continue; }
      const ll = pin.getLatLng(), pt = map.project(ll, zoom);
      const near = bins.find(b => b.pt.distanceTo(pt) < radius);
      if (near) { near.bounds.extend(ll); near.ids.push(m.id); }
      else bins.push({pt, bounds:L.latLngBounds([ll]), ids:[m.id], pin});
    }
    for (const b of bins) {
      const n = b.ids.length;
      if (n === 1) { singles.add(b.pin); continue; }
      const label = english ? 'Zoom to '+n+' places' : '放大查看 '+n+' 处地点';
      const icon = L.divIcon({className:'atlas-cluster',iconSize:[radius,radius],
        html:'<span>'+n+'</span>'});
      const group = L.marker(b.pin.getLatLng(),{icon,title:label,riseOnHover:true}).addTo(map);
      group.getElement().setAttribute('aria-label',label);
      group.atlasIds = b.ids;
      group.on('click', () => {
        closeDetails();
        const level = Math.max(zoom+1, Math.min(zoom+4,map.getBoundsZoom(b.bounds,false,[60,60])));
        map.setView(b.bounds.getCenter(),Math.min(12,level));
      });
      groups.push(group);
    }
    for (const pin of Object.values(markers)) {
      if (singles.has(pin)) { if (!map.hasLayer(pin)) pin.addTo(map); }
      else if (map.hasLayer(pin)) pin.remove();
    }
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
    if (english && currentView === 'timeline') {
      const eras = {ancient:'Ancient & medieval',colonial:'Colonial era',c19:'Prison reform',early20:'Early 20th century',ww2:'World War II',coldwar:'Cold War',modern:'Contemporary reuse',unknown:'Unclassified'};
      const short = {ancient:'Ancient',colonial:'Colonial',c19:'19th c.',early20:'Early 20th',ww2:'WWII',coldwar:'Cold War',modern:'Modern',unknown:'Unknown'};
      document.querySelectorAll('.tl-era').forEach(el => {
        const key=el.id.slice(4), heading=el.querySelector('.tl-era-header > span');
        if (heading && heading.firstChild) heading.firstChild.textContent=eras[key]+' ';
        const count=el.querySelector('.tl-era-count'); if(count)count.textContent=count.textContent.replace('个','places');
      });
      document.querySelectorAll('.tl-nav-node').forEach(el=>{el.querySelector('.tl-nav-label').textContent=short[el.id.slice(4)]||'';});
      document.querySelectorAll('.tl-item').forEach(el=>{
        const id=Number(el.getAttribute('onclick').match(/\d+/)?.[0]);
        const m=MUSEUMS.find(x=>x.id===id);
        if(m&&catalogue[id]){
          el.querySelector('.tl-name').textContent=(m.category==='hotel'?'🏨 ':'')+catalogue[id].name;
          el.querySelector('.tl-country').textContent=countries[m.country]||m.country;
        }
      });
    }
    if(english && !getFilteredMuseums().length) document.getElementById('museum-list').textContent='No matching places.';
    const filtered=getFilteredMuseums();
    resultCount.textContent=english?filtered.length+' places':filtered.length+' 处';
    for(const m of filtered){
      const item=document.getElementById('item-'+m.id);
      if(item)item.querySelector('.item-meta').append(document.createTextNode(' '),badgeFor(m.id));
    }
    if(currentView==='timeline'){
      document.querySelectorAll('.tl-item').forEach(el=>{
        const id=Number(el.getAttribute('onclick').match(/\d+/)?.[0]);
        el.querySelector('.tl-name')?.append(document.createElement('br'),badgeFor(id));
      });
    }
    syncMapMarkers();
    // Keyboard users can trigger the same existing item and check-in actions.
    document.querySelectorAll('.museum-item,.tl-item,.item-check,.tl-check,.tl-era-header,.tl-nav-node').forEach(el => {
      el.tabIndex = 0;
      el.setAttribute('role','button');
      if (el.matches('.item-check,.tl-check')) {
        el.setAttribute('aria-label',english?'Toggle visited status':'切换打卡状态');
        if (english) el.title='Toggle visited status';
        el.setAttribute('aria-pressed',String(el.classList.contains('checked')));
      }
      el.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); e.stopPropagation(); el.click(); }
      });
    });
  };
  if (english) {
    const originalPopup = showPopup, originalToggle=toggleCheck, originalShare=showShareCard;
    function updateVisitButtons() {
      const btn=document.querySelector('.popup-check-btn');
      if(btn)btn.textContent=checkedSet.has(Number(btn.dataset.id))?'✓ Visited':'Mark as visited';
      const share=document.querySelector('.popup-share-btn'); if(share)share.textContent='Share visit';
    }
    window.showPopup=function(museum) {
      originalPopup(museum);
      const entry=catalogue[museum.id];
      if(!entry)return;
      const header=floatingInner.querySelector('.popup-name');
      header.textContent=entry.name;
      floatingInner.querySelector('.popup-region').textContent=(regions[museum.region]||museum.region)+' · '+(countries[museum.country]||museum.country);
      const img=floatingInner.querySelector('img'); if(img)img.alt=entry.name;
      const body=floatingInner.querySelector('.popup-body');
      const source=body.querySelector('.popup-sources');
      const website=body.querySelector('.popup-website')?.closest('.popup-info-row');
      body.replaceChildren();
      function add(tag, title, content, parent=body) {
        const el=document.createElement(tag); if(title){const b=document.createElement('strong');b.textContent=title;el.append(b,document.createElement('br'));}
        if(content)el.append(document.createTextNode(content)); parent.append(el);return el;
      }
      add('p','',entry.desc).className='popup-desc';
      add('p','Location',entry.location).className='popup-desc';
      const trip=add('p','Visiting information',entry.travel);trip.className='popup-desc';
      if(entry.visitSource && entry.visitChecked){const check=add('p','Visitor source checked: '+entry.visitChecked,'');check.className='popup-desc';const link=document.createElement('a');link.href=entry.visitSource;link.target='_blank';link.rel='noopener noreferrer';link.textContent=entry.visitSourceLabel||'Visitor information';check.append(link);}
      const note=add('p','', entry.visitChecked?'Source details are a dated snapshot, not live availability. Confirm access, prices and opening times before travelling.':'Visitor information is based on the original catalogue and author notes, not a live check. Confirm access, prices and opening times before travelling.');note.style.cssText='font-size:11px;opacity:.8;margin:8px 0';
      if(!markers[museum.id])add('p','','Map coordinates not confirmed.').className='popup-desc';
      if(website){website.querySelector('a').textContent='Official / listed website';body.append(website);}
      if(source){
        source.querySelector('strong').textContent='Sources in the original catalogue';
        source.querySelectorAll('a').forEach((a,i)=>{try{a.textContent='Source '+(i+1)+' · '+new URL(a.href).hostname;}catch{a.textContent='Source '+(i+1);}});
        const stamp=source.querySelector('small'); if(stamp)stamp.textContent='Original record checked: '+museum.verifiedAt;
        body.append(source);
      }
      const details=add('details','','');details.style.cssText='font-size:12px;margin:12px 0;overflow-wrap:anywhere';
      add('summary','','Original Chinese record',details);
      add('p','',museum.name,details);
      if(museum.desc)add('p','',museum.desc,details).style.whiteSpace='pre-line';
      for(const field of ['address','ticket','hours'])if(museum[field])add('p','',museum[field],details);
      updateVisitButtons();
      positionFloatingPopup(markers[museum.id]);
    };
    window.toggleCheck=function(...args){const result=originalToggle(...args);updateVisitButtons();return result;};
    window.showShareCard=function(id){originalShare(id);const m=MUSEUMS.find(x=>x.id===id);if(!m)return;
      document.getElementById('sc-name').textContent=names[id]||m.name;
      document.getElementById('sc-country').textContent='🌍 '+(countries[m.country]||m.country);
      document.getElementById('sc-region').textContent=regions[m.region]||m.region;
      document.getElementById('sc-date').textContent=checkedDates[id]?'📅 '+checkedDates[id]:'Visit date unknown';
    };
  }

  const showTranslated=showPopup;
  window.showPopup=function(museum){
    showTranslated(museum);
    const body=floatingInner.querySelector('.popup-body');
    if(!body)return;
    const block=document.createElement('div');
    block.className='access-detail';
    const title=document.createElement('strong');
    title.textContent=english?'Editorial verification':'资料核验';
    const status=trustOf(museum.id);
    const detailLabel=document.createElement('span');
    detailLabel.className='access-detail-label';
    detailLabel.textContent=detailLabels[detailOf(museum.id)][english?1:0];
    block.append(title,document.createTextNode(' '),badgeFor(museum.id),document.createTextNode(' '),detailLabel);
    const note=document.createElement('p');
    const entry=catalogue[museum.id];
    const record=MUSEUMS.find(m=>m.id===museum.id);
    note.textContent=localNotes[museum.id]?.[english?1:0] ||
      (entry?.visitChecked
        ? (english?'Visitor information checked '+entry.visitChecked+'. Reconfirm before travel.':'参观资料核对于 '+entry.visitChecked+'。出行前请再次确认。')
        : record?.verifiedAt
          ? (english?'Record checked '+record.verifiedAt+' against the listed sources. Reconfirm before travel.':'条目资料核对于 '+record.verifiedAt+'（见下方来源）。出行前请再次确认。')
          : trustLong[status][english?1:0]);
    block.append(note);
    if(entry?.visitSource){
      const link=document.createElement('a');link.href=entry.visitSource;link.target='_blank';link.rel='noopener noreferrer';
      link.textContent=english?'Visitor source ↗':'参观资料来源 ↗';block.append(link);
    }
    body.prepend(block);
    // Images decode without blocking rendering the visitor details.
    const image=floatingInner.querySelector('img');if(image)image.decoding='async';
    positionFloatingPopup(markers[museum.id]);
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
    // Initial view is already below the small-marker threshold.
    previousSmallMarkers = true;
    originalInit();
    updateMenu();
    if (narrow.matches) map.setView([25,10],1.5);
    else map.fitBounds([[-65,-175],[78,175]],{padding:[16,16],maxZoom:3});
    refreshMarkerScale();
    map.on('zoomend',refreshMarkerScale);
    map.on('zoomend',syncMapMarkers);
    narrow.addEventListener('change',syncMapMarkers);
    resizeMap();
    const closer = document.querySelector('.floating-popup-close');
    if (closer) closer.setAttribute('aria-label',english?'Close place details':'关闭地点详情');
    if (embedded) {
      // The parent page controls activation; keep vertical page scrolling available.
      sidebar.inert = true;
      map.scrollWheelZoom.disable();
      resizeMap();
      map.fitBounds([[-65,-175],[78,175]],{padding:[10,10],maxZoom:3});
    } else {
      const museumId = Number(params.get('museum'));
      const panel = params.get('panel');
      const articleId = Number(params.get('article'));
      if (museumId > 0 && MUSEUMS.some(m => m.id === museumId)) {
        // Wait for the responsive map layout before opening a specific pin.
        setTimeout(() => flyToMuseum(museumId), 100);
      } else if (panel && panelNames[panel]) {
        setAtlasPanel(panel);
        if (articleId > 0) {
          setTimeout(() => {
            if (panel === 'travel' && typeof showTravelArticle === 'function') showTravelArticle(articleId);
            if (panel === 'history' && typeof showHistoryArticle === 'function') showHistoryArticle(articleId);
          }, 150);
        }
      }
    }
  };
  updateMenu();
})();

