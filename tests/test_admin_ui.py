"""Browser regression tests for the admin UI upload/save flow (mocked GitHub API).

Run from the repository root:  python tests/test_admin_ui.py
The GitHub API is simulated in memory: no token, no repo writes, no network calls.
"""
import base64
import hashlib
import io
import json
import os
import time
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
RAW = 'https://raw.githubusercontent.com/edgewander/prison-museum-map/main/'
REPO_PATH = '/repos/edgewander/prison-museum-map'


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, *args):
        pass


def make_jpeg(width, height, noisy=False):
    """Return JPEG bytes; noisy large photos exceed the small-photo size range."""
    img = Image.new('RGB', (width, height))
    if noisy:
        import random
        rnd = random.Random(7)
        px = bytearray(width * height * 3)
        for i in range(0, len(px), 3):
            px[i] = rnd.randrange(256)
            px[i + 1] = rnd.randrange(256)
            px[i + 2] = rnd.randrange(256)
        img = Image.frombytes('RGB', (width, height), bytes(px))
    else:
        for y in range(height):
            for x in range(0, width, 16):
                img.putpixel((x, y), (x % 255, y % 255, 120))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=95)
    return buf.getvalue()


def load_catalogue():
    cat = json.loads((ROOT / 'data/cms-catalogue.json').read_text(encoding='utf-8'))
    ids = {292, 1}
    cat['entries'] = [e for e in cat['entries'] if e['id'] in ids]
    assert len(cat['entries']) == 2
    cat['generatedAt'] = '2026-12-27T00:00:00Z'
    return cat


class MockGitHub:
    def __init__(self, catalogue):
        self.catalogue = catalogue
        self.inbox = {}
        self.failed = {}
        self.uploads = {}
        self.requests = []
        self.payloads = []
        self.upload_fail = None
        self.reject = None
        self.upload_bytes = []

    def apply_inbox(self, name, payload):
        self.inbox[name] = payload
        if self.reject:
            failed_name = name.replace('cms/inbox/', 'cms/failed/')
            self.failed[failed_name] = payload
            self.failed[failed_name + '.error.txt'] = 'CMS_ERROR: ' + self.reject
            del self.inbox[name]
            return
        for op in payload.get('ops', []):
            if op.get('op') != 'update':
                continue
            entry = next(e for e in self.catalogue['entries'] if e['id'] == op['id'])
            zh = op.get('zh') or {}
            image = zh.get('image')
            if image and image.startswith(RAW):
                fname = image[len(RAW):]
                if fname not in self.uploads:
                    failed_name = name.replace('cms/inbox/', 'cms/failed/')
                    self.failed[failed_name] = payload
                    self.failed[failed_name + '.error.txt'] = 'CMS_ERROR: 图片文件尚未上传：' + fname
                    del self.inbox[name]
                    return
            entry['zh'].update(zh)
            entry['en'].update(op.get('en') or {})
            entry['enrich'].update(op.get('enrich') or {})
        del self.inbox[name]
        self.catalogue['generatedAt'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    def handle(self, route):
        req = route.request
        method = req.method
        path = urllib.parse.urlparse(req.url).path
        self.requests.append((method, path))
        if path == '/user' and method == 'GET':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'login': 'tester'}))
        if path == REPO_PATH and method == 'GET':
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'permissions': {'push': True}}))
        if path.startswith(REPO_PATH + '/actions/'):
            # Simulate a token without Actions: read scope (admin falls back to queue polling).
            return route.fulfill(status=403, content_type='application/json', body=json.dumps({'message': 'Actions read disabled'}))
        if not path.startswith(REPO_PATH + '/contents/'):
            return route.fulfill(status=404, content_type='application/json', body='{}')
        rel = urllib.parse.unquote(path[len(REPO_PATH + '/contents/'):])
        if method == 'GET':
            data = self.failed.get(rel) or self.inbox.get(rel)
            if data is None:
                return route.fulfill(status=404, content_type='application/json', body=json.dumps({'message': 'Not Found'}))
            return route.fulfill(status=200, content_type='application/json',
                                 body=json.dumps({'content': base64.b64encode(
                                     (json.dumps(data, ensure_ascii=False) if isinstance(data, dict) else data).encode('utf-8')
                                 ).decode()}))
        if method == 'PUT':
            body = json.loads(req.post_data or '{}')
            if rel.startswith('cms/inbox/'):
                payload = json.loads(base64.b64decode(body['content']).decode('utf-8'))
                self.payloads.append((rel, payload))
                self.apply_inbox(rel, payload)
                return route.fulfill(status=201, content_type='application/json',
                                     body=json.dumps({'commit': {'sha': hashlib.sha1(rel.encode()).hexdigest()}}))
            if self.upload_fail:
                return route.fulfill(status=403, content_type='application/json',
                                     body=json.dumps({'message': self.upload_fail}))
            raw = base64.b64decode(body['content'])
            self.upload_bytes.append((rel, len(raw)))
            self.uploads[rel] = raw
            return route.fulfill(status=201, content_type='application/json',
                                 body=json.dumps({'content': {'sha': hashlib.sha1(raw).hexdigest()}}))
        if method == 'DELETE':
            self.uploads.pop(rel, None)
            return route.fulfill(status=200, content_type='application/json', body='{}')
        return route.fulfill(status=405, content_type='application/json', body='{}')


