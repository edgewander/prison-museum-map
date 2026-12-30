/* Homepage destination search: filter the shared atlas index by destination or purpose.
 * Data: data/search-index.js (generated from atlas.html by tools/build_search_index.py).
 * Supports ?q= and ?purpose= so a search can be linked or bookmarked.
 */
(function () {
  var data = window.PRISON_SEARCH;
  var form = document.getElementById('home-search-form');
  var input = document.getElementById('home-search-input');
  var panel = document.getElementById('home-search-results');
  if (!data || !form || !input || !panel) return;

  var en = document.documentElement.lang === 'en';
  var statusEl = document.getElementById('home-search-status');
  var listEl = document.getElementById('home-search-list');
  var chips = Array.prototype.slice.call(form.querySelectorAll('.purpose-chip'));
  var purposes = data.purposes || [];
  var labelOf = {};
  purposes.forEach(function (p) { labelOf[p.id] = en ? p.en : p.zh; });

  var places = data.places.map(function (p) {
    var purposeLabels = p.purpose.map(function (id) { return labelOf[id] || id; });
    return {
      raw: p,
      hay: [p.name, p.en, p.country, p.countryEn, p.region, p.regionEn, p.location, p.address]
        .concat(purposeLabels).join(' ').toLowerCase()
    };
  });

  var state = { q: '', purpose: 'all', active: -1, open: false };
  var current = [];
  var LIMIT = 48;
  var TEXT = en ? {
    found: function (n, total) { return n + ' of ' + total + ' places'; },
    idle: '440 places. Search a country, region or city, or choose a purpose above.',
    more: function (shown, total) { return 'Showing the first ' + shown + ' of ' + total + ' places — refine your search.'; },
    empty: 'No matching places. Try a country or city name, or switch the purpose back to All.',
    popular: 'Browse by destination',
    closed: 'Closed to visitors',
    status: 'Editorial status'
  } : {
    found: function (n, total) { return '找到 ' + n + ' 处 · 共 ' + total + ' 处地点'; },
    idle: '共 ' + places.length + ' 处地点。输入国家、地区或城市，或在上方选择一种目的。',
    more: function (shown, total) { return '显示前 ' + shown + ' 处 · 共 ' + total + ' 处，继续输入可缩小范围。'; },
    empty: '没有匹配的地点。试试国家名、城市名，或把目的切回「全部」。',
    popular: '按目的地看看',
    closed: '暂停开放',
    status: '资料核验状态'
  };

  function normalize(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function matches(item, q, purpose) {
    var p = item.raw;
    if (purpose !== 'all' && p.purpose.indexOf(purpose) < 0) return false;
    if (!q) return true;
    var tokens = q.split(' ');
    for (var i = 0; i < tokens.length; i++) {
      if (item.hay.indexOf(tokens[i]) < 0) return false;
    }
    return true;
  }

  function rank(item, q) {
    if (!q) return 2;
    var p = item.raw;
    var name = normalize(p.name), enName = normalize(p.en);
    if (name.indexOf(q) === 0 || enName.indexOf(q) === 0) return 0;
    if (name.indexOf(q) >= 0 || enName.indexOf(q) >= 0) return 1;
    return 2;
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  // V17: results open the place's own guide page first; the atlas is the fallback / secondary view.
  function resultHref(p) {
    var path = (window.PLACE_PAGES || {})[String(p.id)];
    if (path) return en ? '/en' + path : path;
    return (en ? '/en/atlas.html?' : '/atlas.html?') + 'museum=' + p.id;
  }

  function popularCountries() {
    var counts = {}, names = {};
    places.forEach(function (item) {
      var p = item.raw;
      var key = en ? p.countryEn : p.country;
      if (!key) return;
      counts[key] = (counts[key] || 0) + 1;
      names[key] = key;
    });
    return Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; }).slice(0, 6);
  }

  function renderIdle() {
    statusEl.textContent = TEXT.idle;
    listEl.innerHTML = '';
    var wrap = el('li', 'search-popular');
    wrap.appendChild(el('span', 'search-popular-label', TEXT.popular));
    popularCountries().forEach(function (name) {
      var b = el('button', 'search-popular-chip', name);
      b.type = 'button';
      b.addEventListener('click', function () {
        input.value = name;
        state.q = normalize(name);
        render(true);
        input.focus();
      });
      wrap.appendChild(b);
    });
    listEl.appendChild(wrap);
  }

  function render(forceOpen) {
    var q = state.q;
    var purpose = state.purpose;
    var idle = !q && purpose === 'all';
    if (idle) {
      current = [];
      state.active = -1;
      if (forceOpen || state.open) {
        renderIdle();
        openPanel();
      }
      return;
    }
    var found = places.filter(function (item) { return matches(item, q, purpose); });
    found.sort(function (a, b) {
      var diff = rank(a, q) - rank(b, q);
      if (diff) return diff;
      return a.raw.name.localeCompare(b.raw.name, 'zh-Hans-CN');
    });
    var routeMatches = q && purpose === 'all' ? (data.routes || []).filter(function(route) {
      var hay = normalize([route.zh, route.en, route.keywords].join(' '));
      return q.split(' ').every(function(token) { return hay.indexOf(token) >= 0; });
    }) : [];
    current = found.concat(routeMatches);
    statusEl.textContent = found.length ? TEXT.found(found.length, places.length) : TEXT.empty;
    listEl.innerHTML = '';
    if (routeMatches.length) {
      statusEl.textContent = (found.length ? TEXT.found(found.length, places.length) + ' · ' : '') + (en ? routeMatches.length + ' travel route(s)' : routeMatches.length + ' 条旅行线路');
    }
    if (!found.length && !routeMatches.length) {
      openPanel();
      return;
    }
    var shown = found.slice(0, LIMIT);
    if (found.length > LIMIT) {
      listEl.appendChild(el('li', 'search-more-note', TEXT.more(LIMIT, found.length)));
    }
    routeMatches.forEach(function(route, index) {
      var li = el('li', 'search-item');
      var a = el('a', 'search-result');
      a.href = en ? route.enPath : route.zhPath;
      a.id = 'search-route-' + index;
      a.tabIndex = -1;
      var main = el('span', 'sr-main');
      main.appendChild(el('strong', '', en ? route.en : route.zh));
      main.appendChild(el('span', 'sr-where', en ? 'Travel itinerary' : '主题旅行线路'));
      a.appendChild(main);
      li.appendChild(a); listEl.appendChild(li);
      a.addEventListener('mouseenter', function () { setActive(index); });
      a.addEventListener('focus', function () { setActive(index); });
    });
    shown.forEach(function (item, index) {
      var p = item.raw;
      var li = el('li', 'search-item');
      var a = el('a', 'search-result');
      a.href = resultHref(p);
      a.id = 'search-result-' + index;
      a.setAttribute('data-place-id', String(p.id));
      a.tabIndex = -1;

      var main = el('span', 'sr-main');
      main.appendChild(el('strong', '', en && p.en ? p.en : p.name));
      if (en && p.name) main.appendChild(el('span', 'sr-alt', p.name));
      main.appendChild(el('span', 'sr-where', (en ? p.countryEn + ' · ' + p.regionEn : p.country + ' · ' + p.region)));
      a.appendChild(main);

      var tags = el('span', 'sr-tags');
      p.purpose.forEach(function (id) {
        var tag = el('em', 'sr-purpose', labelOf[id] || id);
        tag.setAttribute('data-purpose', id);
        tags.appendChild(tag);
      });
      if (p.status === 'closed') tags.appendChild(el('em', 'sr-closed', TEXT.closed));
      a.appendChild(tags);

      a.addEventListener('mouseenter', function () { setActive(index + routeMatches.length); });
      a.addEventListener('focus', function () { setActive(index + routeMatches.length); });
      li.appendChild(a);
      listEl.appendChild(li);
    });
    state.active = -1;
    openPanel();
  }

  function setActive(i) {
    var links = listEl.querySelectorAll('.search-result');
    if (!links.length) return;
    state.active = (i + links.length) % links.length;
    links.forEach(function (link, idx) {
      var on = idx === state.active;
      link.classList.toggle('active', on);
      link.tabIndex = on ? 0 : -1;
    });
    var active = links[state.active];
    if (active) {
      input.setAttribute('aria-activedescendant', active.id);
      if (active.scrollIntoView) active.scrollIntoView({ block: 'nearest' });
    }
  }

  function openPanel() {
    panel.hidden = false;
    state.open = true;
    input.setAttribute('aria-expanded', 'true');
  }

  function closePanel() {
    panel.hidden = true;
    state.open = false;
    state.active = -1;
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
  }

  function syncUrl() {
    if (!window.history || !history.replaceState) return;
    var url = new URL(location.href);
    if (state.q) url.searchParams.set('q', state.q); else url.searchParams.delete('q');
    if (state.purpose !== 'all') url.searchParams.set('purpose', state.purpose); else url.searchParams.delete('purpose');
    history.replaceState(history.state, '', url);
  }

  function setPurpose(id, focus) {
    state.purpose = id;
    chips.forEach(function (chip) {
      var on = chip.getAttribute('data-purpose') === id;
      chip.classList.toggle('on', on);
      chip.setAttribute('aria-pressed', String(on));
      if (on && focus) chip.focus();
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      setPurpose(chip.getAttribute('data-purpose'));
      syncUrl();
      render(true);
    });
  });

  input.addEventListener('input', function () {
    state.q = normalize(input.value);
    state.active = -1;
    syncUrl();
    render(false);
  });
  input.addEventListener('search', function () {
    state.q = normalize(input.value);
    state.active = -1;
    syncUrl();
    render(false);
  });
  input.addEventListener('focus', function () {
    if (!state.open) render(true);
  });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (state.open) { e.preventDefault(); closePanel(); }
      return;
    }
    if (e.key === 'ArrowDown' && current.length) {
      e.preventDefault();
      if (!state.open) render(true);
      setActive(state.active + 1);
    } else if (e.key === 'ArrowUp' && current.length) {
      e.preventDefault();
      setActive(state.active - 1);
    }
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (!state.open) { render(true); return; }
    var target = listEl.querySelector('.search-result.active') || listEl.querySelector('.search-result');
    if (target) location.href = target.href;
  });

  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('.home-search')) closePanel();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && state.open && document.activeElement !== input) closePanel();
  });

  // Restore ?q= and ?purpose= from a shared link.
  var params = new URLSearchParams(location.search);
  var initialPurpose = params.get('purpose');
  if (initialPurpose && purposes.some(function (p) { return p.id === initialPurpose && p.id !== 'all'; })) {
    setPurpose(initialPurpose);
  }
  var initialQuery = params.get('q');
  if (initialQuery) {
    input.value = initialQuery;
    state.q = normalize(initialQuery);
  }
  if (state.q || state.purpose !== 'all') render(false);
})();
