"""Article CMS browser regression, with a mocked GitHub API (never writes live data)."""
import base64
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
            for width in (1440,390):
                context = browser.new_context(viewport={'width':width,'height':900})
                context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                page = context.new_page()
                errors = []
                page.on('pageerror',lambda e: errors.append(str(e)))
                page.goto(base+'/admin/?preview=1')
                page.locator('[data-tab=articles]').click()
                assert page.locator('#tab-articles').is_visible()
                assert page.locator('#tab-list').is_hidden()
                page.locator('#article-select').select_option('routes/japan-prison-travel/index.html')
                page.locator('#article-load').click()
                page.locator('#article-blocks .article-edit-block').first.wait_for()
                assert page.locator('#article-blocks .article-edit-block').count()>30
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('#article-search').fill('透过监狱看日本')
                visible=page.locator('#article-blocks .article-edit-block:visible')
                assert visible.count()>=1
                visible.first.locator('input,textarea').first.fill('测试标题 <script>安全</script>')
                assert page.locator('#article-save').is_disabled()  # local preview cannot write
                page.locator('#article-preview').click()
                assert page.locator('#article-review').is_visible()
                assert '<script>安全</script>' in page.locator('#article-diff').inner_text()
                page.locator('#article-close-review').click()
                page.on('dialog',lambda dialog:dialog.accept())
                page.locator('#article-language').select_option('en')
                page.locator('#article-load').click()
                page.wait_for_function("document.getElementById('article-status').textContent.includes('English')")
                assert page.locator('#article-blocks').inner_text().find('文章标题')>=0
                assert not errors, errors
                context.close()
            # Verify every actual supported article is parsed; no-op must be byte-identical.
            page=browser.new_page()
            page.goto(base+'/admin/?preview=1')
            paths = [ROOT/'routes.html',ROOT/'en/routes.html',ROOT/'merch/santa-fu/index.html',ROOT/'en/merch/santa-fu/index.html']
            for slug in ['netherlands-prison-travel','japan-prison-travel','canada-prison-travel','germany-prison-travel','italy-15-days','usa-prison-travel','russia-prison-travel','france-15-days','uk-15-days','australia-15-days']:
                paths.extend([ROOT/'routes'/slug/'index.html',ROOT/'en/routes'/slug/'index.html'])
            for p in paths:
                source=p.read_text(encoding='utf-8')
                out=page.evaluate("""source=>{const E=window.ArticleEditor, b=E.blocks(source);
                  const h=b.find(x=>x.kind==='h1'); const before=E.apply(source,b);
                  h.parts.find(p=>p.text).value='<script>测试</script>';
                  const after=E.apply(source,b);return {count:b.length,identical:before===source,escaped:after.includes('&lt;script&gt;测试&lt;/script&gt;'),unchanged:after.slice(0,h.start)===source.slice(0,h.start)&&after.endsWith(source.slice(h.end))};}""",source)
                assert out['count']>5 and out['identical'] and out['escaped'] and out['unchanged'],(p,out)
            assert page.evaluate('''() => {
              const E=window.ArticleEditor, html='<main><h1>Title</h1><p>A <a href="/original">link</a> B</p><p>remove me</p><img src="/old.jpg" alt="old"></main>';
              const b=E.blocks(html); b[1].parts.find(p=>p.text).value='Edited '; b[2].remove=true;
              b[2].add='New paragraph'; b[3].nextSrc='/new.jpg'; b[3].nextAlt='new';
              const changed=E.apply(html,b);
              b[3].nextSrc='javascript:alert(1)';
              let rejected=false;try{E.apply(html,b)}catch{rejected=true}
              return changed.includes('Edited <a href="/original">link</a> B') && !changed.includes('remove me') &&
                changed.includes('<p>New paragraph</p>') && changed.includes('src="/new.jpg" alt="new"') && rejected;
            }''')
            # Authenticated UI: mock latest SHA, rejected concurrent edit, then confirmed save.
            source=(ROOT/'routes/japan-prison-travel/index.html').read_text(encoding='utf-8')
            writes=[]
            context=browser.new_context()
            context.add_init_script("sessionStorage.setItem('cms_token','mock-test-only')")
            def github(route):
                req=route.request
                if req.method=='OPTIONS':
                    route.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Authorization,Accept,Content-Type,X-GitHub-Api-Version','Access-Control-Allow-Methods':'GET,PUT,OPTIONS'});return
                u=urlparse(req.url)
                status=200
                if u.path=='/user': data={'login':'test'}
                elif u.path.endswith('/edgewander/prison-museum-map'):data={'permissions':{'push':True}}
                elif '/contents/routes/japan-prison-travel/index.html' in u.path:
                    if req.method=='GET':data={'sha':'original-blob','encoding':'base64','content':base64.b64encode(source.encode()).decode()}
                    else:
                        writes.append(req.post_data_json)
                        if len(writes)==1:status=409;data={'message':'sha does not match'}
                        else:data={'content':{'sha':'new-blob'}}
                else: status=404;data={'message':'not found'}
                route.fulfill(status=status,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(data))
            context.route('https://api.github.com/**',github)
            page=context.new_page()
            page.on('dialog',lambda d:d.accept())
            page.goto(base+'/admin/')
            page.locator('[data-tab=articles]').click()
            page.locator('#article-select').select_option('routes/japan-prison-travel/index.html')
            page.locator('#article-load').click()
            page.locator('#article-blocks .article-edit-block').first.wait_for()
            page.locator('#article-search').fill('透过监狱看日本')
            page.locator('#article-blocks .article-edit-block:visible').first.locator('input,textarea').first.fill('新的标题')
            page.locator('#article-save').click()
            page.wait_for_function("document.getElementById('article-status').textContent.includes('发布未确认')")
            assert page.locator('#article-save').is_enabled()
            page.locator('#article-save').click()
            page.wait_for_function("document.getElementById('article-status').textContent.includes('文章已提交')")
            assert len(writes)==2 and all(w['sha']=='original-blob' and w['branch']=='main' for w in writes)
            saved=base64.b64decode(writes[-1]['content']).decode()
            assert saved==source.replace('<h1>透过监狱看日本</h1>','<h1>新的标题</h1>',1)
            assert page.locator('#article-save').is_disabled()
            context.close()
            browser.close()
        print('Article editor: 24 articles, desktop/mobile, text escape, no-op fidelity, preview, mocked SHA conflict and save PASS')
    finally:
        server.shutdown()
if __name__=='__main__': main()
