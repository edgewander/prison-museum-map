/* Shared journey UI for the existing atlas map (zh/en, iframe and standalone).
 * Reuses MUSEUMS, markers, renderList, updateStats, setView, showPopup.
 * Adds: three-state markers, wish / date controls, country filter, cross-tab refresh.
 */
(function () {
  'use strict';
  var J = window.PrisonJourney;
  if (!J || typeof MUSEUMS === 'undefined') return;
  var english = document.documentElement.lang === 'en' || location.pathname.indexOf('/en/') === 0;
  var T = english
    ? { wish: 'Wishlist', want: 'Want to go', wanted: 'On wishlist', date: 'Visit date', country: 'All countries', failed: 'Could not save. Please try again.' }
    : { wish: '想去', want: '想去', wanted: '已想去', date: '到访日期', country: '全部国家', failed: '保存失败，请重试。' };
  var VISITED = '#1f4f3e', WISH = '#b08a4a', UNVISITED = '#9aa0a0';
  var journeyCountry = '';

  function idOf(x) { return String(x); }
  function stateOf(id) {
    var r = J.getState().records[idOf(id)];
    return { visited: !!(r && r.visited), wish: !!(r && r.wish && !r.visited), date: r && r.date ? r.date : '' };
  }
  function fail(e) { try { window.alert(T.failed + (e && e.message ? ' (' + e.message + ')' : '')); } catch (_) {} }

  // ---- sync the legacy read-only variables used by the existing atlas code ----
  function syncState() {
    var st = J.getState();
    var set = new Set(), dates = {}, wishes = new Set();
    Object.keys(st.records).forEach(function (k) {
      var r = st.records[k];
      if (r.visited) { set.add(Number(k)); if (r.date) dates[k] = r.date; }
      if (r.wish && !r.visited) wishes.add(Number(k));
    });
    checkedSet = set;
    checkedDates = dates;
    wishSet = wishes;
  }
  function refreshUI() {
    syncState();
    try { updateStats(); } catch (e) {}
    try { renderList(); } catch (e) {}
    try { Object.keys(markers).forEach(function (id) { updateMarker(Number(id)); }); } catch (e) {}
    decoratePopup();
    decorateStats();
  }

  // ---- three-state markers (reuse existing Leaflet markers, no new map) ----
  var prevIcon = window.createMarkerIcon;
  window.createMarkerIcon = function (museum, forceChecked) {
    var s = stateOf(museum.id);
    var visited = forceChecked !== undefined ? forceChecked : s.visited;
    var wish = !visited && s.wish;
    var color = visited ? VISITED : (wish ? WISH : UNVISITED);
    var small = false;
    try { small = !!(map && map.getZoom() <= 4); } catch (e) {}
    var isHotel = museum.category === 'hotel';
    if (small) {
      var size = visited ? 14 : 11;
      return L.divIcon({ className: 'atlas-map-dot', iconSize: [size, size], iconAnchor: [size / 2, size / 2],
        html: '<span style="display:block;width:100%;height:100%;border-radius:50%;background:' + color + ';border:1px solid #fff;box-shadow:0 1px 3px #0009"></span>' });
    }
    var label = visited ? '✓' : (wish ? '★' : (isHotel ? 'H' : museum.id));
    var big = visited ? 32 : (wish ? 30 : (isHotel ? 28 : 28));
    return L.divIcon({
      className: '',
      html: '<div style="width:' + big + 'px;height:' + big + 'px;border-radius:' + (isHotel ? '4px' : '50% 50% 50% 0') +
        ';transform:rotate(' + (isHotel ? '0deg' : '-45deg') + ');background:' + color +
        ';border:2px solid rgba(255,255,255,0.9);box-shadow:0 2px 6px rgba(0,0,0,0.35);display:flex;align-items:center;justify-content:center;' +
        '"><span style="transform:rotate(' + (isHotel ? '0deg' : '45deg') + ');color:#fff;font-size:' +
        (visited ? 14 : (wish ? 13 : (isHotel ? 13 : 9))) + 'px;font-weight:700;">' + label + '</span></div>',
      iconSize: [big, big], iconAnchor: [big / 2, big], popupAnchor: [0, -big]
    });
  };

  // ---- filter by country and by wish state ----
  var prevFiltered = window.getFilteredMuseums;
  window.getFilteredMuseums = function () {
    var list = prevFiltered();
    if (journeyCountry) list = list.filter(function (m) { return String(m.country) === journeyCountry; });
    if (currentView === 'wish') list = list.filter(function (m) { return wishSet.has(m.id); });
    return list;
  };

  // ---- list + popup decorations ----
  var prevRenderList = window.renderList;
  window.renderList = function () {
    prevRenderList();
    if (currentView === 'timeline') return;
    document.querySelectorAll('#museum-list .museum-item').forEach(function (el) {
      if (el.querySelector('.journey-wish-btn')) return;
      var id = idOf(el.id.replace('item-', ''));
      var s = stateOf(id);
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'journey-wish-btn' + (s.wish ? ' on' : '');
      b.dataset.id = id;
      b.textContent = s.wish ? '★' : '☆';
      b.title = s.wish ? T.wanted : T.want;
      b.setAttribute('aria-label', s.wish ? T.wanted : T.want);
      b.setAttribute('aria-pressed', String(s.wish));
      el.appendChild(b);
    });
  };

  var prevPopup = window.showPopup;
  window.showPopup = function (museum) {
    prevPopup(museum);
    decoratePopup(museum);
  };

  function decoratePopup(museum) {
    var inner = document.querySelector('.floating-popup-inner');
    if (!inner || !inner.querySelector('.popup-check-btn')) return;
    var btn = inner.querySelector('.popup-check-btn');
    var id = idOf(btn.dataset.id || (museum && museum.id));
    if (!id || id === 'undefined') return;
    var s = stateOf(id);
    var box = inner.querySelector('.journey-tools');
    if (!box) {
      box = document.createElement('div');
      box.className = 'journey-tools';
      btn.insertAdjacentElement('afterend', box);
    }
    box.innerHTML =
      '<button type="button" class="journey-wish-btn' + (s.wish ? ' on' : '') + '" data-id="' + id + '" aria-pressed="' + s.wish + '">' +
        (s.wish ? '★ ' + T.wanted : '☆ ' + T.want) + '</button>' +
      '<label class="journey-date-label"><span>' + T.date + '</span>' +
        '<input type="date" class="journey-date" data-id="' + id + '" value="' + s.date + '"></label>';
    btn.textContent = s.visited ? (english ? '✓ Visited' : '✅ 已打卡！') : (english ? 'Mark as visited' : '📍 标记为已打卡');
    btn.classList.toggle('checked', s.visited);
    var share = inner.querySelector('.popup-share-btn');
    if (share) share.style.display = s.visited ? 'block' : 'none';
    // The extra controls change the popup height; re-clamp it inside the viewport.
    try { positionFloatingPopup(markers[Number(id)] || markers[id]); } catch (e) {}
  }
  function decorateStats() {
    var overlay = document.getElementById('stats-overlay');
    if (!overlay || !overlay.classList.contains('show')) return;
    var st = J.stats(catalogue());
    var want = document.getElementById('st-want'), countries = document.getElementById('st-countries');
    if (want) want.textContent = st.wishes;
    if (countries) countries.textContent = st.countries;
  }
  function catalogue() {
    return MUSEUMS.map(function (m) { return { id: String(m.id), country: m.country }; });
  }

  // ---- controls injection ----
  function injectControls() {
    var vt = document.getElementById('view-toggle');
    if (vt && !document.getElementById('btn-wish')) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'view-btn'; b.id = 'btn-wish'; b.textContent = T.wish;
      b.onclick = function () { setView('wish', b); };
      vt.appendChild(b);
    }
    var hdr = document.getElementById('sidebar-header');
    if (hdr && !document.getElementById('journey-country')) {
      var sel = document.createElement('select');
      sel.id = 'journey-country'; sel.className = 'journey-country'; sel.setAttribute('aria-label', T.country);
      var all = document.createElement('option'); all.value = ''; all.textContent = T.country; sel.appendChild(all);
      var seen = {};
      MUSEUMS.forEach(function (m) { seen[String(m.country)] = true; });
      Object.keys(seen).sort().forEach(function (c) {
        var o = document.createElement('option'); o.value = c; o.textContent = c; sel.appendChild(o);
      });
      hdr.appendChild(sel);
    }
  }

  // ---- events ----
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.journey-wish-btn');
    if (!b) return;
    e.stopPropagation(); e.preventDefault();
    var id = idOf(b.dataset.id), s = stateOf(id);
    J.setWish(id, !s.wish).catch(fail);
  });
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t && t.classList && t.classList.contains('journey-date')) {
      J.setDate(idOf(t.dataset.id), t.value || '').catch(fail);
    }
    if (t && t.id === 'journey-country') {
      journeyCountry = t.value;
      try { renderList(); } catch (err) {}
    }
  });

  // ---- boot ----
  injectControls();
  J.setPlaces(catalogue());
  J.ready().then(refreshUI).catch(function (e) {
    fail(e);
    // Never replace valid data with empty state: keep last-known variables untouched.
  });
  J.on(function () { refreshUI(); });
})();
