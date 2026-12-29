/* Personal journey page logic. Shared by zh/en; same IndexedDB data. */
(function () {
  'use strict';
  var J = window.PrisonJourney;
  if (!J) return;
  // The atlas and Leaflet are intentionally outside the offline shell.
  var mapFrame = document.getElementById('journey-map');
  if (mapFrame && !navigator.onLine) {
    var mapURL = mapFrame.getAttribute('src');
    mapFrame.removeAttribute('src');
    window.addEventListener('online', function () {
      mapFrame.setAttribute('src', mapURL);
    }, { once: true });
  }
  var english = document.documentElement.lang === 'en';
  var T = english ? {
    visited: 'Places visited', countries: 'Countries visited', wishes: 'Places on wishlist',
    undated: 'Undated visits', global: 'Global progress', of: 'of', years: 'Visits by year',
    byCountry: 'Progress by country', map: 'My journey map', mapNote: 'The map needs an internet connection. Footprints and lists stay available offline.',
    wishlist: 'Wishlist', backup: 'Backup and settings', exportBtn: 'Export backup', importBtn: 'Import backup',
    snapshots: 'History snapshots', restore: 'Restore', unmatched: 'Records needing review',
    link: 'Link to place', exportUnmatched: 'Export these records', persisted: 'Persistent storage: on',
    notPersisted: 'Persistent storage: not granted', empty: 'None yet', noDate: 'No date',
    legendVisited: 'Visited', legendWish: 'Want to go', legendUnvisited: 'Not visited',
    confirmRestore: 'Restore this snapshot? Current data will be backed up first.',
    confirmImport: 'Apply the selected conflict choices? Existing records are never cleared silently.',
    importDone: 'Import complete', added: 'added', duplicate: 'duplicate', conflicts: 'conflicts',
    unmatchable: 'unreviewable', applied: 'applied', invalid: 'Invalid backup file',
    note: 'Records are stored in this browser on this device only. Clearing site data, changing browsers or switching devices can remove them; keep an exported backup. Persistent storage reduces automatic browser cleanup but cannot guarantee that data is never lost.',
    conflictTitle: 'Date conflicts', keep: 'Keep current', incoming: 'Use imported', clear: 'Clear date', skip: 'Skip',
    apply: 'Apply', cancel: 'Cancel', saved: 'Save failed, please try again.', home: 'Back to home',
    snapshotAt: 'snapshot', visitedCount: 'records', reason: 'reason',
    more: 'Showing the first 120 places; search to narrow the list.'
  } : {
    visited: '累计到访地点', countries: '已到访国家', wishes: '心愿地点',
    undated: '日期不详', global: '全球探索进度', of: '/', years: '历年到访',
    byCountry: '各国探索进度', map: '个人足迹地图', mapNote: '地图需联网显示；足迹与列表可离线查看。',
    wishlist: '心愿清单', backup: '数据备份与恢复', exportBtn: '导出备份', importBtn: '导入备份',
    snapshots: '历史快照', restore: '恢复', unmatched: '无法匹配的历史记录',
    link: '关联到地点', exportUnmatched: '导出这些记录', persisted: '持久化存储：已开启',
    notPersisted: '持久化存储：未授予', empty: '暂无', noDate: '未填日期',
    legendVisited: '已到访', legendWish: '想去', legendUnvisited: '未到访',
    confirmRestore: '恢复此快照？当前数据会先自动备份。',
    confirmImport: '按所选方式处理冲突？已有记录不会被静默清空。',
    importDone: '导入完成', added: '新增', duplicate: '重复', conflicts: '冲突',
    unmatchable: '无法匹配', applied: '已应用', invalid: '备份文件格式无效',
    note: '记录只保存在本机此浏览器中。清除网站数据、更换浏览器或设备都可能导致记录丢失，请保留导出的备份文件。持久化存储可降低浏览器自动清理的风险，但不能保证数据永不丢失。',
    conflictTitle: '到访日期冲突', keep: '保留现有', incoming: '使用导入', clear: '清空日期', skip: '跳过',
    apply: '应用', cancel: '取消', saved: '保存失败，请重试。', home: '返回首页',
    snapshotAt: '快照', visitedCount: '条记录', reason: '原因',
    more: '仅显示前 120 处，请搜索缩小范围'
  };

  var places = (window.PRISON_SEARCH && window.PRISON_SEARCH.places) || [];
  var byId = {}, countryNames = {};
  places.forEach(function (p) {
    byId[String(p.id)] = p;
    countryNames[p.country] = p.countryEn || p.country;
  });
  function catalogue() { return places.map(function (p) { return { id: String(p.id), country: p.country }; }); }
  function nameOf(id) { var p = byId[String(id)]; return p ? (english ? (p.en || p.name) : p.name) : String(id); }
  function countryOf(c) { return english ? (countryNames[c] || c) : c; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function $(id) { return document.getElementById(id); }
  function fail(e) { window.alert(T.saved + (e && e.message ? ' (' + e.message + ')' : '')); }

  function renderNumbers(st) {
    $('jn-visited').textContent = st.visited;
    $('jn-countries').textContent = st.countries;
    $('jn-wishes').textContent = st.wishes;
    $('jn-undated').textContent = st.undated;
    $('jg-label').textContent = T.global + ' · ' + st.visited + ' ' + T.of + ' ' + st.total;
    $('jg-pct').textContent = st.globalPct + '%';
    $('jg-fill').style.width = st.globalPct + '%';
  }
  function renderYears(st) {
    var years = Object.keys(st.byYear).sort();
    var max = Math.max.apply(null, years.map(function (y) { return st.byYear[y]; }).concat([1]));
    var el = $('journey-years');
    if (!years.length) { el.innerHTML = '<div class="journey-empty">' + T.empty + '</div>'; return; }
    el.innerHTML = years.map(function (y) {
      var h = Math.max(4, Math.round(st.byYear[y] / max * 110));
      return '<div class="journey-year"><span class="journey-year-count">' + st.byYear[y] + '</span>' +
        '<div class="journey-year-bar" style="height:' + h + 'px"></div><span>' + y + '</span></div>';
    }).join('');
  }
  function renderCountries(st) {
    var el = $('journey-countries');
    if (!st.countryProgress.length) { el.innerHTML = '<div class="journey-empty">' + T.empty + '</div>'; return; }
    el.innerHTML = st.countryProgress.map(function (c) {
      return '<div class="journey-country-row"><span class="journey-country-name" title="' + esc(c.country) + '">' + esc(countryOf(c.country)) + '</span>' +
        '<span class="journey-bar"><span style="width:' + c.pct + '%"></span></span>' +
        '<span class="journey-country-num">' + c.visited + '/' + c.total + '</span></div>';
    }).join('');
  }
  function renderWishes() {
    var st = J.getState();
    var ids = Object.keys(st.records).filter(function (id) {
      return byId[id] && st.records[id].wish && !st.records[id].visited;
    });
    var el = $('journey-wishes');
    if (!ids.length) { el.innerHTML = '<li class="journey-empty">' + T.empty + '</li>'; return; }
    el.innerHTML = ids.map(function (id) {
      return '<li><span class="journey-dot wish"></span><span>' + esc(nameOf(id)) + '</span></li>';
    }).join('');
  }
  function renderSnapshots() {
    J.snapshots().then(function (list) {
      var el = $('journey-snapshots');
      if (!list.length) { el.innerHTML = '<li class="journey-empty">' + T.empty + '</li>'; return; }
      el.innerHTML = list.map(function (s) {
        var d = new Date(s.ts);
        var stamp = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') +
          ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
        return '<li><span class="journey-snap-info">' + stamp + ' · ' + s.count + ' ' + T.visitedCount + ' · ' + esc(s.reason || '-') + '</span>' +
          '<button type="button" data-restore="' + s.seq + '">' + T.restore + '</button></li>';
      }).join('');
    }).catch(fail);
  }
  function renderUnmatched() {
    var st = J.getState();
    var ids = Object.keys(st.unmatched);
    var el = $('journey-unmatched');
    if (!ids.length) { el.innerHTML = '<div class="journey-empty">' + T.empty + '</div>'; return; }
    var options = places.map(function (p) {
      return '<option value="' + p.id + '">' + esc(english ? (p.en || p.name) : p.name) + ' #' + p.id + '</option>';
    }).join('');
    el.innerHTML = '<ul class="journey-list" style="grid-template-columns:1fr">' + ids.map(function (id) {
      var r = st.unmatched[id];
      return '<li><span class="journey-dot"></span><span>#' + esc(id) + (r.date ? ' · ' + esc(r.date) : '') + (r.linked ? ' → #' + esc(r.linked) : '') + '</span>' +
        '<select data-link="' + esc(id) + '" aria-label="' + T.link + '"><option value="">' + T.link + '</option>' + options + '</select></li>';
    }).join('') + '</ul>' +
      '<div class="journey-actions"><button type="button" id="journey-export-unmatched">' + T.exportUnmatched + '</button></div>';
  }
  function renderPlaces() {
    var el = $('journey-places');
    if (!el) return;
    var q = ($('journey-place-search') && $('journey-place-search').value || '').trim().toLowerCase();
    var st = J.getState();
    var list = places.filter(function (p) {
      if (!q) return true;
      return (p.name + ' ' + (p.en || '') + ' ' + p.country + ' ' + (p.countryEn || '') + ' ' + (p.location || ''))
        .toLowerCase().indexOf(q) >= 0;
    });
    if (!list.length) { el.innerHTML = '<li class="journey-empty">' + T.empty + '</li>'; return; }
    var shown = list.slice(0, 120);
    el.innerHTML = shown.map(function (p) {
      var id = String(p.id), r = st.records[id] || {}, s = stateOfLocal(r);
      var dot = s.visited ? 'visited' : (s.wish ? 'wish' : '');
      return '<li data-id="' + id + '">' +
        '<span class="journey-dot ' + dot + '"></span>' +
        '<span class="journey-place-name" title="' + esc(nameOf(id)) + '">' + esc(nameOf(id)) + '</span>' +
        '<span class="journey-row-date">' + esc(countryOf(p.country)) + '</span>' +
        '<button type="button" class="journey-act' + (s.visited ? ' on' : '') + '" data-act="visit" aria-pressed="' + s.visited + '" title="' + T.legendVisited + '">' + (s.visited ? '✓' : '○') + '</button>' +
        '<input type="date" class="journey-act-date" data-act="date" value="' + esc(s.date) + '" aria-label="' + T.noDate + '">' +
        '<button type="button" class="journey-act wish' + (s.wish ? ' on' : '') + '" data-act="wish" aria-pressed="' + s.wish + '" title="' + T.legendWish + '">' + (s.wish ? '★' : '☆') + '</button>' +
        '</li>';
    }).join('') + (list.length > shown.length ? '<li class="journey-empty">' + esc(T.more) + '</li>' : '');
  }
  function stateOfLocal(r) {
    return { visited: !!(r && r.visited), wish: !!(r && r.wish && !r.visited), date: r && r.date ? r.date : '' };
  }
  function renderAll() {
    var st = J.stats(catalogue());
    renderNumbers(st); renderYears(st); renderCountries(st); renderWishes();
    renderPlaces(); renderSnapshots(); renderUnmatched();
    J.persisted().then(function (ok) { $('journey-persist').textContent = ok ? T.persisted : T.notPersisted; });
  }

  // ---- backup / import / conflicts ----
  function download(obj, filename) {
    var blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  function showModal(html) {
    var m = $('journey-modal');
    m.querySelector('.journey-modal-inner').innerHTML = html;
    m.hidden = false;
  }
  function hideModal() { $('journey-modal').hidden = true; }

  function handleImport(file) {
    var reader = new FileReader();
    reader.onload = function () {
      var obj;
      try { obj = JSON.parse(reader.result); } catch (e) { window.alert(T.invalid); return; }
      J.inspectImport(obj).then(function (ins) {
        if (!ins.ok) { window.alert(T.invalid + ': ' + ins.error); return; }
        if (!ins.conflicts.length) { applyImport(obj, {}, ins.revision); return; }
        var rows = ins.conflicts.map(function (c) {
          return '<li>#' + esc(c.id) + ' · ' + esc(nameOf(c.id)) +
            ' <small>(' + esc(c.current) + ' → ' + esc(c.incoming) + ')</small>' +
            '<select data-conflict="' + esc(c.id) + '">' +
            '<option value="keep">' + T.keep + '</option>' +
            '<option value="incoming">' + T.incoming + '</option>' +
            '<option value="clear">' + T.clear + '</option>' +
            '<option value="skip">' + T.skip + '</option></select></li>';
        }).join('');
        showModal('<h3>' + T.conflictTitle + '</h3><ul class="journey-conflicts">' + rows + '</ul>' +
          '<div class="journey-actions"><button type="button" id="journey-conflict-apply">' + T.apply + '</button>' +
          '<button type="button" id="journey-conflict-cancel">' + T.cancel + '</button></div>');
        $('journey-conflict-apply').onclick = function () {
          var res = {};
          document.querySelectorAll('[data-conflict]').forEach(function (s) { res[s.dataset.conflict] = s.value; });
          if (!window.confirm(T.confirmImport)) return;
          hideModal(); applyImport(obj, res, ins.revision);
        };
        $('journey-conflict-cancel').onclick = hideModal;
      }).catch(fail);
    };
    reader.readAsText(file);
  }
  function applyImport(obj, res, revision) {
    J.importBackup(obj, res, revision).then(function (r) {
      $('journey-import-result').textContent = T.importDone + ': ' + T.added + ' ' + r.added + ' · ' +
        T.duplicate + ' ' + r.duplicate + ' · ' + T.conflicts + ' ' + r.conflicts + ' · ' +
        T.unmatchable + ' ' + r.unmatchable + ' · ' + T.applied + ' ' + r.applied;
      renderAll();
    }).catch(fail);
  }

  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t) return;
    if (t.id === 'journey-export') download(J.exportBackup(), 'prison-journey-backup-' + J.localDate() + '.json');
    if (t.id === 'journey-import') $('journey-file').click();
    if (t.id === 'journey-export-unmatched') {
      var st = J.getState();
      download({ format: 'prison-journey-unmatched', version: 1, exportedAt: J.localDate(), records: st.unmatched },
        'prison-journey-unmatched-' + J.localDate() + '.json');
    }
    if (t.dataset && t.dataset.restore) {
      if (!window.confirm(T.confirmRestore)) return;
      J.restore(Number(t.dataset.restore)).then(renderAll).catch(fail);
    }
    if (t.id === 'journey-modal' ) hideModal();
    var act = t.dataset && t.dataset.act;
    if (act) {
      var li = t.closest('li[data-id]');
      if (!li) return;
      var pid = li.dataset.id, ps = stateOfLocal(J.getState().records[pid]);
      if (act === 'visit') J.setVisited(pid, !ps.visited).catch(fail);
      if (act === 'wish') J.setWish(pid, !ps.wish).catch(fail);
    }
  });
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t && t.id === 'journey-file' && t.files && t.files[0]) { handleImport(t.files[0]); t.value = ''; }
    if (t && t.dataset && t.dataset.link && t.value) {
      J.linkUnmatched(t.dataset.link, t.value).then(function () { renderAll(); }).catch(fail);
    }
    if (t && t.dataset && t.dataset.act === 'date') {
      var li2 = t.closest('li[data-id]');
      if (li2) J.setDate(li2.dataset.id, t.value || '').catch(fail);
    }
  });
  document.addEventListener('input', function (e) {
    if (e.target && e.target.id === 'journey-place-search') renderPlaces();
  });

  J.setPlaces(catalogue());
  J.ready().then(renderAll).catch(fail);
  J.on(function () { renderAll(); });
})();
