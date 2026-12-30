/* Prison Journey shared store.
 * One IndexedDB database is the ONLY source of truth for personal footprints.
 * Same-origin pages (zh/en, atlas iframe, installed PWA) share this module and this DB.
 * No localStorage writes after migration; legacy data is backed up and kept.
 */
(function () {
  'use strict';

  var DB_NAME = 'prison-journey';
  var DB_VERSION = 1;
  var CHANNEL = 'prison-journey';
  var LEGACY_KEYS = ['prison_checked', 'prison_checked_dates', 'prison_wishlist'];
  var BACKUP_FORMAT = 'prison-journey-backup';
  var BACKUP_VERSION = 1;
  var SNAPSHOT_KEEP = 10;
  var DAILY_SNAPSHOT_DAYS = 30;
  // Permanent canonical aliases: retired ID -> surviving ID.
  // Old visit dates and notes are preserved in both the canonical record and
  // the linked audit entry; an existing date is never overwritten.
  var CANONICAL_ALIASES = { '258': '257' };

  var db = null;
  var opening = null;
  var state = { records: {}, unmatched: {}, idMap: {}, meta: {} };
  var places = null;                 // [{ id, country, ... }] injected by the caller
  var listeners = [];
  var channel = null;
  var selfEcho = 0;

  // ---------- helpers ----------
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function now() { return Date.now(); }

  // Local natural date, never UTC / ISO conversion.
  function localDate(d) {
    d = d || new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function validDate(s) {
    if (s === '' || s === null || s === undefined) return true;
    if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    var p = s.split('-'), y = +p[0], m = +p[1], d = +p[2];
    var dt = new Date(y, m - 1, d);
    return dt.getFullYear() === y && dt.getMonth() === m - 1 && dt.getDate() === d;
  }
  function emit(evt) {
    listeners.slice().forEach(function (fn) { try { fn(evt); } catch (e) { /* listener must not break the store */ } });
  }
  function notify(detail) {
    selfEcho++;
    if (channel) { try { channel.postMessage({ t: now(), echo: selfEcho, detail: detail || {} }); } catch (e) {} }
    emit({ type: 'change', local: true, detail: detail || {} });
  }

  // ---------- IndexedDB plumbing ----------
  function openDB() {
    if (db) return Promise.resolve(db);
    if (opening) return opening;
    opening = new Promise(function (resolve, reject) {
      var req;
      try { req = indexedDB.open(DB_NAME, DB_VERSION); }
      catch (e) { reject(e); return; }
      req.onupgradeneeded = function (e) {
        var d = e.target.result;
        if (!d.objectStoreNames.contains('records')) d.createObjectStore('records', { keyPath: 'id' });
        if (!d.objectStoreNames.contains('unmatched')) d.createObjectStore('unmatched', { keyPath: 'id' });
        if (!d.objectStoreNames.contains('idMap')) d.createObjectStore('idMap', { keyPath: 'oldId' });
        if (!d.objectStoreNames.contains('snapshots')) d.createObjectStore('snapshots', { keyPath: 'seq', autoIncrement: true });
        if (!d.objectStoreNames.contains('meta')) d.createObjectStore('meta', { keyPath: 'key' });
      };
      req.onsuccess = function () {
        db = req.result;
        db.onversionchange = function () { try { db.close(); } catch (e) {} db = null; };
        resolve(db);
      };
      req.onerror = function () { reject(req.error || new Error('indexedDB.open failed')); };
      req.onblocked = function () { reject(new Error('indexedDB.open blocked by another tab')); };
    }).catch(function (e) { opening = null; throw e; });
    return opening;
  }

  function reqPromise(req) {
    return new Promise(function (resolve, reject) {
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error || new Error('IDB request failed')); };
    });
  }
  function txPromise(tx) {
    return new Promise(function (resolve, reject) {
      tx.oncomplete = function () { resolve(); };
      tx.onabort = tx.onerror = function () { reject(tx.error || new Error('IDB transaction aborted')); };
    });
  }
  function all(store) { return reqPromise(store.getAll()); }
  function keyValues(rows) {
    var o = {};
    rows.forEach(function (r) { o[r.id || r.oldId || r.key] = r; });
    return o;
  }

  // ---------- snapshot policy ----------
  // Keep the last 10 modification snapshots, plus the last snapshot of each day
  // within the last 30 days. All cleanup happens inside the SAME transaction.
  function snapshotPayload() {
    return { records: clone(state.records), unmatched: clone(state.unmatched), idMap: clone(state.idMap) };
  }
  function pruneSnapshotKeys(snaps) {
    var bySeq = {};
    snaps.forEach(function (s) { bySeq[s.seq] = s; });
    var seqs = Object.keys(bySeq).map(Number).sort(function (a, b) { return b - a; });
    var keep = {};
    seqs.slice(0, SNAPSHOT_KEEP).forEach(function (s) { keep[s] = true; });
    var cutoff = localDate(new Date(now() - DAILY_SNAPSHOT_DAYS * 86400000));
    var lastOfDay = {};
    seqs.forEach(function (s) {
      var snap = bySeq[s];
      var day = snap.day || localDate(new Date(snap.ts || now()));
      if (day >= cutoff && !lastOfDay[day]) lastOfDay[day] = s;
    });
    Object.keys(lastOfDay).forEach(function (d) { keep[lastOfDay[d]] = true; });
    return { keep: keep, bySeq: bySeq };
  }

  // One transaction: snapshot + data change + version/meta update + snapshot cleanup.
  function mutate(kind, mutator) {
    return openDB().then(function (d) {
      var tx = d.transaction(['records', 'unmatched', 'idMap', 'snapshots', 'meta'], 'readwrite');
      var rs = tx.objectStore('records'), us = tx.objectStore('unmatched'),
          ms = tx.objectStore('idMap'), ss = tx.objectStore('snapshots'), mt = tx.objectStore('meta');
      return withCurrent(tx, function () {
        var snap = {
          ts: now(), day: localDate(), reason: kind,
          payload: snapshotPayload()
        };
        ss.add(snap);
        mutator(rs, us, ms, mt);
        var ver = (state.meta.version || 0) + 1;
        state.meta.version = ver;
        state.meta.lastModified = snap.ts;
        state.meta.lastReason = kind;
        mt.put({ key: 'schema', value: DB_VERSION, version: ver });
        mt.put({ key: 'lastModified', value: snap.ts, version: ver });
        // Prune snapshots inside the same transaction.
        all(ss).then(function (snaps) {
          var p = pruneSnapshotKeys(snaps);
          Object.keys(p.bySeq).forEach(function (s) {
            if (!p.keep[s]) ss.delete(Number(s));
          });
        }).catch(function () { /* pruning failure must not abort the write */ });
        return ver;
      }).then(function (ver) { notify({ kind: kind, version: ver }); return ver; })
        .catch(function (e) {
          // A failed transaction must never leave in-memory state out of sync.
          return loadState().then(function () { throw e; }, function () { throw e; });
        });
    });
  }

  function loadState() {
    return openDB().then(function (d) {
      return readCurrent(d.transaction(['records', 'unmatched', 'idMap', 'meta'], 'readonly'));
    });
  }

  // Read the committed state under the same lock as the snapshot and patch.
  function readCurrent(tx) {
    return Promise.all([
      all(tx.objectStore('records')), all(tx.objectStore('unmatched')),
      all(tx.objectStore('idMap')), all(tx.objectStore('meta'))
    ]).then(function (r) {
      state.records = keyValues(r[0]);
      state.unmatched = keyValues(r[1]);
      state.idMap = keyValues(r[2]);
      var meta = {};
      r[3].forEach(function (m) { meta[m.key] = m.value === undefined ? m : m.value; });
      meta.version = (r[3].find(function (m) { return m.key === 'schema'; }) || {}).version || 0;
      state.meta = meta;
      return clone(state);
    });
  }

  function withCurrent(tx, apply) {
    var done = txPromise(tx);
    var work = readCurrent(tx).then(function () {
      if (!state.meta.migration || !state.meta.migration.done) throw migrationError();
      return apply();
    }).catch(function (err) {
      try { tx.abort(); } catch (_) {}
      throw err;
    });
    return Promise.all([work, done]).then(function (result) { return result[0]; });
  }

  // ---------- legacy migration ----------
  // Backup raw localStorage first, then migrate in ONE transaction.
  // The "migration done" flag lives in the same transaction: an aborted
  // migration never sets it, so a restart retries safely without duplication.
  function migrationError() {
    return new Error(document.documentElement.lang.startsWith('en') ?
      'Legacy records unreadable. Migration stopped. Original data retained.' :
      '无法读取旧足迹，迁移已停止，原始数据已保留。');
  }

  function migrateLegacy() {
    return openDB().then(function (d) {
      var tx = d.transaction(['meta'], 'readwrite');
      var st = tx.objectStore('meta');
      var done = txPromise(tx);
      var prepare = Promise.all([reqPromise(st.get('migration')), reqPromise(st.get('legacyBackup'))])
        .then(function (results) {
          if (results[0] && results[0].done) return null;
          var raw = {};
          try {
            LEGACY_KEYS.forEach(function (k) { raw[k] = localStorage.getItem(k); });
          } catch (_) { throw migrationError(); }
          var any = LEGACY_KEYS.some(function (k) { return raw[k] !== null; });
          if (!any && results[1]) throw migrationError();
          if (any && !results[1]) st.put({ key: 'legacyBackup', value: { at: now(), raw: raw, done: false } });
          var flag = { done: !any, backedUp: any, at: now() };
          st.put({ key: 'migration', value: flag, done: !any, backedUp: any });
          return any ? raw : null;
        });
      return Promise.all([prepare, done]).then(function (r) {
        if (r[0]) return doMigrate(r[0]);
      });
    });
  }

  function doMigrate(raw) {
    var checked, dates, wish;
    function validId(id) {
      return (Number.isSafeInteger(id) || (typeof id === 'string' && id.trim().length > 0)) &&
        !Object.prototype.hasOwnProperty.call(Object.prototype, id);
    }
    try {
      checked = JSON.parse(raw.prison_checked === null ? '[]' : raw.prison_checked);
      dates = JSON.parse(raw.prison_checked_dates === null ? '{}' : raw.prison_checked_dates);
      wish = JSON.parse(raw.prison_wishlist === null ? '[]' : raw.prison_wishlist);
    } catch (_) { throw migrationError(); }
    if (!Array.isArray(checked) || !checked.every(validId) ||
        !Array.isArray(wish) || !wish.every(validId) ||
        !dates || typeof dates !== 'object' || Array.isArray(dates) ||
        !Object.keys(dates).every(function (id) { return validId(id) && validDate(dates[id]); })) {
      throw migrationError();
    }

    var seen = Object.create(null);
    var rows = [];
    checked.forEach(function (id) {
      var key = String(id);
      if (seen[key]) return;
      seen[key] = true;
      var dt = dates[key] !== undefined ? dates[key] : (dates[id] !== undefined ? dates[id] : '');
      rows.push({ id: key, visited: true, wish: false, date: validDate(dt) ? (dt || '') : '', updatedAt: now(), source: 'legacy' });
    });
    wish.forEach(function (id) {
      var key = String(id);
      if (seen[key]) { rows.forEach(function (r) { if (r.id === key) r.wish = true; }); return; }
      seen[key] = true;
      rows.push({ id: key, visited: false, wish: true, date: '', updatedAt: now(), source: 'legacy' });
    });
    // Dates for ids that never appeared in prison_checked are kept as unmatched candidates.
    Object.keys(dates).forEach(function (key) {
      if (seen[key]) return;
      seen[key] = true;
      var dt = dates[key];
      rows.push({ id: key, visited: true, wish: false, date: validDate(dt) ? (dt || '') : '', updatedAt: now(), source: 'legacy-date-only' });
    });

    return openDB().then(function (d) {
      var tx = d.transaction(['records', 'unmatched', 'idMap', 'snapshots', 'meta'], 'readwrite');
      var rs = tx.objectStore('records'), ss = tx.objectStore('snapshots'), mt = tx.objectStore('meta');
      var done = txPromise(tx);
      // Another tab may already have completed migration after our backup.
      var write = reqPromise(mt.get('migration')).then(function (flag) {
        if (flag && flag.done) return;
        ss.add({ ts: now(), day: localDate(), reason: 'pre-migration', payload: { records: {}, unmatched: {}, idMap: {} } });
        rows.forEach(function (r) { rs.put(r); });
        var ver = (state.meta.version || 0) + 1;
        mt.put({ key: 'schema', value: DB_VERSION, version: ver });
        mt.put({ key: 'lastModified', value: now(), version: ver });
        // The completion flag is written in THIS transaction only.
        mt.put({ key: 'migration', value: { done: true, backedUp: true, at: now(), count: rows.length }, done: true, backedUp: true });
      });
      return Promise.all([write, done]).then(function () {
        return { done: true, skipped: false, backedUp: true, count: rows.length };
      });
    }).then(function (r) {
      return loadState().then(function () { notify({ kind: 'migration' }); return r; });
    });
  }

  // ---------- reconciliation ----------
  // Records whose id is no longer in the current place catalogue are moved to
  // `unmatched` (never deleted); records that become valid again move back.
  // No id conversion is ever applied implicitly.
  function reconcile() {
    if (!places || !places.length) return Promise.resolve({ moved: 0, restored: 0 });
    var ids = {};
    places.forEach(function (p) { ids[String(p.id)] = true; });
    var toMove = Object.keys(state.records).filter(function (id) { return !ids[id]; });
    var toRestore = Object.keys(state.unmatched).filter(function (id) { return ids[id] && !state.unmatched[id].linked; });
    if (!toMove.length && !toRestore.length) return Promise.resolve({ moved: 0, restored: 0 });
    return mutate('reconcile', function (rs, us) {
      toMove.forEach(function (id) {
        if (!state.records[id]) return;
        var r = clone(state.records[id]);
        r.reason = 'no-match';
        us.put(r);
        rs.delete(id);
        delete state.records[id];
        state.unmatched[id] = r;
      });
      toRestore.forEach(function (id) {
        if (!state.unmatched[id] || state.unmatched[id].linked) return;
        var r = clone(state.unmatched[id]);
        delete r.reason;
        delete r.linked;
        rs.put(r);
        us.delete(id);
        delete state.unmatched[id];
        state.records[id] = r;
      });
    }).then(function () { return { moved: toMove.length, restored: toRestore.length }; });
  }

  // ---------- public mutations ----------
  function writeRecord(id, patch, kind) {
    id = String(id);
    if (patch.date !== undefined && !validDate(patch.date)) return Promise.reject(new Error('invalid date'));
    return mutate(kind, function (rs, us) {
      var r = clone(state.records[id] || { id: id, visited: false, wish: false, date: '', updatedAt: now() });
      Object.keys(patch).forEach(function (k) { r[k] = patch[k]; });
      r.updatedAt = now();
      if (r.visited) r.wish = false;              // visited places leave the wishlist
      if (!r.visited && !r.wish && !r.date && !r.source) {
        // Nothing left worth keeping: remove the empty record (still snapshotted).
        rs.delete(id);
        delete state.records[id];
      } else {
        rs.put(r);
        state.records[id] = r;
      }
      // unmatched entries for the same id are kept for audit, never silently dropped.
    });
  }

  function setVisited(id, visited, date) {
    var patch = { visited: !!visited };
    if (date !== undefined && (!visited || date)) patch.date = date || '';
    return writeRecord(id, patch, visited ? 'check-in' : 'check-out');
  }
  function setDate(id, date) { return writeRecord(id, { date: date || '' }, 'set-date'); }
  function setWish(id, wish) { return writeRecord(id, { wish: !!wish }, wish ? 'wish-add' : 'wish-remove'); }

  function linkUnmatched(oldId, newId) {
    oldId = String(oldId); newId = String(newId);
    if (!state.unmatched[oldId]) return Promise.reject(new Error('unmatched record not found'));
    return mutate('link-unmatched', function (rs, us, ms) {
      var old = clone(state.unmatched[oldId]);
      var target = clone(state.records[newId] || { id: newId, visited: false, wish: false, date: '', updatedAt: now() });
      if (!target.date && old.date) target.date = old.date;
      if (old.visited) target.visited = true;
      if (target.visited) target.wish = false;
      target.updatedAt = now();
      rs.put(target);
      state.records[newId] = target;
      ms.put({ oldId: oldId, newId: newId, at: now(), reason: 'manual-link' });
      state.idMap[oldId] = { oldId: oldId, newId: newId };
      old.linked = newId;
      old.reason = old.reason || 'manual-link';
      us.put(old);
      state.unmatched[oldId] = old;
    });
  }

  // ---------- snapshots / restore ----------
  function snapshots() {
    return openDB().then(function (d) {
      var tx = d.transaction(['snapshots'], 'readonly');
      return all(tx.objectStore('snapshots'));
    }).then(function (list) {
      return list.sort(function (a, b) { return (b.seq || 0) - (a.seq || 0); }).map(function (s) {
        return { seq: s.seq, ts: s.ts, day: s.day, reason: s.reason, count: Object.keys((s.payload || {}).records || {}).length };
      });
    });
  }
  function snapshot(seq) {
    return openDB().then(function (d) {
      var tx = d.transaction(['snapshots'], 'readonly');
      return reqPromise(tx.objectStore('snapshots').get(Number(seq)));
    });
  }
  // Restoring ALWAYS backs up current data first, in the same transaction.
  function restore(seq) {
    return snapshot(seq).then(function (snap) {
      if (!snap || !snap.payload) return Promise.reject(new Error('snapshot not found'));
      return openDB().then(function (d) {
        var tx = d.transaction(['records', 'unmatched', 'idMap', 'snapshots', 'meta'], 'readwrite');
        var rs = tx.objectStore('records'), us = tx.objectStore('unmatched'), ms = tx.objectStore('idMap'),
            ss = tx.objectStore('snapshots'), mt = tx.objectStore('meta');
        return withCurrent(tx, function () {
          ss.add({ ts: now(), day: localDate(), reason: 'pre-restore', payload: snapshotPayload() });
          rs.clear(); us.clear(); ms.clear();
          var payload = snap.payload;
          Object.keys(payload.records || {}).forEach(function (k) { rs.put(payload.records[k]); });
          Object.keys(payload.unmatched || {}).forEach(function (k) { us.put(payload.unmatched[k]); });
          Object.keys(payload.idMap || {}).forEach(function (k) { ms.put(payload.idMap[k]); });
          var ver = (state.meta.version || 0) + 1;
          mt.put({ key: 'schema', value: DB_VERSION, version: ver });
          mt.put({ key: 'lastModified', value: now(), version: ver });
          return ver;
        }).then(function (ver) {
          state.meta.version = ver;
          return loadState().then(function () {
            notify({ kind: 'restore', seq: seq });
            return { restored: true, seq: seq };
          });
        });
      });
    });
  }

  // ---------- canonical ID aliases ----------
  // Runs after legacy migration and after backup import, before reconcile().
  // Both old IDs' visit dates and notes survive; conflicting dates are recorded
  // on the canonical record and kept intact on the linked audit entry instead of
  // overwriting either value.
  function applyAliases() {
    function pending() {
      return Object.keys(CANONICAL_ALIASES).filter(function (oldId) {
        var newId = CANONICAL_ALIASES[oldId];
        var rec = state.records[oldId];
        var un = state.unmatched[oldId];
        return !!rec || !!(un && un.linked !== newId);
      });
    }
    var ids = pending();
    if (!ids.length) return Promise.resolve({ merged: 0 });
    return loadState().then(function () {
      ids = pending();
      if (!ids.length) return { merged: 0 };
      return mutate('merge-alias-ids', function (rs, us, ms) {
        ids.forEach(function (oldId) {
          var newId = CANONICAL_ALIASES[oldId];
          var old = clone(state.records[oldId] || state.unmatched[oldId] || {});
          var target = clone(state.records[newId] || { id: newId, visited: false, wish: false, date: '', updatedAt: now() });
          var conflict = !!(old.date && target.date && old.date !== target.date);
          if (!target.date && old.date) target.date = old.date;
          if (old.visited) target.visited = true;
          if (old.wish && !target.visited && !target.wish) target.wish = true;
          if (old.note && !target.note) target.note = old.note;
          var from = (target.mergedFrom || []).concat((old.mergedFrom || []));
          from.push({ id: oldId, date: old.date || '', visited: !!old.visited,
                      wish: !!old.wish, note: old.note || '', conflict: conflict });
          target.mergedFrom = from;
          target.updatedAt = now();
          rs.put(target);
          state.records[newId] = target;
          // Preserve the retired ID's original data as a linked audit record.
          old.linked = newId;
          old.reason = 'alias-merged';
          us.put(old);
          state.unmatched[oldId] = old;
          rs.delete(oldId);
          delete state.records[oldId];
          ms.put({ oldId: oldId, newId: newId, at: now(), reason: 'canonical-alias' });
          state.idMap[oldId] = { oldId: oldId, newId: newId };
        });
      }).then(function () { return { merged: ids.length }; });
    });
  }

  // ---------- backup / import ----------
  function exportBackup() {
    return {
      format: BACKUP_FORMAT,
      version: BACKUP_VERSION,
      exportedAt: localDate(),
      ids: 'stable-place-id',
      records: clone(state.records),
      unmatched: clone(state.unmatched),
      idMap: clone(state.idMap),
      meta: { version: state.meta.version || 0 }
    };
  }
  function validateBackup(obj) {
    if (!obj || typeof obj !== 'object') return { ok: false, error: 'not an object' };
    if (obj.format !== BACKUP_FORMAT) return { ok: false, error: 'unknown format' };
    if (obj.version !== BACKUP_VERSION) return { ok: false, error: 'unsupported version' };
    if (!obj.records || typeof obj.records !== 'object' || Array.isArray(obj.records)) return { ok: false, error: 'missing records' };
    var bad = [];
    Object.keys(obj.records).forEach(function (id) {
      var r = obj.records[id];
      if (!r || typeof r !== 'object' || String(r.id || id) !== String(id) || !validDate(r.date || '')) bad.push(id);
    });
    if (bad.length) return { ok: false, error: 'invalid record: ' + bad.slice(0, 3).join(', ') };
    return { ok: true };
  }
  // Detect conflicts: same place id with a different visit date.
  // Conflicts are NEVER resolved automatically; the caller supplies resolutions.
  function inspectImport(obj) {
    var v = validateBackup(obj);
    if (!v.ok) return Promise.resolve({ ok: false, error: v.error });
    var added = [], duplicate = [], conflicts = [], unmatchable = [];
    Object.keys(obj.records).forEach(function (id) {
      var r = obj.records[id], cur = state.records[id];
      if (!cur) { added.push(id); return; }
      var a = cur.date || '', b = r.date || '';
      if (a !== b || !!cur.visited !== !!r.visited || !!cur.wish !== !!r.wish) conflicts.push({ id: id, current: a, incoming: b, currentVisited: !!cur.visited, incomingVisited: !!r.visited });
      else duplicate.push(id);
    });
    Object.keys(obj.unmatched || {}).forEach(function (id) { unmatchable.push(id); });
    return Promise.resolve({ ok: true, revision: state.meta.version || 0, added: added, duplicate: duplicate, conflicts: conflicts, unmatchable: unmatchable });
  }
  // resolutions: { [id]: 'keep' | 'incoming' | 'clear' | 'skip' } for each conflict.
  function importBackup(obj, resolutions, revision) {
    if (revision === undefined) revision = state.meta.version || 0;
    resolutions = resolutions || {};
    return inspectImport(obj).then(function (ins) {
      if (!ins.ok) return Promise.reject(new Error(ins.error));
      var unresolved = ins.conflicts.filter(function (c) { return !resolutions[c.id]; });
      if (unresolved.length) return Promise.reject(new Error('unresolved import conflicts: ' + unresolved.map(function (c) { return c.id; }).join(', ')));
      var plan = [];
      ins.added.forEach(function (id) { plan.push({ id: id, r: obj.records[id] }); });
      ins.conflicts.forEach(function (c) {
        var how = resolutions[c.id], cur = state.records[c.id], inc = obj.records[c.id];
        if (how === 'skip') return;
        if (how === 'keep') return;
        if (how === 'incoming') { plan.push({ id: c.id, r: inc }); return; }
        if (how === 'clear') plan.push({ id: c.id, r: Object.assign({}, cur, { date: '' }) });
      });
      return mutate('import', function (rs, us, ms) {
        // A conflict decision is only valid for the version the user saw.
        if (revision !== (state.meta.version || 0)) {
          throw new Error(document.documentElement.lang.startsWith('en') ?
            'Records changed. Review the backup again.' : '足迹已变化，请重新核对备份后导入。');
        }
        plan.forEach(function (p) {
          var r = clone(p.r); r.id = p.id; r.updatedAt = now(); r.source = r.source || 'import';
          if (r.visited) r.wish = false;
          rs.put(r);
          state.records[p.id] = r;
        });
        Object.keys(obj.unmatched || {}).forEach(function (id) {
          var u = clone(obj.unmatched[id]); u.id = id;
          if (state.unmatched[id]) u.reason = state.unmatched[id].reason || u.reason;
          us.put(u); state.unmatched[id] = u;
        });
        Object.keys(obj.idMap || {}).forEach(function (oldId) {
          var m = clone(obj.idMap[oldId]); m.oldId = oldId;
          ms.put(m); state.idMap[oldId] = m;
        });
      }).then(function () {
        return {
          added: ins.added.length, duplicate: ins.duplicate.length,
          conflicts: ins.conflicts.length, unmatchable: ins.unmatchable.length,
          applied: plan.length
        };
      });
    }).then(function (result) {
      return applyAliases().then(function () { return result; });
    });
  }

  // ---------- statistics ----------
  // `catalogue` is the current unique valid place list; country comes from the
  // database's unified `country` field, never from a translated display name.
  function stats(catalogue) {
    var list = catalogue || places || [];
    var byId = {}, byCountry = {};
    list.forEach(function (p) {
      var id = String(p.id), c = p.country || p.countryCode || '';
      byId[id] = p;
      if (!byCountry[c]) byCountry[c] = [];
      byCountry[c].push(id);
    });
    var valid = Object.keys(state.records).filter(function (id) { return byId[id] && state.records[id].visited; });
    var visitedSet = {}; valid.forEach(function (id) { visitedSet[id] = true; });
    var wishCount = Object.keys(state.records).filter(function (id) { return byId[id] && state.records[id].wish && !state.records[id].visited; }).length;
    var countries = {}, byYear = {}, undated = 0;
    valid.forEach(function (id) {
      var p = byId[id], d = state.records[id].date || '';
      if (p.country || p.countryCode) countries[p.country || p.countryCode] = true;
      if (!d) { undated++; return; }
      var y = d.slice(0, 4);
      byYear[y] = (byYear[y] || 0) + 1;
    });
    var countryProgress = Object.keys(byCountry).map(function (c) {
      var ids = byCountry[c];
      var n = ids.filter(function (id) { return visitedSet[id]; }).length;
      return { country: c, total: ids.length, visited: n, pct: ids.length ? Math.round(n / ids.length * 100) : 0 };
    }).sort(function (a, b) { return b.visited - a.visited || a.country.localeCompare(b.country); });
    return {
      total: list.length,
      visited: valid.length,
      undated: undated,
      countries: Object.keys(countries).length,
      wishes: wishCount,
      globalPct: list.length ? Math.round(valid.length / list.length * 100) : 0,
      byYear: byYear,
      countryProgress: countryProgress,
      unmatched: Object.keys(state.unmatched).length
    };
  }

  // ---------- cross-tab sync ----------
  function setupSync() {
    if (typeof BroadcastChannel !== 'undefined') {
      try {
        channel = new BroadcastChannel(CHANNEL);
        channel.onmessage = function (e) {
          var d = e.data || {};
          if (d.echo && d.echo === selfEcho) return;
          loadState().then(function () { emit({ type: 'change', local: false, detail: d.detail || {} }); });
        };
      } catch (e) { channel = null; }
    }
    window.addEventListener('focus', function () {
      loadState().then(function () { emit({ type: 'refresh', local: false }); });
    });
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) loadState().then(function () { emit({ type: 'refresh', local: false }); });
    });
    // A non-user-data notification key is used only as fallback signalling.
    window.addEventListener('storage', function (e) {
      if (e.key === 'prison-journey-signal') loadState().then(function () { emit({ type: 'change', local: false }); });
    });
  }

  // ---------- init ----------
  function ready() {
    return openDB()
      .then(function () { return migrateLegacy(); })
      .then(function () { return loadState(); })
      .then(function () { return applyAliases(); })
      .then(function () { return persist(); })
      .then(function () { return reconcile(); })
      .then(function () { return clone(state); });
  }
  function persist() {
    if (!navigator.storage || !navigator.storage.persist) return Promise.resolve(false);
    return navigator.storage.persist().catch(function () { return false; });
  }
  function persisted() {
    if (!navigator.storage || !navigator.storage.persisted) return Promise.resolve(false);
    return navigator.storage.persisted().catch(function () { return false; });
  }

  var api = {
    ready: ready,
    getState: function () { return clone(state); },
    setPlaces: function (list) { places = list || []; return reconcile(); },
    getPlaces: function () { return places ? clone(places) : null; },
    refresh: function () { return loadState(); },
    setVisited: setVisited, setDate: setDate, setWish: setWish,
    linkUnmatched: linkUnmatched, applyAliases: applyAliases,
    snapshots: snapshots, snapshot: snapshot, restore: restore,
    exportBackup: exportBackup, validateBackup: validateBackup,
    inspectImport: inspectImport, importBackup: importBackup,
    stats: stats,
    persist: persist, persisted: persisted,
    localDate: localDate,
    migrationStatus: function () {
      return { done: !!(state.meta.migration && state.meta.migration.done), backedUp: !!(state.meta.legacyBackup) };
    },
    on: function (fn) { if (listeners.indexOf(fn) < 0) listeners.push(fn); },
    off: function (fn) { var i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); }
  };

  window.PrisonJourney = api;
  setupSync();
})();