def open_editor(page, entry_id=292):
    page.locator('#q').fill(str(entry_id))
    page.locator('#list .row').first.click()
    page.locator('#ed-body').wait_for()


def set_file(page, spec):
    page.locator('#ed-file').set_input_files(spec)


def save(page):
    page.locator('#ed-save').click()
    page.wait_for_function("()=>!document.querySelector('#ed-save').disabled", timeout=30000)


def wait_status(page, kind, needle):
    page.wait_for_function("""([kind, needle]) => {
        const ed = document.querySelector('#ed-status');
        const el = (ed && !ed.hidden) ? ed : document.querySelector('#banner');
        return el && !el.hidden && el.classList.contains(kind) && el.textContent.includes(needle);
    }""", arg=[kind, needle], timeout=30000)


def run_all():
    server = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    small = make_jpeg(1200, 900)
    large = make_jpeg(4032, 3024, noisy=True)  # ~15 MB phone original
    print(f'fixtures: small={len(small)//1024}KB large={len(large)//1024}KB', flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        results = []

        def scenario(name, fn, viewport=None):
            gh = MockGitHub(load_catalogue())
            page = browser.new_page(viewport=viewport or {'width': 1280, 'height': 900},
                                    is_mobile=bool(viewport), has_touch=bool(viewport))
            page.add_init_script("sessionStorage.setItem('cms_token','test-token')")
            page.route('https://api.github.com/**', gh.handle)
            page.route('**/data/cms-catalogue.json*', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(gh.catalogue, ensure_ascii=False)))
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            try:
                page.goto(base + '/admin/', wait_until='domcontentloaded')
                page.locator('#list .row').first.wait_for(timeout=15000)
                fn(page, gh)
                assert not errors, errors
                results.append(name)
                print('PASS', name, flush=True)
            finally:
                page.close()

        # 1. Exact reproduction: loose date + text + photo in one save
        def repro(page, gh):
            open_editor(page)
            page.locator('[data-bind="zh.desc"]').fill('奥斯曼时期的监禁建筑，作者自摄。')
            page.locator('[data-bind="enrich.checked"]').fill('2026-9-29')
            set_file(page, {'name': 'normal.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            save(page)
            wait_status(page, 'ok', '已更新上线')
            assert page.locator('#editor').is_hidden()
            assert page.locator('#banner').get_attribute('class').endswith('ok')
            inbox = [p for m, p in gh.requests if m == 'PUT' and p.startswith(REPO_PATH + '/contents/cms/inbox/')]
            assert len(inbox) == 1
            # applied -> read from uploaded photo / catalogue
            entry = next(e for e in gh.catalogue['entries'] if e['id'] == 292)
            assert entry['enrich']['checked'] == '2026-09-29', (entry['enrich'], gh.payloads)
            assert entry['zh']['image'].startswith(RAW + 'cms-292-')
            assert entry['zh']['desc'] == '奥斯曼时期的监禁建筑，作者自摄。'
            assert len(gh.uploads) == 1
            assert gh.upload_bytes[0][1] <= 1.5 * 1024 * 1024
            # reopen reads saved data, dirty flag cleared
            open_editor(page)
            assert page.locator('#ed-dirty').inner_text() == '没有修改'
            assert page.locator('[data-bind="enrich.checked"]').input_value() == '2026-09-29'
            assert page.locator('[data-bind="zh.desc"]').input_value() == '奥斯曼时期的监禁建筑，作者自摄。'
        scenario('issue reproduction: loose date + new photo + text save and reopen', repro)

        # 2. Large phone photo: progressive compression, replacement, text-only save
        def large_and_replace(page, gh):
            open_editor(page)
            set_file(page, {'name': 'phone.jpg', 'mimeType': 'image/jpeg', 'buffer': large})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')", timeout=30000)
            state = page.locator('#ed-upload-state').inner_text()
            assert 'KB' in state and '待上传' in state
            save(page)
            wait_status(page, 'ok', '已更新上线')
            first = next(e for e in gh.catalogue['entries'] if e['id'] == 292)['zh']['image']
            assert first.startswith(RAW + 'cms-292-')
            assert gh.upload_bytes[0][1] <= 1.5 * 1024 * 1024, gh.upload_bytes
            # replace with a small photo + edit text at the same time
            open_editor(page)
            page.locator('[data-bind="zh.imageCredit"]').fill('作者自摄')
            set_file(page, {'name': 'replacement.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            save(page)
            wait_status(page, 'ok', '已更新上线')
            entry = next(e for e in gh.catalogue['entries'] if e['id'] == 292)
            assert entry['zh']['image'] != first and entry['zh']['image'].startswith(RAW + 'cms-292-')
            assert entry['zh']['imageCredit'] == '作者自摄'
            assert len(gh.uploads) == 2
            # text-only save must not upload another photo
            open_editor(page)
            page.locator('[data-bind="zh.ticket"]').fill('免费参观')
            save(page)
            wait_status(page, 'ok', '已更新上线')
            assert len(gh.uploads) == 2
            assert next(e for e in gh.catalogue['entries'] if e['id'] == 292)['zh']['ticket'] == '免费参观'
        scenario('large phone photo, replacement + text, then text-only', large_and_replace)

        # 3. Upload API failure: concrete reason, button restored, draft kept, retry ok
        def upload_failure(page, gh):
            gh.upload_fail = 'Resource not accessible by integration'
            open_editor(page)
            page.locator('[data-bind="zh.desc"]').fill('上传失败后仍保留这段简介')
            set_file(page, {'name': 'normal.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            save(page)
            wait_status(page, 'err', '没有写入权限')
            assert page.locator('#editor').is_visible()
            assert not page.locator('#ed-save').is_disabled()
            assert page.locator('#ed-save').inner_text() == '保存'
            assert page.locator('#ed-dirty').inner_text() == '有未保存的修改'
            assert page.locator('[data-bind="zh.desc"]').input_value() == '上传失败后仍保留这段简介'
            assert '待上传：' in page.locator('#ed-upload-state').inner_text()
            # retry succeeds
            gh.upload_fail = None
            save(page)
            wait_status(page, 'ok', '已更新上线')
            entry = next(e for e in gh.catalogue['entries'] if e['id'] == 292)
            assert entry['zh']['desc'] == '上传失败后仍保留这段简介' and entry['zh']['image'].startswith(RAW + 'cms-292-')
        scenario('upload failure keeps draft and allows retry', upload_failure)

        # 4. Rejected change request: visible error inside editor, no orphan photo, retry ok
        def rejected(page, gh):
            gh.reject = 'checked 需要 YYYY-MM-DD 格式，收到 2026-9-29'
            open_editor(page)
            page.locator('[data-bind="zh.desc"]').fill('被拒绝后保留的内容')
            set_file(page, {'name': 'normal.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            save(page)
            wait_status(page, 'err', 'checked 需要 YYYY-MM-DD 格式')
            assert page.locator('#ed-status a').count() == 1, 'failure log link must be visible'
            assert page.locator('#editor').is_visible()
            assert not page.locator('#ed-save').is_disabled()
            assert page.locator('[data-bind="zh.desc"]').input_value() == '被拒绝后保留的内容'
            assert '待上传：' in page.locator('#ed-upload-state').inner_text()
            assert len(gh.uploads) == 0, 'orphan upload must be removed on rejection'
            assert page.evaluate("()=>!document.documentElement.classList.contains('x')")
            # close prompt still warns about unsaved edits
            page.once('dialog', lambda d: d.dismiss())
            page.locator('#ed-close').click()
            assert page.locator('#editor').is_visible()
            gh.reject = None
            save(page)
            wait_status(page, 'ok', '已更新上线')
            assert next(e for e in gh.catalogue['entries'] if e['id'] == 292)['zh']['desc'] == '被拒绝后保留的内容'
        scenario('rejected request shows reason, preserves draft, removes orphan photo, retry ok', rejected)

        # 5. Invalid date blocked before any upload or commit
        def invalid_date(page, gh):
            open_editor(page)
            page.locator('[data-bind="enrich.checked"]').fill('2026-02-30')
            set_file(page, {'name': 'normal.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            save(page)
            wait_status(page, 'err', '核对日期')
            assert not gh.uploads and not any(m == 'PUT' and '/cms/inbox/' in p for m, p in gh.requests)
            assert not page.locator('#ed-save').is_disabled()
            assert '待上传：' in page.locator('#ed-upload-state').inner_text()
        scenario('invalid date blocked before upload/commit', invalid_date)

        # 6. Mobile viewport: status bar visible while scrolling, image + text save works
        def mobile(page, gh):
            open_editor(page)
            page.locator('[data-bind="zh.desc"]').fill('手机端编辑的简介')
            page.locator('[data-bind="enrich.checked"]').fill('2026-9-29')
            set_file(page, {'name': 'normal.jpg', 'mimeType': 'image/jpeg', 'buffer': small})
            page.wait_for_function("()=>document.querySelector('#ed-upload-state').textContent.includes('待上传：')")
            page.locator('#ed-body').evaluate('el => el.scrollTop = el.scrollHeight')
            assert page.locator('#ed-status').is_hidden()
            save(page)
            wait_status(page, 'ok', '已更新上线')
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            entry = next(e for e in gh.catalogue['entries'] if e['id'] == 292)
            assert entry['zh']['desc'] == '手机端编辑的简介' and entry['enrich']['checked'] == '2026-09-29'
        scenario('mobile viewport: visible status and photo+text save', mobile, viewport={'width': 390, 'height': 844})

        browser.close()
    server.shutdown()
    print(f'Admin UI tests: {len(results)} scenarios passed', flush=True)


if __name__ == '__main__':
    run_all()
