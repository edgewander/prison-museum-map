/* 玩转监狱 · 轻量内容后台
 * 纯静态页面：读取 data/cms-catalogue.json，写入通过 GitHub API（用户自己的 fine-grained token）。
 * 保存时只提交一个变更单到 cms/inbox/，由 .github/workflows/cms-apply.yml 应用并重新生成页面。
 */
(function () {
  'use strict';

  const REPO = 'edgewander/prison-museum-map';
  const BRANCH = 'main';
  const WORKFLOW = 'cms-apply.yml';
  const RAW = 'https://raw.githubusercontent.com/' + REPO + '/' + BRANCH + '/';
  const MAX_UPLOAD_BYTES = 1.5 * 1024 * 1024;
  const API_TIMEOUT = 45000;
  const UPLOAD_TIMEOUT = 120000;
  const DATE_FIELDS = {
    'zh.verifiedAt': '条目核验日期',
    'en.visitChecked': 'Visit checked (EN)',
    'enrich.checked': '核对日期'
  };

  // Local read-only preview (?preview=1 on localhost): lets the UI be reviewed without a token.
  const PREVIEW = new URLSearchParams(location.search).has('preview') && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);

  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const clone = o => JSON.parse(JSON.stringify(o));

  let TOKEN = sessionStorage.getItem('cms_token') || localStorage.getItem('cms_token') || '';
  let CAT = null;
  let WHO = '';
  let currentTab = 'list';
  let editing = null;
  let isNew = false;
  let draft = null;
  let pendingUpload = null;
  let previewUrl = '';
  let gSection = '';
  let gOrder = null;
  let gSaving = false;
  let busy = false;

  /* ------------------------------------------------------------ utils */
  function b64utf8(text) {
    const bytes = new TextEncoder().encode(text);
    let bin = '';
    bytes.forEach(b => { bin += String.fromCharCode(b); });
    return btoa(bin);
  }
  function blobToB64(blob) {
    return new Promise((resolve, reject) => {
      const fr = new FileReader();
      fr.onload = () => resolve(String(fr.result).split(',')[1]);
      fr.onerror = () => reject(new Error('读取图片失败'));
      fr.readAsDataURL(blob);
    });
  }
  function unb64utf8(b64) {
    const bin = atob(String(b64 || '').replace(/\s+/g, ''));
    const bytes = Uint8Array.from(bin, c => c.charCodeAt(0));
    return new TextDecoder().decode(bytes);
  }
  function todayStr() {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function dateLabel(s) {
    if (!s) return '';
    return String(s).replace('T', ' ').slice(0, 16);
  }
  // Accept loose YYYY-M-D as well as canonical YYYY-MM-DD, but always store canonical form.
  function normalizeDate(value) {
    const s = String(value == null ? '' : value).trim();
    if (!s) return { ok: true, value: '' };
    const m = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/.exec(s);
    if (!m) return { ok: false, error: '需要 YYYY-MM-DD 格式，例如 2026-09-29' };
    const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
    const dt = new Date(Date.UTC(y, mo - 1, d));
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() + 1 !== mo || dt.getUTCDate() !== d) {
      return { ok: false, error: '日期不存在，请检查年月日' };
    }
    return { ok: true, value: m[1] + '-' + String(mo).padStart(2, '0') + '-' + String(d).padStart(2, '0') };
  }
  function getBound(path) {
    const parts = path.split('.');
    let obj = draft;
    for (let i = 0; i < parts.length - 1; i++) obj = obj[parts[i]];
    return obj[parts[parts.length - 1]];
  }
  function setBound(path, value) {
    const parts = path.split('.');
    let obj = draft;
    for (let i = 0; i < parts.length - 1; i++) obj = obj[parts[i]];
    obj[parts[parts.length - 1]] = value;
  }
  function validateDates() {
    const errors = [];
    Object.keys(DATE_FIELDS).forEach(path => {
      const r = normalizeDate(getBound(path));
      if (!r.ok) errors.push({ path, label: DATE_FIELDS[path], error: r.error });
      else setBound(path, r.value);
    });
    return errors;
  }
  function syncDateInputs() {
    const body = $('ed-body');
    if (!body) return;
    body.querySelectorAll('[data-bind]').forEach(el => {
      if (DATE_FIELDS[el.dataset.bind]) el.value = getBound(el.dataset.bind);
    });
  }

  function ghError(status, data) {
    const msg = (data && data.message) || '';
    if (status === 401) return 'Token 无效或已过期，请重新登录';
    if (status === 403) return '没有写入权限或触发 GitHub 速率限制：' + (msg || 'HTTP 403');
    if (status === 404) return '文件不存在或 Token 无权访问：' + (msg || 'HTTP 404');
    if (status === 422) return msg || 'GitHub 拒绝了这个请求（HTTP 422），请检查内容或文件大小';
    return msg || ('GitHub API ' + status);
  }
  async function gh(method, path, body, opts) {
    const o = opts || {};
    const timeout = o.timeout || API_TIMEOUT;
    const retries = o.retries == null ? (method === 'GET' ? 2 : 0) : o.retries;
    let lastErr;
    for (let attempt = 0; attempt <= retries; attempt++) {
      const ac = new AbortController();
      const timer = setTimeout(() => ac.abort(), timeout);
      try {
        const res = await fetch('https://api.github.com/repos/' + REPO + path, {
          method,
          headers: {
            Authorization: 'Bearer ' + TOKEN,
            Accept: 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2022-11-28',
            'Content-Type': 'application/json'
          },
          body: body === undefined ? undefined : JSON.stringify(body),
          signal: ac.signal
        });
        const text = await res.text();
        let data = null;
        try { data = text ? JSON.parse(text) : null; } catch (e) { data = { message: text }; }
        if (!res.ok) {
          const err = new Error(ghError(res.status, data));
          err.status = res.status;
          if (attempt < retries && (res.status === 429 || res.status >= 500)) { lastErr = err; continue; }
          throw err;
        }
        return data;
      } catch (e) {
        if (e.name === 'AbortError') lastErr = new Error('GitHub API 请求超时（' + Math.round(timeout / 1000) + ' 秒），请检查网络后重试');
        else if (e instanceof TypeError) lastErr = new Error('无法连接 GitHub API，请检查网络后重试');
        else lastErr = e;
        if (attempt < retries && (e.name === 'AbortError' || e instanceof TypeError)) continue;
        throw lastErr;
      } finally {
        clearTimeout(timer);
      }
    }
    throw lastErr;
  }
  async function ghUser() {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), API_TIMEOUT);
    try {
      const res = await fetch('https://api.github.com/user', {
        headers: { Authorization: 'Bearer ' + TOKEN, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' },
        signal: ac.signal
      });
      if (!res.ok) {
        const d = await res.json().catch(() => null);
        throw new Error(ghError(res.status, d));
      }
      return await res.json();
    } catch (e) {
      if (e.name === 'AbortError') throw new Error('验证 Token 超时，请检查网络后重试');
      if (e instanceof TypeError) throw new Error('无法连接 GitHub，请检查网络后重试');
      throw e;
    } finally {
      clearTimeout(timer);
    }
  }

  function banner(kind, html) {
    const b = $('banner');
    if (!kind) { b.hidden = true; b.innerHTML = ''; }
    else { b.hidden = false; b.className = 'banner ' + kind; b.innerHTML = html; }
    const s = $('ed-status');
    if (s) {
      if (kind && $('editor').hidden === false) { s.hidden = false; s.className = 'ed-status ' + kind; s.innerHTML = html; }
      else { s.hidden = true; s.innerHTML = ''; }
    }
  }
  function hasUnsaved() {
    if (!editing || !draft) return false;
    return busy || JSON.stringify(buildOps()) !== '[]';
  }

  /* ------------------------------------------------------------ auth */
  async function tryLogin(token) {
    TOKEN = token.trim();
    const user = await ghUser();
    const repo = await gh('GET', '', undefined); // /repos/{owner}/{repo}
    if (!repo.permissions || !repo.permissions.push) throw new Error('这个 Token 没有该仓库的写入权限（需要 Contents: Read and write）');
    WHO = user.login;
    return WHO;
  }
  async function boot() {
    if (PREVIEW) {
      WHO = 'preview';
      $('login').hidden = true;
      $('app').hidden = false;
      $('token-who').textContent = '本地预览（只读）';
      banner('busy', '本地预览模式：可以浏览条目、试用编辑表单；保存、上传与提交记录已停用。');
      await loadCatalogue();
      return;
    }
    if (TOKEN) {
      try {
        await tryLogin(TOKEN);
        return enterApp();
      } catch (e) {
        sessionStorage.removeItem('cms_token');
        localStorage.removeItem('cms_token');
        TOKEN = '';
      }
    }
    $('login').hidden = false;
    $('app').hidden = true;
  }
  async function enterApp() {
    $('login').hidden = true;
    $('app').hidden = false;
    $('token-who').textContent = '@' + WHO;
    await loadCatalogue();
  }
  $('login-form').addEventListener('submit', async e => {
    e.preventDefault();
    $('login-msg').textContent = '验证中…';
    try {
      const who = await tryLogin($('login-token').value);
      $('login-token').value = '';
      if ($('login-remember').checked) localStorage.setItem('cms_token', TOKEN);
      else sessionStorage.setItem('cms_token', TOKEN);
      $('login-msg').textContent = '';
      $('token-who').textContent = '@' + who;
      $('login').hidden = true;
      $('app').hidden = false;
      await loadCatalogue();
    } catch (err) {
      $('login-msg').textContent = err.message || String(err);
    }
  });
  $('btn-logout').addEventListener('click', () => {
    if (articleEditor.working()) return;
    if (articleEditor.dirty() && !confirm('文章尚未发布，确定退出？')) return;
    localStorage.removeItem('cms_token');
    sessionStorage.removeItem('cms_token');
    location.reload();
  });

  /* ------------------------------------------------------------ catalogue */
  async function loadCatalogue() {
    const res = await fetch('../data/cms-catalogue.json?t=' + Date.now(), { cache: 'no-store' });
    if (!res.ok) throw new Error('读取目录数据失败：HTTP ' + res.status);
    CAT = await res.json();
    renderAll();
  }
  function renderAll() {
    $('stats').innerHTML =
      '<div class="stat"><b>' + CAT.stats.places + '</b>处地点</div>' +
      '<div class="stat"><b>' + CAT.stats.stays + '</b>处住宿</div>' +
      '<div class="stat"><b>' + CAT.stats.hidden + '</b>已隐藏</div>' +
      '<div class="stat"><b>' + CAT.stats.deleted + '</b>已删除</div>' +
      '<div class="stat muted small">数据更新于 ' + esc(CAT.generatedAt.replace('T', ' ').replace('Z', ' UTC')) + '</div>';
    $('trash-count').textContent = String(CAT.stats.hidden + CAT.stats.deleted);
    buildFilters();
    renderList();
    renderGalleriesTab();
    renderTrash();
    historyLoaded = false;
    if (currentTab === 'history') loadHistory();
  }
  function buildFilters() {
    const fc = $('f-country');
    const cur = fc.value;
    const countries = Array.from(new Set(CAT.entries.map(e => e.zh.country))).sort((a, b) => a.localeCompare(b, 'zh'));
    fc.innerHTML = '<option value="">全部国家/地区</option>' + countries.map(c => '<option value="' + esc(c) + '">' + esc(c) + '</option>').join('');
    fc.value = cur;
    const fp = $('f-purpose');
    const curp = fp.value;
    fp.innerHTML = '<option value="">全部用途分类</option>' + CAT.options.purposes.map(p => '<option value="' + esc(p.id) + '">' + esc(p.zh) + '</option>').join('');
    fp.value = curp;
    const fs = $('f-status');
    fs.innerHTML = '<option value="">全部访问状态</option>' + CAT.options.statuses.map(s => '<option value="' + esc(s.id) + '">' + esc(s.zh) + '</option>').join('');
  }
  function purposeZh(id) {
    const p = CAT.options.purposes.find(x => x.id === id);
    return p ? p.zh : id;
  }

  $('q').addEventListener('input', renderList);
  $('f-country').addEventListener('change', renderList);
  $('f-purpose').addEventListener('change', renderList);
  $('f-status').addEventListener('change', renderList);

  function filteredEntries() {
    const q = $('q').value.trim().toLowerCase();
    const fc = $('f-country').value, fp = $('f-purpose').value, fs = $('f-status').value;
    return CAT.entries.filter(e => {
      if (fc && e.zh.country !== fc) return false;
      if (fp && !(e.purposes || []).includes(fp)) return false;
      if (fs && e.enrich.status !== fs) return false;
      if (q) {
        const hay = [String(e.id), e.zh.name, e.en.name, e.zh.country, e.en.location, e.zh.address].join(' ').toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }
  function renderList() {
    const rows = filteredEntries();
    $('list-meta').textContent = '显示 ' + rows.length + ' / ' + CAT.entries.length + ' 个条目（按目录顺序）';
    $('list').innerHTML = rows.map(e => {
      const chips = (e.purposes || []).map(p => '<span class="chip">' + esc(purposeZh(p)) + '</span>').join('');
      const hotel = e.zh.category === 'hotel' ? '<span class="chip hotel">酒店</span>' : '';
      const stay = e.stay ? '<span class="chip hotel">住宿页</span>' : '';
      const st = CAT.options.statuses.find(s => s.id === e.enrich.status);
      const stChip = st ? '<span class="chip">' + esc(st.zh) + '</span>' : '';
      return '<button class="row" data-id="' + e.id + '">' +
        '<span class="id">#' + e.id + '</span>' +
        '<span><span class="name">' + esc(e.zh.name) + '</span>' +
        '<span class="sub"> ' + esc(e.en.name) + ' · ' + esc(e.zh.country) + ' · ' + esc(e.zh.region) + '</span></span>' +
        '<span class="tags">' + stay + hotel + stChip + chips + '</span>' +
        '</button>';
    }).join('') || '<p class="muted">没有匹配的条目。</p>';
  }
  $('list').addEventListener('click', e => {
    const row = e.target.closest('.row');
    if (!row) return;
    const entry = CAT.entries.find(x => String(x.id) === row.dataset.id);
    if (entry) openEditor(entry);
  });

  /* ------------------------------------------------------------ tabs */
  $('tabs').addEventListener('click', e => {
    const btn = e.target.closest('button[data-tab]');
    if (!btn) return;
    currentTab = btn.dataset.tab;
    document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b === btn));
    ['list', 'articles', 'galleries', 'trash', 'history', 'help'].forEach(t => { $('tab-' + t).hidden = t !== currentTab; });
    if (currentTab === 'history') loadHistory();
  });
  $('btn-new').addEventListener('click', () => openEditor(null));

  /* ------------------------------------------------------------ editor */
  function blankDraft() {
    return {
      zh: { name: '', region: CAT.options.regions[0] || '', country: '', lat: '', lng: '', address: '', ticket: '', hours: '', desc: '', website: '', verifiedAt: todayStr(), category: '', image: '', imageCredit: '', imageCreditEn: '', imageCreditUrl: '', sources: [] },
      en: { name: '', location: '', desc: '', travel: '', visitChecked: '', visitSource: '', visitSourceLabel: '' },
      enrich: { status: 'unverified', checked: todayStr(), source: '', sourceLabel: { zh: '', en: '' } },
      purposes: [], sections: [], tags: []
    };
  }
  function entryToDraft(e) {
    return {
      zh: {
        name: e.zh.name, region: e.zh.region, country: e.zh.country, lat: e.zh.lat == null ? '' : e.zh.lat, lng: e.zh.lng == null ? '' : e.zh.lng,
        address: e.zh.address, ticket: e.zh.ticket, hours: e.zh.hours, desc: e.zh.desc, website: e.zh.website,
        verifiedAt: e.zh.verifiedAt, category: e.zh.category, image: e.zh.image,
        imageCredit: e.zh.imageCredit, imageCreditEn: e.zh.imageCreditEn, imageCreditUrl: e.zh.imageCreditUrl,
        sources: clone(e.zh.sources || [])
      },
      en: { name: e.en.name, location: e.en.location, desc: e.en.desc, travel: e.en.travel, visitChecked: e.en.visitChecked, visitSource: e.en.visitSource, visitSourceLabel: e.en.visitSourceLabel },
      enrich: { status: e.enrich.status || 'unverified', checked: e.enrich.checked || '', source: e.enrich.source || '', sourceLabel: { zh: (e.enrich.sourceLabel || {}).zh || '', en: (e.enrich.sourceLabel || {}).en || '' } },
      purposes: clone(e.purposes || []),
      sections: clone(e.sections || []),
      tags: clone(e.tags || [])
    };
  }
  function sourcesToText(list) {
    return (list || []).map(s => (s.label || '') + (s.url ? ' | ' + s.url : '')).join('\n');
  }
  function textToSources(text) {
    const out = [];
    text.split('\n').map(l => l.trim()).filter(Boolean).forEach(line => {
      const i = line.indexOf('|');
      if (i >= 0) out.push({ label: line.slice(0, i).trim(), url: line.slice(i + 1).trim() });
      else if (/^https?:\/\//.test(line)) out.push({ label: '', url: line });
      else out.push({ label: line, url: '' });
    });
    return out;
  }

  function openEditor(entry) {
    editing = entry;
    isNew = !entry;
    pendingUpload = null;
    draft = entry ? entryToDraft(entry) : blankDraft();
    $('ed-title').textContent = isNew ? '新增条目' : '编辑 #' + entry.id + ' · ' + entry.zh.name;
    $('ed-sub').innerHTML = entry
      ? (entry.zh_path ? '<a href="..' + esc(entry.zh_path) + '" target="_blank" rel="noopener">查看中文页 ↗</a> · <a href="..' + esc(entry.en_path) + '" target="_blank" rel="noopener">English page ↗</a>' : '')
      : '新增条目会立即出现在地图、目录与检索中；请把中英文必填都填好。';
    renderEditor();
    $('editor').hidden = false;
    document.body.style.overflow = 'hidden';
  }
  function closeEditor(force) {
    if (!force && hasUnsaved() && !confirm(busy
      ? '保存仍在进行中，确定关闭吗？未完成的修改可能会丢失。'
      : '有未保存的修改，确定关闭？')) return;
    if (previewUrl) { URL.revokeObjectURL(previewUrl); previewUrl = ''; }
    $('editor').hidden = true;
    editing = null; draft = null; pendingUpload = null;
    const s = $('ed-status');
    if (s) { s.hidden = true; s.innerHTML = ''; }
    document.body.style.overflow = '';
  }
  $('ed-close').addEventListener('click', () => closeEditor(false));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('editor').hidden === false) closeEditor(false); });

  function opt(list, value, valKey, labelKey) {
    return list.map(o => '<option value="' + esc(o[valKey]) + '"' + (String(o[valKey]) === String(value) ? ' selected' : '') + '>' + esc(o[labelKey]) + '</option>').join('');
  }
  function checkboxGroup(group, items) {
    const cur = draft[group] || [];
    return '<div class="checks">' + items.map(it =>
      '<label><input type="checkbox" data-group="' + group + '" value="' + esc(it.id) + '"' + (cur.includes(it.id) ? ' checked' : '') + '>' + esc(it.zh) + '</label>'
    ).join('') + '</div>';
  }

  function renderEditor() {
    const stay = !!(editing && editing.stay);
    const src = draft.zh.image || '';
    const imgPreview = src ? '<img id="ed-img" src="' + esc(src) + '" alt="当前图片">' : '<img id="ed-img" alt="暂无图片" src="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 width=%27160%27 height=%27110%27%3E%3Crect width=%27160%27 height=%27110%27 fill=%27%23e9e3d6%27/%3E%3C/svg%3E">';
    const tagGroups = {};
    CAT.options.tags.forEach(t => { (tagGroups[t.section] = tagGroups[t.section] || []).push(t); });
    const tagHtml = Object.keys(tagGroups).map(sec => {
      const label = (CAT.options.sections.find(s => s.id === sec) || {}).zh || sec;
      return '<p class="meta-line">' + esc(label) + '</p>' + checkboxGroup('tags', tagGroups[sec]);
    }).join('');
    const html =
      '<fieldset><legend>中文信息</legend><div class="grid2">' +
      '<label class="field full"><span><b>名称 *</b></span><input data-bind="zh.name" value="' + esc(draft.zh.name) + '"></label>' +
      '<label class="field"><span>地区 *</span><select data-bind="zh.region">' + opt(CAT.options.regions.map(r => ({ r })), draft.zh.region, 'r', 'r') + '</select></label>' +
      '<label class="field"><span>国家/地区 *</span><select data-bind="zh.country">' + opt(CAT.options.countries, draft.zh.country, 'zh', 'zh') + '</select></label>' +
      '<label class="field"><span>类别</span><select data-bind="zh.category"' + (stay ? ' disabled' : '') + '><option value=""' + (!draft.zh.category ? ' selected' : '') + '>普通地点</option><option value="hotel"' + (draft.zh.category === 'hotel' ? ' selected' : '') + '>酒店 / 住宿（地图上显示 🏨）</option></select></label>' +
      '<label class="field"><span>条目核验日期</span><input data-bind="zh.verifiedAt" placeholder="YYYY-MM-DD" value="' + esc(draft.zh.verifiedAt) + '"></label>' +
      '<label class="field"><span>票价</span><input data-bind="zh.ticket" value="' + esc(draft.zh.ticket) + '"></label>' +
      '<label class="field"><span>开放时间</span><input data-bind="zh.hours" value="' + esc(draft.zh.hours) + '"></label>' +
      '<label class="field full"><span>地址</span><input data-bind="zh.address" value="' + esc(draft.zh.address) + '"></label>' +
      '<label class="field"><span>纬度 lat</span><input data-bind="zh.lat" inputmode="decimal" value="' + esc(draft.zh.lat) + '"></label>' +
      '<label class="field"><span>经度 lng</span><input data-bind="zh.lng" inputmode="decimal" value="' + esc(draft.zh.lng) + '"></label>' +
      '<label class="field full"><span>官方网站</span><input data-bind="zh.website" placeholder="https://" value="' + esc(draft.zh.website) + '"></label>' +
      '<label class="field full"><span><b>中文简介</b></span><textarea data-bind="zh.desc" rows="5">' + esc(draft.zh.desc) + '</textarea><span class="hint">纯文本；写清建置年代、现状、能否参观。</span></label>' +
      '</div></fieldset>' +

      '<fieldset><legend>英文信息</legend><div class="grid2">' +
      '<label class="field full"><span><b>Name (EN) *</b></span><input data-bind="en.name" value="' + esc(draft.en.name) + '"></label>' +
      '<label class="field full"><span><b>Location (EN) *</b></span><input data-bind="en.location" value="' + esc(draft.en.location) + '"></label>' +
      '<label class="field full"><span><b>Description (EN) *</b></span><textarea data-bind="en.desc" rows="5">' + esc(draft.en.desc) + '</textarea></label>' +
      '<label class="field full"><span><b>Visitor info / tickets (EN) *</b></span><textarea data-bind="en.travel" rows="3">' + esc(draft.en.travel) + '</textarea></label>' +
      '<label class="field"><span>Visit checked (EN)</span><input data-bind="en.visitChecked" placeholder="YYYY-MM-DD" value="' + esc(draft.en.visitChecked) + '"></label>' +
      '<label class="field"><span>Visit source URL (EN)</span><input data-bind="en.visitSource" placeholder="https://" value="' + esc(draft.en.visitSource) + '"></label>' +
      '<label class="field full"><span>Visit source label (EN)</span><input data-bind="en.visitSourceLabel" value="' + esc(draft.en.visitSourceLabel) + '"></label>' +
      '</div></fieldset>' +

      '<fieldset><legend>访问状态与核验（详情页）</legend><div class="grid2">' +
      '<label class="field"><span>当前访问状态</span><select data-bind="enrich.status">' + opt(CAT.options.statuses, draft.enrich.status, 'id', 'zh') + '</select></label>' +
      '<label class="field"><span>核对日期</span><input data-bind="enrich.checked" placeholder="YYYY-MM-DD" value="' + esc(draft.enrich.checked) + '"></label>' +
      '<label class="field full"><span>资料来源链接</span><input data-bind="enrich.source" placeholder="https://" value="' + esc(draft.enrich.source) + '"></label>' +
      '<label class="field"><span>来源名称（中）</span><input data-bind="enrich.sourceLabel.zh" value="' + esc(draft.enrich.sourceLabel.zh) + '"></label>' +
      '<label class="field"><span>来源名称（英）</span><input data-bind="enrich.sourceLabel.en" value="' + esc(draft.enrich.sourceLabel.en) + '"></label>' +
      '</div>' +
      (editing ? '<p class="meta-line">已有深度内容：' + (editing.enrich.hasSee ? '能看到什么 ✓ ' : '') + (editing.enrich.hasHistory ? '历史沿革 ✓ ' : '') + (editing.enrich.hasStay ? '住宿信息块 ✓' : '') + '</p>' : '') +
      '</fieldset>' +

      '<fieldset><legend>分类（可多选）</legend>' +
      '<p class="meta-line">用途（首页检索与「按目的」筛选）</p>' + checkboxGroup('purposes', CAT.options.purposes) +
      '<p class="meta-line" style="margin-top:10px">首页栏目（详情页「相关体验」入口）</p>' + checkboxGroup('sections', CAT.options.sections) +
      '<p class="meta-line" style="margin-top:10px">标签（首页卡片筛选）</p>' + tagHtml +
      '</fieldset>' +

      '<fieldset><legend>图片与版权</legend>' +
      (stay ? '<p class="warnbox">这是住宿条目：卡片图片与卡片文案在 stays.html 中维护，这里只读。</p>' : '') +
      '<div class="photo-box">' + imgPreview +
      '<div><div class="photo-actions">' +
      '<label class="btn small" style="display:inline-flex;align-items:center;cursor:pointer">' + (src ? '更换图片' : '上传图片') +
      '<input id="ed-file" type="file" accept="image/*" hidden' + (stay ? ' disabled' : '') + '></label>' +
      '<button type="button" class="btn small danger" id="ed-img-clear"' + (stay || !src ? ' disabled' : '') + '>移除图片</button>' +
      '</div><p class="meta-line" id="ed-upload-state">' + (pendingUpload ? '待上传：' + esc(pendingUpload.name) + '（保存时上传）' : '上传后保存在浏览器中自动压缩为最长边 1600 的 JPG。') + '</p>' +
      '<p class="meta-line">图片地址：' + (src ? '<a href="' + esc(src) + '" target="_blank" rel="noopener">' + esc(src.split('/').pop()) + '</a>' : '无') + '</p>' +
      '</div></div>' +
      '<div class="grid3" style="margin-top:10px">' +
      '<label class="field"><span>图片来源 / 作者（中）</span><input data-bind="zh.imageCredit" placeholder="如：作者自摄 / 官网" value="' + esc(draft.zh.imageCredit) + '"></label>' +
      '<label class="field"><span>Photo credit (EN)</span><input data-bind="zh.imageCreditEn" value="' + esc(draft.zh.imageCreditEn) + '"></label>' +
      '<label class="field"><span>来源 / 许可链接</span><input data-bind="zh.imageCreditUrl" placeholder="https://" value="' + esc(draft.zh.imageCreditUrl) + '"></label>' +
      '</div><p class="hint muted small">版权信息显示在详情页照片下方，例如「图片来源：© 作者 / CC BY-SA 4.0」。</p>' +
      '</fieldset>' +

      '<fieldset><legend>资料来源（详情页引用）</legend>' +
      '<label class="field"><span>每行一条：名称 | 链接</span><textarea id="ed-sources" rows="4" placeholder="官方网站 | https://example.com">' + esc(sourcesToText(draft.zh.sources)) + '</textarea></label>' +
      '</fieldset>' +

      (editing && !stay && !isNew ? '<fieldset><legend>目录展示顺序</legend><div class="photo-actions">' +
        '<button type="button" class="btn small" data-move="top">置顶</button>' +
        '<button type="button" class="btn small" data-move="up">上移一位</button>' +
        '<button type="button" class="btn small" data-move="down">下移一位</button>' +
        '<button type="button" class="btn small" data-move="bottom">置底</button>' +
        '</div><p class="hint muted small">调整的是地图列表、目录与「同类地点」的默认顺序，点击即提交。</p></fieldset>' : '');

    $('ed-body').innerHTML = html;
    $('ed-danger').innerHTML = isNew ? '' : (stay
      ? '<span class="meta-line">住宿条目暂不支持隐藏/删除</span>'
      : '<button class="btn danger" id="ed-hide">隐藏条目</button><button class="btn danger" id="ed-del">删除条目</button>');

    $('ed-body').querySelectorAll('[data-bind]').forEach(el => {
      el.addEventListener('input', () => {
        setBound(el.dataset.bind, el.value);
        updateDirty();
      });
      if (DATE_FIELDS[el.dataset.bind]) el.addEventListener('blur', () => {
        const r = normalizeDate(el.value);
        if (r.ok) {
          el.value = r.value;
          setBound(el.dataset.bind, r.value);
          updateDirty();
        }
      });
    });
    $('ed-body').querySelectorAll('input[data-group]').forEach(el => {
      el.addEventListener('change', () => {
        const g = el.dataset.group;
        const cur = new Set(draft[g] || []);
        if (el.checked) cur.add(el.value); else cur.delete(el.value);
        draft[g] = Array.from(cur);
        updateDirty();
      });
    });
    const srcBox = $('ed-sources');
    if (srcBox) srcBox.addEventListener('input', () => { draft.zh.sources = textToSources(srcBox.value); updateDirty(); });
    const file = $('ed-file');
    if (file) file.addEventListener('change', () => onPickFile(file.files[0]));
    const clr = $('ed-img-clear');
    if (clr) clr.addEventListener('click', () => {
      pendingUpload = null; draft.zh.image = ''; renderEditor(); updateDirty();
    });
    if ($('ed-hide')) $('ed-hide').addEventListener('click', () => submitQuick({ op: 'hide', id: editing.id }, '隐藏 #' + editing.id + ' ' + editing.zh.name));
    if ($('ed-del')) $('ed-del').addEventListener('click', () => submitQuick({ op: 'delete', id: editing.id }, '删除 #' + editing.id + ' ' + editing.zh.name, true));
    $('ed-body').querySelectorAll('[data-move]').forEach(b => b.addEventListener('click', () => submitMove(b.dataset.move)));
    updateDirty();
  }

  function updateDirty() {
    const ops = buildOps();
    const n = ops.length ? (ops[0].op === 'update' ? Object.keys(ops[0]).length - 2 : 1) : 0;
    $('ed-dirty').textContent = n ? '有未保存的修改' : '没有修改';
    $('ed-save').classList.toggle('primary', n > 0);
  }

  function normNum(v) { return v === '' || v == null ? null : Number(v); }
  function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

  function buildOps() {
    if (!draft) return [];
    if (isNew) {
      const op = { op: 'create', zh: {}, en: {}, enrich: {} };
      ['name', 'region', 'country', 'category', 'address', 'ticket', 'hours', 'desc', 'website', 'verifiedAt', 'image', 'imageCredit', 'imageCreditEn', 'imageCreditUrl'].forEach(k => { op.zh[k] = draft.zh[k] || ''; });
      op.zh.lat = normNum(draft.zh.lat); op.zh.lng = normNum(draft.zh.lng);
      op.zh.sources = draft.zh.sources;
      ['name', 'location', 'desc', 'travel', 'visitChecked', 'visitSource', 'visitSourceLabel'].forEach(k => { op.en[k] = draft.en[k] || ''; });
      op.enrich = clone(draft.enrich);
      op.purposes = draft.purposes;
      op.sections = draft.sections.slice();
      op.tags = draft.tags.slice();
      return [op];
    }
    const op = { op: 'update', id: editing.id };
    const zh = {};
    ['name', 'region', 'country', 'category', 'address', 'ticket', 'hours', 'desc', 'website', 'verifiedAt', 'imageCredit', 'imageCreditEn', 'imageCreditUrl', 'image'].forEach(k => {
      if ((draft.zh[k] || '') !== (editing.zh[k] || '')) zh[k] = draft.zh[k] || '';
    });
    if (editing.stay) delete zh.image;
    ['lat', 'lng'].forEach(k => {
      if (normNum(draft.zh[k]) !== (editing.zh[k] == null ? null : Number(editing.zh[k]))) zh[k] = normNum(draft.zh[k]);
    });
    if (!same(draft.zh.sources, editing.zh.sources || [])) zh.sources = draft.zh.sources;
    if (Object.keys(zh).length) op.zh = zh;
    const en = {};
    ['name', 'location', 'desc', 'travel', 'visitChecked', 'visitSource', 'visitSourceLabel'].forEach(k => {
      if ((draft.en[k] || '') !== (editing.en[k] || '')) en[k] = draft.en[k] || '';
    });
    if (Object.keys(en).length) op.en = en;
    const e0 = editing.enrich;
    const enrich = {};
    ['status', 'checked', 'source'].forEach(k => { if ((draft.enrich[k] || '') !== (e0[k] || '')) enrich[k] = draft.enrich[k] || ''; });
    if (draft.enrich.sourceLabel.zh !== ((e0.sourceLabel || {}).zh || '') || draft.enrich.sourceLabel.en !== ((e0.sourceLabel || {}).en || '')) enrich.sourceLabel = clone(draft.enrich.sourceLabel);
    if (Object.keys(enrich).length) op.enrich = enrich;
    if (!same(draft.purposes.slice().sort(), (editing.purposes || []).slice().sort())) op.purposes = draft.purposes;
    if (!same(draft.sections.slice().sort(), (editing.sections || []).slice().sort())) op.sections = draft.sections;
    if (!same(draft.tags.slice().sort(), (editing.tags || []).slice().sort())) op.tags = draft.tags;
    return Object.keys(op).length > 2 ? [op] : [];
  }

  $('ed-save').addEventListener('click', async () => {
    if (busy) return;
    // Normalise and validate before uploading any photo or committing a request, so a typo
    // like 2026-9-29 never wastes an upload or triggers a 2–4 minute rejected workflow run.
    const dateErrors = validateDates();
    syncDateInputs();
    if (dateErrors.length) {
      const first = dateErrors[0];
      banner('err', '保存前请修正：' + esc(first.label + ' ' + first.error));
      const el = $('ed-body').querySelector('[data-bind="' + first.path + '"]');
      if (el) el.focus();
      updateDirty();
      return;
    }
    const ops = buildOps();
    if (!ops.length) { closeEditor(true); return; }
    if (isNew) {
      const o = ops[0];
      const missing = [];
      if (!o.zh.name) missing.push('中文名称');
      if (!o.zh.country) missing.push('国家/地区');
      if (!o.zh.lat && o.zh.lat !== 0 || !o.zh.lng && o.zh.lng !== 0) missing.push('经纬度');
      if (!o.en.name) missing.push('英文名称'); if (!o.en.location) missing.push('英文地址');
      if (!o.en.desc) missing.push('英文简介'); if (!o.en.travel) missing.push('英文参观信息');
      if (missing.length) { banner('err', '新增条目还需要：' + esc(missing.join('、'))); return; }
    }
    $('ed-save').disabled = true;
    $('ed-close').disabled = true;
    $('ed-save').textContent = '保存中…';
    let uploaded = null;
    let uploadedBlob = null;
    try {
      if (pendingUpload) {
        uploadedBlob = pendingUpload;
        const prevImage = draft.zh.image || '';
        banner('busy', '正在上传图片（' + Math.round(uploadedBlob.blob.size / 1024) + ' KB）…');
        const up = await uploadPending().catch(e => { e.stage = 'upload'; throw e; });
        uploaded = { name: up.name, sha: up.sha, prevImage };
        draft.zh.image = up.url;
        if (isNew) ops[0].zh.image = up.url; else ops[0].zh = Object.assign({}, ops[0].zh, { image: up.url });
        pendingUpload = null;
        renderEditor();
      }
      const summary = isNew ? '新增条目 #' + '「' + draft.zh.name + '」' : '编辑 #' + editing.id + ' ' + (editing.zh.name === draft.zh.name ? editing.zh.name : editing.zh.name + ' → ' + draft.zh.name);
      await submitRequest({ v: 1, summary, ops }, summary);
      closeEditor(true);
    } catch (err) {
      // Failed upload / commit / rejected request: remove the orphan photo and restore the
      // user's local selection so a fix + retry is self-contained. For a timeout or build
      // failure after the request was committed, keep the uploaded photo referenced by draft.
      if (uploaded) {
        if (err.stage === 'upload' || err.stage === 'commit' || err.stage === 'rejected') {
          try {
            await gh('DELETE', '/contents/' + encodeURIComponent(uploaded.name), {
              message: '[cms-upload] remove unused upload', sha: uploaded.sha, branch: BRANCH
            }, { timeout: 20000 });
          } catch (e) { /* worker prunes unreferenced cms-*.jpg on the next pass */ }
          draft.zh.image = uploaded.prevImage;
          pendingUpload = uploadedBlob;
        } else {
          pendingUpload = null;
        }
        renderEditor();
      }
      banner('err', '保存失败：' + esc(err.message || String(err)) +
        (err.logUrl ? ' · <a href="' + esc(err.logUrl) + '" target="_blank" rel="noopener">查看日志 ↗</a>' : ''));
    } finally {
      $('ed-save').disabled = false;
      $('ed-close').disabled = false;
      $('ed-save').textContent = '保存';
      updateDirty();
    }
  });

  function submitMove(dir) {
    const ids = CAT.entries.map(e => e.id);
    const i = ids.indexOf(editing.id);
    if (i < 0) return;
    const others = ids.filter(id => id !== editing.id);
    let op;
    if (dir === 'top') op = others.length ? { op: 'move', id: editing.id, before: others[0] } : null;
    else if (dir === 'bottom') op = others.length ? { op: 'move', id: editing.id, after: others[others.length - 1] } : null;
    else if (dir === 'up') op = i > 0 ? { op: 'move', id: editing.id, before: ids[i - 1] } : null;
    else op = i < ids.length - 1 ? { op: 'move', id: editing.id, after: ids[i + 1] } : null;
    if (!op) return;
    submitQuick(op, '调整顺序 #' + editing.id + ' ' + editing.zh.name).then(ok => { if (ok) closeEditor(true); });
  }

  /* ------------------------------------------------------------ images */
  async function onPickFile(file) {
    if (!file) return;
    if (!/^image\//.test(file.type)) { alert('请选择图片文件'); return; }
    try {
      $('ed-upload-state').textContent = '压缩中…';
      const blob = await resizeImage(file, 1600);
      const name = 'cms-' + (editing ? editing.id : 'new') + '-' + Date.now() + '.jpg';
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(blob);
      pendingUpload = { name, blob };
      draft.zh.image = previewUrl;
      renderEditor();
      $('ed-upload-state').textContent = '待上传：' + name + '（' + Math.round(blob.size / 1024) + ' KB，保存时上传）';
      updateDirty();
    } catch (err) {
      alert('处理图片失败：' + (err.message || err));
      $('ed-upload-state').textContent = '图片处理失败';
    }
  }
  function resizeImage(file, max) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      const cleanup = () => URL.revokeObjectURL(url);
      img.onload = () => {
        try {
          // Large phone photos can be 8–15 MB; step down dimensions and quality until the
          // upload stays comfortably small and fast on mobile networks.
          const steps = [
            { max: max, q: 0.86 }, { max: 1400, q: 0.82 }, { max: 1200, q: 0.78 },
            { max: 1000, q: 0.72 }, { max: 900, q: 0.65 }
          ];
          const attempt = i => {
            if (i >= steps.length) { cleanup(); return reject(new Error('图片过大，无法压缩到 1.5 MB 以内，请换一张照片')); }
            const st = steps[i];
            const scale = Math.min(1, st.max / Math.max(img.naturalWidth, img.naturalHeight));
            const w = Math.max(1, Math.round(img.naturalWidth * scale));
            const h = Math.max(1, Math.round(img.naturalHeight * scale));
            const cv = document.createElement('canvas');
            cv.width = w; cv.height = h;
            const ctx = cv.getContext('2d');
            ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, w, h);
            ctx.drawImage(img, 0, 0, w, h);
            cv.toBlob(b => {
              if (!b) { cleanup(); return reject(new Error('浏览器无法导出图片')); }
              if (b.size <= MAX_UPLOAD_BYTES || i === steps.length - 1) { cleanup(); resolve(b); }
              else attempt(i + 1);
            }, 'image/jpeg', st.q);
          };
          attempt(0);
        } catch (e) { cleanup(); reject(e); }
      };
      img.onerror = () => { cleanup(); reject(new Error('无法读取该图片，请换一张 JPG/PNG 照片')); };
      img.src = url;
    });
  }
  async function uploadPending() {
    const { name, blob } = pendingUpload;
    const content = await blobToB64(blob);
    const res = await gh('PUT', '/contents/' + encodeURIComponent(name), {
      message: '[cms-upload] photo for ' + (editing ? '#' + editing.id : 'new entry'),
      content, branch: BRANCH
    }, { timeout: UPLOAD_TIMEOUT });
    return { url: RAW + encodeURIComponent(name), name, sha: res.content && res.content.sha };
  }

  /* ------------------------------------------------------------ galleries */
  function renderGalleriesTab() {
    const sel = $('g-section');
    const keys = Object.keys(CAT.galleries || {});
    if (!sel.options.length) {
      sel.innerHTML = keys.map(k => {
        const meta = CAT.options.gallerySections.find(s => s.id === k) || { zh: k };
        return '<option value="' + esc(k) + '">' + esc(meta.zh) + '</option>';
      }).join('');
      sel.value = keys[0] || '';
    }
    if (!gSection) gSection = sel.value;
    sel.value = gSection;
    const items = CAT.galleries[gSection] || [];
    if (!gOrder || gOrder.section !== gSection) {
      gOrder = { section: gSection, ids: items.map(it => it.placeId) };
    }
    const byId = {};
    items.forEach(it => { byId[it.placeId] = it; });
    $('g-list').innerHTML = gOrder.ids.map((pid, i) => {
      const it = byId[pid] || {};
      const img = it.image ? (String(it.image).startsWith('http') ? it.image : '../' + it.image.split('/').map(encodeURIComponent).join('/')) : '';
      return '<li class="gitem" data-id="' + pid + '"><span class="pos">' + (i + 1) + '</span>' +
        (img ? '<img src="' + esc(img) + '" alt="" loading="lazy">' : '<img alt="">') +
        '<span><b>' + esc(it.name || '') + '</b><br><span class="muted small">' + esc(it.country || '') + ' · #' + pid + '</span></span>' +
        '<span class="ops"><button type="button" class="btn small" data-g="up"' + (gSaving || i === 0 ? ' disabled' : '') + '>↑</button>' +
        '<button type="button" class="btn small" data-g="down"' + (gSaving || i === gOrder.ids.length - 1 ? ' disabled' : '') + '>↓</button></span></li>';
    }).join('');
    const orig = items.map(it => it.placeId).join(',');
    sel.disabled = gSaving;
    $('g-save').disabled = gSaving || gOrder.ids.join(',') === orig;
  }
  $('g-section').addEventListener('change', () => { gSection = $('g-section').value; gOrder = null; renderGalleriesTab(); });
  $('g-list').addEventListener('click', e => {
    const btn = e.target.closest('button[data-g]');
    if (!btn || gSaving) return;
    const li = btn.closest('.gitem');
    const pid = Number(li.dataset.id);
    const i = gOrder.ids.indexOf(pid);
    const j = btn.dataset.g === 'up' ? i - 1 : i + 1;
    if (i < 0 || j < 0 || j >= gOrder.ids.length) return;
    const tmp = gOrder.ids[i]; gOrder.ids[i] = gOrder.ids[j]; gOrder.ids[j] = tmp;
    renderGalleriesTab();
  });
  $('g-save').addEventListener('click', async () => {
    if (gSaving || $('g-save').disabled) return;
    gSaving = true;
    renderGalleriesTab();
    const meta = CAT.options.gallerySections.find(s => s.id === gSection) || { zh: gSection };
    try {
      await submitRequest({ v: 1, summary: '调整首页图集顺序：' + meta.zh, ops: [{ op: 'reorder_gallery', section: gSection, order: gOrder.ids.slice() }] }, '调整首页图集顺序：' + meta.zh);
      gOrder = null;
    } catch (err) {
      banner('err', '提交失败：' + esc(err.message || String(err)));
    } finally {
      gSaving = false;
      renderGalleriesTab();
    }
  });

  /* ------------------------------------------------------------ trash */
  function renderTrash() {
    const rows = [];
    (CAT.hidden || []).forEach(e => rows.push({ e, state: 'hidden' }));
    (CAT.deleted || []).forEach(e => rows.push({ e, state: 'deleted' }));
    $('trash').innerHTML = rows.map(({ e, state }) =>
      '<div class="row" style="cursor:default"><span class="id">#' + e.id + '</span>' +
      '<span><span class="name">' + esc(e.zh.name) + '</span><span class="sub"> ' + esc(e.en.name || '') + ' · ' + esc(e.zh.country || '') + '</span></span>' +
      '<span class="tags"><span class="chip ' + (state === 'hidden' ? 'hidden' : '') + '">' + (state === 'hidden' ? '已隐藏' : '已删除') + '</span>' +
      '<span class="muted small">' + esc(dateLabel(e.at)) + '</span>' +
      '<button class="btn small" data-restore="' + e.id + '">恢复</button></span></div>'
    ).join('') || '<p class="muted">回收站是空的。</p>';
    $('trash').querySelectorAll('[data-restore]').forEach(b => b.addEventListener('click', () => {
      submitRequest({ v: 1, summary: '恢复条目 #' + b.dataset.restore, ops: [{ op: 'restore', id: Number(b.dataset.restore) }] }, '恢复条目 #' + b.dataset.restore)
        .catch(err => banner('err', '提交失败：' + esc(err.message || String(err))));
    }));
  }

  /* ------------------------------------------------------------ history */
  let historyLoaded = false;
  async function loadHistory(force) {
    if (PREVIEW) { $('history').innerHTML = '<p class="muted">本地预览模式不读取 GitHub 提交记录。</p>'; return; }
    if (historyLoaded && !force) return;
    $('history').innerHTML = '<p class="muted">读取提交记录…</p>';
    try {
      const commits = await gh('GET', '/commits?sha=' + BRANCH + '&path=atlas.html&per_page=30');
      historyLoaded = true;
      $('history').innerHTML = commits.map(c => {
        const msg = (c.commit.message || '').split('\n')[0];
        const when = dateLabel(c.commit.author && c.commit.author.date);
        return '<div class="row" style="cursor:default"><span class="id">' + esc(c.sha.slice(0, 7)) + '</span>' +
          '<span><span class="name">' + esc(msg) + '</span><span class="sub"> ' + esc(when) + ' · ' + esc((c.commit.author && c.commit.author.name) || '') + '</span></span>' +
          '<span class="tags"><a class="btn small ghost" href="https://github.com/' + REPO + '/commit/' + c.sha + '" target="_blank" rel="noopener">查看</a>' +
          '<button class="btn small danger" data-rollback="' + c.sha + '">回退到此</button></span></div>';
      }).join('') || '<p class="muted">暂无记录。</p>';
      $('history').querySelectorAll('[data-rollback]').forEach(b => b.addEventListener('click', () => {
        const sha = b.dataset.rollback;
        if (!confirm('回退 atlas.html 等数据文件到 ' + sha.slice(0, 7) + '？\n该版本之后的条目修改、新增、隐藏都会被撤销（可通过再次回退恢复）。')) return;
        submitRequest({ op: 'rollback', sha, summary: '回退到 ' + sha.slice(0, 7) }, '回退到 ' + sha.slice(0, 7));
      }));
    } catch (err) {
      $('history').innerHTML = '<p class="muted">无法读取提交记录：' + esc(err.message || String(err)) + '（Token 需要 Contents 读权限）</p>';
    }
  }

  /* ------------------------------------------------------------ submit + polling */
  async function submitQuick(op, summary, dangerous) {
    if (dangerous && !confirm('确定删除？\n' + summary + '\n\n删除后条目进入回收站，可恢复。')) return false;
    if (!dangerous) {
      if (op.op === 'hide' && !confirm('隐藏后条目从地图、目录、检索中消失，可在回收站恢复。继续？')) return false;
    }
    try {
      await submitRequest({ v: 1, summary, ops: [op] }, summary);
      return true;
    } catch (err) {
      banner('err', '提交失败：' + esc(err.message || String(err)));
      return false;
    }
  }

  async function submitRequest(payload, summary) {
    if (PREVIEW) throw new Error('本地预览模式为只读，保存功能已停用');
    if (busy) throw new Error('上一个保存还在处理中');
    busy = true;
    const prevGen = CAT ? CAT.generatedAt : '';
    const id = Date.now() + '-' + Math.random().toString(36).slice(2, 7);
    const path = '/contents/cms/inbox/' + id + '.json';
    banner('busy', '正在提交到 GitHub…');
    let commit;
    try {
      commit = await gh('PUT', path, {
        message: '[cms] ' + summary,
        content: b64utf8(JSON.stringify(payload)),
        branch: BRANCH
      }, { timeout: 60000 });
    } catch (err) {
      busy = false;
      err.stage = 'commit'; // the inbox request never reached GitHub; nothing to wait for
      throw err;
    }
    const sha = commit.commit.sha;
    banner('busy', '已提交（' + sha.slice(0, 7) + '），等待自动构建更新网站…（一般 2–4 分钟）');
    try {
      const result = await waitForBuild(sha, prevGen, id);
      if (result.result === 'ok') {
        banner('ok', '已更新上线：' + esc(summary) + ' · <a href="https://github.com/' + REPO + '/commit/' + sha + '" target="_blank" rel="noopener">查看提交</a>');
        return;
      }
      const err = new Error();
      err.stage = result.result;
      if (result.result === 'rejected') {
        err.message = '保存未生效：' + (result.detail || '请求未通过自动校验') + '（网站数据未改变，请修正后重试）';
        err.logUrl = 'https://github.com/' + REPO + '/blob/' + BRANCH + '/cms/failed/' + encodeURIComponent(id) + '.json.error.txt';
      } else if (result.result === 'failed') {
        err.message = '自动构建失败（数据未变，可修正后重存，或回退该提交）';
        err.logUrl = 'https://github.com/' + REPO + '/actions/workflows/' + WORKFLOW;
      } else {
        err.message = '等待自动构建超时（约 6 分钟），请查看 Actions 确认结果；如未生效可重试保存';
        err.logUrl = 'https://github.com/' + REPO + '/actions/workflows/' + WORKFLOW;
      }
      throw err;
    } finally {
      busy = false;
    }
  }

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

  // After the worker ran: a rejected request is moved to cms/failed/<id>.json, an applied one
  // disappears from cms/inbox/. Requests are isolated, so a sibling can fail while ours succeeds.
  async function requestOutcome(reqId) {
    const file = encodeURIComponent(reqId);
    try {
      await gh('GET', '/contents/cms/failed/' + file + '.json?ref=' + BRANCH);
      let detail = '';
      try {
        const e = await gh('GET', '/contents/cms/failed/' + file + '.json.error.txt?ref=' + BRANCH);
        const text = unb64utf8(e && e.content);
        detail = (text.split('\n').map(s => s.trim()).filter(Boolean).pop() || '').slice(0, 240);
      } catch (_) { /* error log is optional */ }
      return { state: 'rejected', detail };
    } catch (e) {
      if (e.status !== 404) return { state: 'unknown' };
    }
    try {
      await gh('GET', '/contents/cms/inbox/' + file + '.json?ref=' + BRANCH);
      return { state: 'pending' };
    } catch (e) {
      if (e.status === 404) return { state: 'applied' };
    }
    return { state: 'unknown' };
  }

  async function waitForBuild(sha, prevGen, reqId) {
    // 1) follow the workflow run for this commit (needs optional Actions read)
    let run = null;
    for (let i = 0; i < 12 && !run; i++) {
      await sleep(4000);
      try {
        const runs = await gh('GET', '/actions/workflows/' + WORKFLOW + '/runs?branch=' + BRANCH + '&per_page=15');
        run = (runs.workflow_runs || []).find(r => r.head_sha === sha) || null;
      } catch (e) {
        if (e.status === 403 || e.status === 404) break; // token without Actions scope: fall back to catalogue polling
        throw e;
      }
    }
    if (run) {
      for (let i = 0; i < 24 && run.status !== 'completed'; i++) {
        await sleep(5000);
        try { run = await gh('GET', '/actions/runs/' + run.id); } catch (e) { run = null; break; }
      }
    }
    // 2) poll this request's own fate, then wait for the regenerated catalogue (Pages deploy).
    for (let k = 0; k < 90; k++) {
      await sleep(4000);
      const outcome = await requestOutcome(reqId);
      if (outcome.state === 'rejected') return { result: 'rejected', detail: outcome.detail };
      if (outcome.state === 'applied') {
        await loadCatalogue().catch(() => {});
        if (CAT && CAT.generatedAt !== prevGen) return { result: 'ok' };
        continue;
      }
      if (k >= 11 && run && run.status === 'completed' && run.conclusion !== 'success') return { result: 'failed' };
    }
    return { result: 'timeout' };
  }

  /* ------------------------------------------------------------ start */
  const articleEditor = window.ArticleEditor ? window.ArticleEditor.mount({gh, encode:b64utf8, decodeBase64:unb64utf8, preview:PREVIEW, isBusy:()=>busy}) : {dirty:()=>false,working:()=>false};
  window.addEventListener('beforeunload', e => {
    if (hasUnsaved() || articleEditor.dirty() || articleEditor.working()) { e.preventDefault(); e.returnValue = ''; }
  });
  boot();
})();
