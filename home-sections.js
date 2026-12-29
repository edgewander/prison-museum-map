/* PRISON ART · shared content renderer
 * Reads data/shared-content.js so destinations and articles can belong to several sections.
 * V17: featured experience cards, subcategory filters on photo galleries, tag data attributes.
 */
(function () {
  var shared = window.PRISON_SHARED;
  if (!shared) return;
  var en = document.documentElement.lang === 'en';
  var names = (en ? shared.sectionsEn : shared.sections) || shared.sections || {};
  var activeFilters = {};
  var RESP = window.HOME_RESPONSIVE || {};
  function respAttrs(src, big) {
    var e = RESP['/' + String(src || '').replace(/^\/+/, '')];
    if (!e) return '';
    return ' srcset="' + e.srcset + '" sizes="' + (big && e.sizesBig ? e.sizesBig : e.sizes) + '"';
  }

  function otherSections(ids, current) {
    if (!Array.isArray(ids)) return [];
    return ids.filter(function (id) { return id !== current && names[id]; });
  }

  function tagHtml() {
    return '';
  }

  var MAP_ICON = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" focusable="false">'
    + '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    + '<path d="M9 4v14M15 6v14" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';

  // Files may live at the root (legacy uploads) or under assets/...; encode per path segment.
  function imgSrc(file) {
    if (!file) return '';
    if (/^(https?:)?\/\//.test(file)) return file;
    return '/' + String(file).replace(/^\/+/, '').split('/').map(function (seg) {
      return encodeURIComponent(seg).replace(/!/g, '%21').replace(/'/g, '%27');
    }).join('/');
  }

  // Internal links are root-absolute so the same registry works on / and /en/.
  function localizeHref(href) {
    if (!href || /^(https?:|mailto:|tel:|#|\/\/)/.test(href)) return href;
    var path = href.charAt(0) === '/' ? href : '/' + href;
    if (en) {
      path = path.replace(/^\/atlas\.html/, '/en/atlas.html')
        .replace(/^\/stays\.html/, '/en/stays.html')
        .replace(/^\/stories\.html/, '/en/stories.html')
        .replace(/^\/routes\.html/, '/en/routes.html')
        .replace(/^\/vanished\.html/, '/en/vanished.html');
    }
    return path;
  }

  // 首页展示优化：优先复用已有 WebP 缩略图与按展示尺寸生成的优化版。
  var OPT_MAP = {
    'rodeo-hero.webp': 'assets/responsive/hero0-760.webp',
    'cebu-jail.webp': 'cebu-jail-opt.webp',
    '泰国女子监狱按摩.jpg': 'assets/responsive/hero2-480.webp',
    '4. 牛津马尔梅森监狱（Malmaison Oxford）.webp': 'malmaison-oxford-opt.webp',
    'assets/heritage/pudu-2011.jpg': 'assets/heritage/pudu-2011.webp'
  };
  var SMALL_IDS = {25:1,26:1,34:1,55:1,119:1,120:1,173:1,174:1,183:1,226:1,233:1,263:1,296:1};
  var OPT_DIMS = {
    'rodeo-hero.webp': [1200,816], 'cebu-jail.webp': [1080,590],
    '泰国女子监狱按摩.jpg': [600,419],
    '4. 牛津马尔梅森监狱（Malmaison Oxford）.webp': [1200,812],
    'assets/heritage/pudu-2011.jpg': [900,600]
  };
  var HOME_DIMS = {"4":[650,307],"19":[680,454],"25":[1200,904],"26":[1200,904],"27":[1200,904],"28":[1200,900],"29":[1200,904],"30":[1200,904],"31":[1200,904],"33":[800,534],"34":[1200,904],"35":[1200,904],"36":[1200,904],"37":[588,1000],"38":[1080,813],"39":[1080,813],"41":[1080,813],"45":[600,419],"49":[1080,872],"50":[1080,1250],"54":[700,500],"55":[1200,904],"57":[1080,813],"70":[1200,900],"74":[1200,675],"75":[1200,900],"78":[590,393],"90":[1080,813],"102":[1024,685],"106":[840,629],"112":[480,320],"113":[600,360],"118":[600,450],"119":[1200,801],"120":[1200,800],"121":[900,500],"128":[650,389],"140":[600,450],"143":[960,656],"144":[650,408],"148":[1023,767],"157":[650,206],"160":[550,367],"173":[1200,812],"174":[1200,796],"175":[1200,800],"176":[646,364],"183":[1200,687],"184":[900,500],"185":[380,261],"186":[1000,666],"187":[575,865],"192":[600,340],"194":[260,194],"201":[650,408],"204":[550,413],"207":[1200,900],"210":[1200,882],"219":[480,320],"226":[1200,1200],"233":[958,899],"253":[426,454],"257":[575,345],"263":[1080,810],"267":[1200,562],"273":[790,527],"275":[755,505],"277":[780,522],"280":[1024,683],"282":[900,505],"283":[1200,878],"284":[1200,797],"296":[1200,1200],"310":[1200,900],"339":[1200,900]};
  function thumbSrc(file, placeId) {
    if (file) {
      var key = String(file).replace(/^\/+/, '');
      if (OPT_MAP[key]) return '/' + OPT_MAP[key];
    }
    if (placeId != null) {
      var id = String(placeId);
      if (SMALL_IDS[id]) return '/assets/places/' + id + '-sm.webp';
      return '/assets/places/' + id + '.webp';
    }
    return imgSrc(file);
  }
  function imgDims(file, placeId) {
    var dim = null;
    if (file) {
      var key = String(file).replace(/^\/+/, '');
      dim = OPT_DIMS[key] || null;
    }
    if (!dim && placeId != null) dim = HOME_DIMS[String(placeId)] || null;
    return dim ? ' width="' + dim[0] + '" height="' + dim[1] + '"' : '';
  }

  function placeHref(id) {
    var p = (window.PLACE_PAGES || {})[String(id)];
    if (!p) return (en ? '/en/atlas.html?museum=' : '/atlas.html?museum=') + id;
    return en ? '/en' + p : p;
  }

  function placeInfo(id) {
    return (window.PLACE_INFO || {})[String(id)] || null;
  }

  function itemTags(item) {
    if (item.tags && item.tags.length) return item.tags;
    return (shared.placeTags || {})[String(item.placeId)] || [];
  }

  function linkHtml(link) {
    if (link.mapId != null) {
      var tip = en ? 'View on map' : '在地图中查看';
      return '<a class="map-link" href="' + localizeHref(link.href) + '" aria-label="' + tip + '" title="' + tip + '">' + MAP_ICON + '</a>';
    }
    var ext = link.external ? ' target="_blank" rel="noopener noreferrer"' : '';
    return '<a href="' + localizeHref(link.href) + '"' + ext + '>' + link.label + '</a>';
  }

  function renderCards(container) {
    var key = container.getAttribute('data-shared-cards');
    var items = (shared.cards || {})[key] || [];
    container.innerHTML = items.map(function (item) {
      var id = item.placeId != null ? item.placeId : (item.articleId != null ? 'a' + item.articleId : '');
      var registry = item.placeId != null ? shared.places[String(item.placeId)]
        : (item.articleId != null ? shared.articles[String(item.articleId)] : null);
      var tags = registry ? registry.sections : [];
      var detail = item.placeId != null ? placeHref(item.placeId) : '';
      var photoSrc = thumbSrc(item.image, item.placeId);
      var photo = item.image
        ? (detail
          ? '<a class="brief-detail" href="' + detail + '" tabindex="-1" aria-hidden="true"><img class="brief-photo" src="' + photoSrc + '" alt="' + item.title + '"' + imgDims(item.image, item.placeId) + respAttrs(photoSrc) + ' loading="lazy" decoding="async"></a>'
          : '<img class="brief-photo" src="' + photoSrc + '" alt="' + item.title + '"' + imgDims(item.image, item.placeId) + respAttrs(photoSrc) + ' loading="lazy" decoding="async">')
        : '';
      return '<article class="brief" data-shared-id="' + id + '" data-shared-sections="' + tags.join(',') + '">'
        + photo
        + '<p class="card-place">' + item.place + '</p>'
        + '<h4>' + (detail ? '<a href="' + detail + '">' + item.title + '</a>' : item.title) + '</h4>'
        + '<div class="card-meta">' + (item.links || []).map(linkHtml).join(' · ') + '</div>'
        + tagHtml(tags, key)
        + '</article>';
    }).join('');
  }

  function renderFeatured(container) {
    var items = shared.featured || [];
    container.innerHTML = items.map(function (item, idx) {
      var info = placeInfo(item.placeId);
      var where = en ? (item.whereEn || (info && info.country_en)) : (item.whereZh || (info && info.country_zh));
      var title = en ? item.en : item.zh;
      var big = idx < 2 ? ' exp-card-big' : '';
      var photoSrc = thumbSrc(item.image, item.placeId);
      return '<a class="exp-card' + big + '" href="' + placeHref(item.placeId) + '" data-place-id="' + item.placeId + '" data-shared-id="' + item.placeId + '">'
        + '<span class="exp-media"><img src="' + photoSrc + '" alt="' + title + '"' + imgDims(item.image, item.placeId) + respAttrs(photoSrc, !!big) + ' loading="lazy" decoding="async"></span>'
        + '<span class="exp-body"><span class="exp-where">' + where + '</span>'
        + '<strong>' + title + '</strong></span></a>';
    }).join('');
  }

  function galleryCard(item, key) {
    var pid = item.placeId;
    var info = placeInfo(pid);
    var name = info ? (en ? info.en : info.zh) : item.name;
    var country = info ? (en ? info.country_en : info.country_zh) : item.country;
    var hint = info ? (en ? info.type_en : info.type_zh) : (item.hint || '');
    var tags = itemTags(item);
    var photoSrc = thumbSrc(item.image, pid);
    var photo = item.image
      ? '<img src="' + photoSrc + '" alt="' + name + '"' + imgDims(item.image, pid) + respAttrs(photoSrc) + ' loading="lazy" decoding="async">'
      : '';
    var cardClass = item.image ? 'photo-card' : 'photo-card text-only-card';
    return '<a class="' + cardClass + '" href="' + placeHref(pid) + '"'
      + ' data-place-id="' + pid + '" data-shared-id="' + pid + '" data-tags="' + tags.join(' ') + '" data-shared-sections="' + tags.join(',') + '">'
      + photo
      + '<strong>' + name + '</strong>'
      + '<span>' + country + (hint ? ' · ' + hint : '') + '</span>'
      + tagHtml(tags, key)
      + '</a>';
  }

  function renderGallery(container) {
    var key = container.getAttribute('data-shared-gallery');
    var allItems = (shared.galleries || {})[key] || [];
    var exclude = (container.getAttribute('data-exclude') || '').split(',').filter(Boolean);
    if (exclude.length) allItems = allItems.filter(function (item) { return exclude.indexOf(String(item.placeId)) < 0; });
    var limit = parseInt(container.getAttribute('data-limit') || '0', 10);
    var active = activeFilters[key] || 'all';
    var items = active === 'all' ? allItems : allItems.filter(function (item) { return itemTags(item).indexOf(active) >= 0; });
    var shown = limit > 0 ? Math.min(limit, items.length) : items.length;

    function draw(expanded) {
      var count = expanded ? items.length : shown;
      container.innerHTML = items.slice(0, count).map(function (item) { return galleryCard(item, key); }).join('');
      if (limit > 0 && shown < items.length) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'gallery-expand';
        btn.setAttribute('aria-expanded', String(expanded));
        btn.textContent = expanded ? (en ? 'Less' : '收起') : (en ? 'More' : '查看更多');
        btn.addEventListener('click', function () { draw(!expanded); });
        container.appendChild(btn);
      }
    }
    draw(false);
  }

  function applyFilter(group, value) {
    activeFilters[group] = value;
    document.querySelectorAll('.filter-chip[data-filter-group="' + group + '"]').forEach(function (chip) {
      var on = chip.getAttribute('data-filter') === value;
      chip.classList.toggle('on', on);
      chip.setAttribute('aria-pressed', String(on));
    });
    document.querySelectorAll('[data-shared-gallery="' + group + '"]').forEach(renderGallery);
    document.querySelectorAll('[data-filter-count="' + group + '"]').forEach(function (el) {
      var container = document.querySelector('[data-shared-gallery="' + group + '"]');
      if (!container) return;
      var allItems = (shared.galleries || {})[group] || [];
      var exclude = (container.getAttribute('data-exclude') || '').split(',').filter(Boolean);
      if (exclude.length) allItems = allItems.filter(function (item) { return exclude.indexOf(String(item.placeId)) < 0; });
      var total = value === 'all' ? allItems.length : allItems.filter(function (item) { return itemTags(item).indexOf(value) >= 0; }).length;
      el.textContent = value === 'all'
        ? (en ? 'Showing ' + total + ' selected places' : '显示 ' + total + ' 处精选')
        : (en ? total + (total === 1 ? ' place in this category' : ' places in this category') : '这一分类下有 ' + total + ' 处');
    });
  }

  document.querySelectorAll('[data-shared-cards]').forEach(renderCards);
  document.querySelectorAll('[data-v17-featured]').forEach(renderFeatured);
  document.querySelectorAll('[data-shared-gallery]').forEach(renderGallery);
  document.querySelectorAll('.filter-chip[data-filter-group]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      applyFilter(chip.getAttribute('data-filter-group'), chip.getAttribute('data-filter'));
    });
  });

  // Static cards can also declare a shared place/article id to display the same tags.
  document.querySelectorAll('[data-shared-tags]').forEach(function (el) {
    var ids = el.getAttribute('data-shared-tags').split(',');
    var current = el.getAttribute('data-current-section') || '';
    var tags = [];
    ids.forEach(function (id) {
      var registry = (id.charAt(0) === 'a' ? shared.articles : shared.places)[id.charAt(0) === 'a' ? id.slice(1) : id];
      if (registry) tags = tags.concat(registry.sections);
    });
    el.innerHTML = tagHtml(tags, current);
  });
})();
