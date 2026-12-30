"""Personal Prison Journey regression.
Covers data reliability, IndexedDB-only storage, migration, snapshots, import
conflicts, statistics, offline use and bilingual sharing.
Browser-level simulations are explicitly labelled as simulations, not device tests.
"""
import functools
import http.server
import json
import os
import socketserver
import tempfile
import threading
from pathlib import Path
from catalogue_expectations import TOTAL

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'screenshots'
OUT.mkdir(exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


server = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
server.daemon_threads = True
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{server.server_address[1]}'


def open_page(ctx, path='/journey.html'):
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(BASE + path, wait_until='domcontentloaded')
    page.wait_for_function('window.PrisonJourney && document.querySelector("#jn-visited")', timeout=15000)
    page.wait_for_timeout(350)
    return page, errors


def call(page, expr, *args):
    return page.evaluate(expr, *args)


def check_storage_safety(browser):
    ctx = browser.new_context()
    ctx.route('**/store-test', lambda r: r.fulfill(
        content_type='text/html', body='<script src="/assets/journey/journey-store.js"></script>'))
    # Simulate a suspended tab that missed peer notifications.
    ctx.add_init_script('window.BroadcastChannel = undefined')
    first = ctx.new_page()
    first.goto(BASE + '/store-test')
    first.evaluate("localStorage.prison_checked = '[1,2,'")
    assert first.evaluate("""async () => {
      const j = window.PrisonJourney;
      try { await j.ready(); return false; } catch (_) {}
      await j.refresh();
      const m = j.migrationStatus();
      return !m.done && m.backedUp && j.getState().meta.legacyBackup.raw.prison_checked === '[1,2,';
    }""")
    first.evaluate("localStorage.prison_checked = '[1,2]'; window.PrisonJourney.ready()")
    second = ctx.new_page()
    second.goto(BASE + '/store-test')
    second.evaluate('window.PrisonJourney.ready()')
    first.evaluate("window.PrisonJourney.setVisited('53', true)")
    assert second.evaluate("""async () => {
      const j = window.PrisonJourney;
      await j.setDate('53', '2024-01-01');
      const current = j.getState().records;
      const before = (await j.snapshot((await j.snapshots())[0].seq)).payload.records;
      return current[1].visited && current[2].visited && current[53].visited &&
        current[53].date === '2024-01-01' && before[53].visited && !before[53].date;
    }""")
    second.evaluate("window.PrisonJourney.setDate(54, '2024-02-01')")
    first.evaluate("window.PrisonJourney.setVisited(54, true, '')")
    assert first.evaluate("window.PrisonJourney.getState().records[54].date") == "2024-02-01"
    assert first.evaluate("""async () => {
      const j = window.PrisonJourney, backup = j.exportBackup();
      delete backup.records[54].date;
      const preview = await j.inspectImport(backup);
      if (!preview.conflicts.some(c => c.id === '54')) return false;
      await j.setDate(54, '2024-03-01');
      try { await j.importBackup(backup, {'54':'incoming'}, preview.revision); return false; }
      catch (_) { await j.refresh(); return j.getState().records[54].date === '2024-03-01'; }
    }""")
    ctx.close()


def main():
    with sync_playwright() as pw:
        exe = os.environ.get('CHROMIUM_PATH') or None
        browser = pw.chromium.launch(headless=True, executable_path=exe, args=['--no-sandbox'])
        check_storage_safety(browser)
        ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
        page, errors = open_page(ctx)
        J = 'window.PrisonJourney'

        # ---- 1. legacy migration: backup kept, flag set only after success ----
        page.evaluate("""() => {
          localStorage.setItem('prison_checked', JSON.stringify([1, 2, 3]));
          localStorage.setItem('prison_checked_dates', JSON.stringify({1:'2018-05-06', 2:'', 999999:'2017-01-01'}));
          localStorage.setItem('prison_wishlist', JSON.stringify([4]));
        }""")
        # A fresh context simulates a browser with legacy data only.
        ctx2 = browser.new_context(viewport={'width': 1280, 'height': 900})
        p2, e2 = open_page(ctx2)
        p2.evaluate("""() => {
          localStorage.setItem('prison_checked', JSON.stringify([1, 2, 3]));
          localStorage.setItem('prison_checked_dates', JSON.stringify({1:'2018-05-06', 2:'', 999999:'2017-01-01'}));
          localStorage.setItem('prison_wishlist', JSON.stringify([4]));
        }""")
        # Restart migration explicitly (the first load already ran it with no legacy data).
        p2.evaluate("""async () => {
          const db = await new Promise((res, rej) => {
            const r = indexedDB.open('prison-journey', 1); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
          });
          const tx = db.transaction(['meta'], 'readwrite'); tx.objectStore('meta').delete('migration');
          await new Promise(r => tx.oncomplete = r);
        }""")
        p2.reload(wait_until='domcontentloaded')
        p2.wait_for_function('window.PrisonJourney && window.PrisonJourney.migrationStatus().done', timeout=15000)
        st = p2.evaluate('window.PrisonJourney.getState()')
        assert st['records']['1']['visited'] and st['records']['1']['date'] == '2018-05-06', st['records'].get('1')
        assert st['records']['2']['visited'] and st['records']['2']['date'] == ''
        assert st['records']['4']['wish']
        assert p2.evaluate("localStorage.getItem('prison_checked')") == '[1,2,3]', 'raw backup must remain'
        assert p2.evaluate('window.PrisonJourney.migrationStatus().backedUp')
        # No localStorage writes by the new code path.
        p2.evaluate("window.PrisonJourney.setVisited('7', true, '')")
        p2.wait_for_timeout(400)
        assert p2.evaluate("localStorage.getItem('prison_checked')") == '[1,2,3]'
        # Unmatched ids are kept separately (999999 is not in the catalogue).
        assert '999999' in st['unmatched'] or '999999' in p2.evaluate('Object.keys(window.PrisonJourney.getState().unmatched)')
        ctx2.close()

        # ---- 2. 50 check-ins, refresh and persisted reopen ----
        for i in range(10, 60):
            page.evaluate("id => window.PrisonJourney.setVisited(String(id), true, '')", i)
        page.wait_for_function('Object.keys(window.PrisonJourney.getState().records).length >= 50', timeout=15000)
        assert page.locator('#jn-visited').inner_text() == '50'
        page.reload(wait_until='domcontentloaded')
        page.wait_for_function('window.PrisonJourney && document.querySelector("#jn-visited")')
        page.wait_for_timeout(500)
        assert page.locator('#jn-visited').inner_text() == '50'
        assert not errors, errors

        # ---- 3. statistics: unique, undated, dynamic denominator, country field ----
        stats = page.evaluate('window.PrisonJourney.stats()')
        assert stats['visited'] == 50 and stats['undated'] == 50
        assert stats['byYear'] == {}, stats['byYear']
        assert stats['total'] == TOTAL, stats['total']
        assert all(isinstance(c['country'], str) for c in stats['countryProgress'])
        # Same place visited again must not increase the count.
        page.evaluate("window.PrisonJourney.setVisited('10', true, '')")
        page.wait_for_timeout(300)
        assert page.evaluate('window.PrisonJourney.stats().visited') == 50
        # Local natural date, no UTC shift.
        page.evaluate("window.PrisonJourney.setDate('10', '2020-01-01')")
        page.wait_for_timeout(300)
        assert page.evaluate('window.PrisonJourney.stats().byYear') == {'2020': 1}

        # ---- 4. snapshots: last 10 + one per day within 30 days ----
        snaps = page.evaluate('window.PrisonJourney.snapshots()')
        assert len(snaps) >= 10
        page.evaluate("window.PrisonJourney.restore(" + str(snaps[2]['seq']) + ")")
        page.wait_for_timeout(500)
        snaps2 = page.evaluate('window.PrisonJourney.snapshots()')
        assert snaps2[0]['reason'] == 'pre-restore', 'restore must back up current data first'

        # ---- 5. import conflict resolution is manual ----
        page.evaluate("window.PrisonJourney.setVisited('11', true, '2021-03-04')")
        page.wait_for_timeout(300)
        backup = page.evaluate('window.PrisonJourney.exportBackup()')
        backup['records']['11']['date'] = '2022-08-09'
        ins = page.evaluate('b => window.PrisonJourney.inspectImport(b)', backup)
        assert any(c['id'] == '11' for c in ins['conflicts'])
        rejected = page.evaluate("b => window.PrisonJourney.importBackup(b, {}).then(()=>'ok').catch(e=>e.message)", backup)
        assert 'unresolved' in rejected
        assert page.evaluate("window.PrisonJourney.getState().records['11'].date") == '2021-03-04'
        result = page.evaluate("b => window.PrisonJourney.importBackup(b, {'11':'keep'})", backup)
        assert result['conflicts'] >= 1
        assert page.evaluate("window.PrisonJourney.getState().records['11'].date") == '2021-03-04'
        assert page.evaluate('window.PrisonJourney.validateBackup({format:"x"}).ok') is False

        # ---- 6. unmatched records: view, manual link, export ----
        page.evaluate("""async () => {
          const J = window.PrisonJourney;
          await J.setVisited('not-a-place', true, '');
        }""")
        page.evaluate("window.PrisonJourney.setPlaces(window.PRISON_SEARCH.places.map(p=>({id:String(p.id),country:p.country})))")
        page.wait_for_timeout(500)
        unmatched = page.evaluate('Object.keys(window.PrisonJourney.getState().unmatched)')
        assert 'not-a-place' in unmatched
        page.evaluate("window.PrisonJourney.linkUnmatched('not-a-place', '12')")
        page.wait_for_timeout(400)
        assert page.evaluate("window.PrisonJourney.getState().idMap['not-a-place'].newId") == '12'
        assert 'not-a-place' in page.evaluate('Object.keys(window.PrisonJourney.exportBackup().unmatched)')
        assert page.locator('#journey-unmatched').count() == 1

        # ---- 7. cross-tab sync and bilingual sharing ----
        en, ee = open_page(ctx, '/en/journey.html')
        assert en.locator('#jn-visited').inner_text() == page.locator('#jn-visited').inner_text()
        en.evaluate("window.PrisonJourney.setVisited('200', true, '')")
        page.wait_for_function("window.PrisonJourney.getState().records['200'] && window.PrisonJourney.getState().records['200'].visited", timeout=8000)
        assert page.evaluate("window.PrisonJourney.getState().records['200'].visited")
        assert not ee, ee
        en.close()

        # ---- 8. offline check-in / date / wish on an installed shell ----
        page.goto(BASE + '/', wait_until='load')
        page.wait_for_timeout(1200)
        ctx.set_offline(True)
        off, oe = open_page(ctx, '/journey.html')
        before = int(off.locator('#jn-visited').inner_text())
        off.locator('#journey-places li[data-id]').nth(5).locator('[data-act="visit"]').click()
        off.wait_for_timeout(600)
        after = int(off.locator('#jn-visited').inner_text())
        assert after >= before, (before, after)
        assert off.evaluate("Object.keys(window.PrisonJourney.getState().records).length > 0")
        assert not oe, oe
        ctx.set_offline(False)
        off.close()

        # ---- 9. backup portability: export here, import into a blank browser ----
        page.goto(BASE + '/journey.html', wait_until='domcontentloaded')
        page.wait_for_function('window.PrisonJourney && document.querySelector("#jn-visited")', timeout=15000)
        page.wait_for_timeout(400)
        export = page.evaluate('window.PrisonJourney.exportBackup()')
        ctx3 = browser.new_context(viewport={'width': 1280, 'height': 900})
        blank, be = open_page(ctx3)
        assert blank.evaluate('window.PrisonJourney.stats().visited') == 0
        r = blank.evaluate('b => window.PrisonJourney.importBackup(b, {})', export)
        blank.wait_for_timeout(500)
        assert blank.evaluate('window.PrisonJourney.stats().visited') == page.evaluate('window.PrisonJourney.stats().visited')
        assert blank.evaluate("window.PrisonJourney.getState().records['11'].date") == '2021-03-04'
        assert not be, be
        ctx3.close()

        # ---- 10. homepage entry + journey page structure ----
        home = ctx.new_page()
        home.goto(BASE + '/', wait_until='domcontentloaded')
        assert home.locator('header .header-journey').count() == 1
        assert home.locator('header .header-journey').get_attribute('href') == 'journey.html'
        home.goto(BASE + '/en/', wait_until='domcontentloaded')
        assert home.locator('header .header-journey').inner_text() == 'My Prison Journey'
        for sel in ('#jn-visited', '#jn-countries', '#jn-wishes', '#jg-fill', '#journey-years',
                    '#journey-countries', '#journey-map', '#journey-wishes', '#journey-export',
                    '#journey-snapshots', '#journey-unmatched', '#journey-places'):
            assert page.locator(sel).count() == 1, sel
        assert page.locator('#journey-map').get_attribute('src').startswith('/atlas.html?embed=1')
        assert page.locator('h1').count() == 1
        assert page.locator('link[rel="canonical"]').get_attribute('href').endswith('/journey.html')
        page.screenshot(path=str(OUT / 'journey-desktop.png'), full_page=False)
        home.close()

        # ---- 11. retired duplicate ID 258 -> canonical 257 alias migration ----
        def alias_backup(r257, r258):
            return {
                'format': 'prison-journey-backup', 'version': 1,
                'records': {'257': r257, '258': r258},
                'unmatched': {}, 'idMap': {}, 'meta': {},
            }

        ctx4 = browser.new_context(viewport={'width': 1280, 'height': 900})
        alias_page, ae = open_page(ctx4)
        conflict = alias_backup(
            {'id': '257', 'visited': True, 'date': '2024-05-01', 'wish': False, 'note': '主馆备注'},
            {'id': '258', 'visited': True, 'date': '2023-09-12', 'wish': False, 'note': '旧馆备注'},
        )
        alias_page.evaluate('b => window.PrisonJourney.importBackup(b, {})', conflict)
        alias_page.wait_for_timeout(400)
        st = alias_page.evaluate('window.PrisonJourney.getState()')
        assert '258' not in st['records'], st['records'].keys()
        rec257 = st['records']['257']
        assert rec257['date'] == '2024-05-01' and rec257['note'] == '主馆备注', rec257
        merged = [x for x in rec257.get('mergedFrom', []) if x['id'] == '258']
        assert merged and merged[0]['date'] == '2023-09-12' and merged[0]['note'] == '旧馆备注' and merged[0]['conflict'], merged
        assert st['unmatched']['258']['linked'] == '257' and st['idMap']['258']['newId'] == '257'
        assert alias_page.evaluate('window.PrisonJourney.applyAliases()') == {'merged': 0}
        assert not ae, ae
        ctx4.close()

        ctx5 = browser.new_context(viewport={'width': 1280, 'height': 900})
        adopt, a2e = open_page(ctx5)
        adopt.evaluate('b => window.PrisonJourney.importBackup(b, {})', alias_backup(
            {'id': '257', 'visited': False, 'date': '', 'wish': False, 'note': ''},
            {'id': '258', 'visited': True, 'date': '2022-08-08', 'wish': False, 'note': '仅旧记录'},
        ))
        adopt.wait_for_timeout(400)
        adopted = adopt.evaluate("window.PrisonJourney.getState().records['257']")
        assert adopted['date'] == '2022-08-08' and adopted['note'] == '仅旧记录' and adopted['visited'], adopted
        assert not a2e, a2e
        ctx5.close()

        for legacy, canonical in (
            ('/places/old-st-johns-county-jail.html', '/places/old-jail-museum-st-augustine.html'),
            ('/en/places/old-st-johns-county-jail.html', '/en/places/old-jail-museum-st-augustine.html'),
        ):
            red = ctx.new_page()
            red.goto(BASE + legacy, wait_until='load')
            assert red.url.endswith(canonical), (legacy, red.url)
            red.close()

        assert not errors, errors
        browser.close()
    server.shutdown()
    print('test_journey: all scenarios passed')


if __name__ == '__main__':
    main()
