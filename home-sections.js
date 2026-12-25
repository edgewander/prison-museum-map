/* PRISON ART · shared content renderer
 * Reads data/shared-content.js so destinations and articles can belong to several sections.
 */
(function () {
  var shared = window.PRISON_SHARED;
  if (!shared) return;
  var en = document.documentElement.lang === 'en';
  var names = (en ? shared.sectionsEn : shared.sections) || shared.sections || {};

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

  function imgSrc(file) {
    return '/' + encodeURIComponent(file).replace(/!/g, '%21').replace(/'/g, '%27');
  }

  // Internal links are root-absolute so the same registry works on / and /en/.
  function localizeHref(href) {
    if (!href || /^(https?:|mailto:|tel:|#|\/\/)/.test(href)) return href;
    var path = href.charAt(0) === '/' ? href : '/' + href;
    if (en) {
      path = path.replace(/^\/atlas\.html/, '/en/atlas.html')
        .replace(/^\/stays\.html/, '/en/stays.html')
        .replace(/^\/stories\.html/, '/en/stories.html')
        .replace(/^\/routes\.html/, '/en/routes.html');
    }
    return path;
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
      var photo = item.image
        ? '<img class="brief-photo" src="' + imgSrc(item.image) + '" alt="' + item.title + '" loading="lazy" decoding="async">'
        : '';
      return '<article class="brief" data-shared-id="' + id + '" data-shared-sections="' + tags.join(',') + '">'
        + photo
        + '<p class="card-place">' + item.place + '</p>'
        + '<h4>' + item.title + '</h4>'
        + '<p>' + item.text + '</p>'
        + '<div class="card-meta">' + (item.links || []).map(linkHtml).join(' · ') + '</div>'
        + tagHtml(tags, key)
        + '</article>';
    }).join('');
  }

  function renderGallery(container) {
    var key = container.getAttribute('data-shared-gallery');
    var items = (shared.galleries || {})[key] || [];
    var exclude = (container.getAttribute('data-exclude') || '').split(',').filter(Boolean);
    if (exclude.length) items = items.filter(function (item) { return exclude.indexOf(String(item.placeId)) < 0; });
    var limit = parseInt(container.getAttribute('data-limit') || '0', 10);
    var shown = limit > 0 ? Math.min(limit, items.length) : items.length;

    function placeInfo(item) {
      return (window.PLACE_INFO || {})[String(item.placeId)] || null;
    }

    function placeHref(id) {
      var p = (window.PLACE_PAGES || {})[String(id)];
      if (!p) return (en ? '/en/atlas.html?museum=' : '/atlas.html?museum=') + id;
      return en ? '/en' + p : p;
    }

    function cardHtml(item) {
      var registry = shared.places[String(item.placeId)] || {};
      var tags = registry.sections || [];
      var info = placeInfo(item);
      var name = en && info ? info.en : item.name;
      var country = en && info ? info.country_en : item.country;
      var hint = en ? (info ? info.type_en : '') : (item.hint || '');
      return '<a class="photo-card" href="' + placeHref(item.placeId) + '"'
        + ' data-place-id="' + item.placeId + '" data-shared-sections="' + tags.join(',') + '">'
        + '<img src="' + imgSrc(item.image) + '" alt="' + name + '" loading="lazy" decoding="async">'
        + '<strong>' + name + '</strong>'
        + '<span>' + country + (hint ? ' · ' + hint : '') + '</span>'
        + tagHtml(tags, key)
        + '</a>';
    }

    container.innerHTML = items.slice(0, shown).map(cardHtml).join('');
    if (shown < items.length) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'gallery-expand';
      btn.setAttribute('aria-expanded', 'false');
      btn.textContent = en ? 'More' : '查看更多';
      btn.addEventListener('click', function () {
        var open = btn.getAttribute('aria-expanded') !== 'true';
        container.innerHTML = items.slice(0, open ? items.length : shown).map(cardHtml).join('');
        container.appendChild(btn);
        btn.setAttribute('aria-expanded', String(open));
        btn.textContent = open
          ? (en ? 'Less' : '收起')
          : (en ? 'More' : '查看更多');
      });
      container.appendChild(btn);
    }
  }

  document.querySelectorAll('[data-shared-cards]').forEach(renderCards);
  document.querySelectorAll('[data-shared-gallery]').forEach(renderGallery);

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
