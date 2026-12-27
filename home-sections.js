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
    'rodeo-hero.webp': 'rodeo-hero-opt.webp',
    'cebu-jail.webp': 'cebu-jail-opt.webp',
    '泰国女子监狱按摩.jpg': 'chiang-mai-massage-opt.webp',
    '4. 牛津马尔梅森监狱（Malmaison Oxford）.webp': 'malmaison-oxford-opt.webp',
    'assets/heritage/pudu-2011.jpg': 'assets/heritage/pudu-2011.webp'
  };
  var SMALL_IDS = {25:1,26:1,34:1,55:1,119:1,120:1,173:1,174:1,183:1,226:1,233:1,263:1,296:1};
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
      var photo = item.image
        ? (detail
          ? '<a class="brief-detail" href="' + detail + '" tabindex="-1" aria-hidden="true"><img class="brief-photo" src="' + thumbSrc(item.image, item.placeId) + '" alt="' + item.title + '" loading="lazy" decoding="async"></a>'
          : '<img class="brief-photo" src="' + thumbSrc(item.image, item.placeId) + '" alt="' + item.title + '" loading="lazy" decoding="async">')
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
      return '<a class="exp-card' + big + '" href="' + placeHref(item.placeId) + '" data-place-id="' + item.placeId + '" data-shared-id="' + item.placeId + '">'
        + '<span class="exp-media"><img src="' + thumbSrc(item.image, item.placeId) + '" alt="' + title + '" loading="lazy" decoding="async"></span>'
        + '<span class="exp-body"><span class="exp-where">' + where + '</span>'
        + '<strong>' + title + '</strong></span></a>';
    }).join('');
  }

  function galleryCard(item, key) {
    var pid = item.placeId;
    var info = placeInfo(pid);
    var name = info ? (en ? info.en : info.zh) : item.name;
    var country = info ? (en ? info.country_en : info.country_zh) : item.country;
    var hint = en ? (info ? info.type_en : '') : (item.hint || '');
    var tags = itemTags(item);
    return '<a class="photo-card" href="' + placeHref(pid) + '"'
      + ' data-place-id="' + pid + '" data-shared-id="' + pid + '" data-tags="' + tags.join(' ') + '" data-shared-sections="' + tags.join(',') + '">'
      + '<img src="' + thumbSrc(item.image, pid) + '" alt="' + name + '" loading="lazy" decoding="async">'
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
      if (limit > 0 && active === 'all' && shown < items.length) {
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
      var total = container.querySelectorAll('.photo-card').length;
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
