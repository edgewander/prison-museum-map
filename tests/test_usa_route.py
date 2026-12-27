"""USA bilingual content, actual desktop column layout, mobile and navigation."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
import threading, os
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',8770),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:8770'
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=['--no-sandbox'], **({'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}))
        for en in ('','/en'):
            lang=en.strip('/') or 'zh'
            for width in (320,390,768,1024,1440,1920):
                page=browser.new_page(viewport={'width':width,'height':900})
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
                page.goto(base+en+'/routes/usa-prison-travel/')
                assert page.locator('article.city-section').count()==11
                assert page.locator('.itinerary-map').count()==12
                assert page.locator('.route-photo').count()>=14
                assert page.locator('#stays .us-cards>section').count()==9
                assert page.locator('#art .us-cards>section').count()==4
                assert page.locator('#experiences .us-experiences>section').count()==16
                page.locator('figure img').evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
                page.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(lang,width)
                for section in page.locator('article.city-section').all():
                    result=section.evaluate("""s=>{const d=s.querySelector('.day-list'),m=s.querySelector('.itinerary-map'); const b=s.getBoundingClientRect();return {display:getComputedStyle(s).display,cols:getComputedStyle(d).columnCount,ratio:d.getBoundingClientRect().width/b.width,map:m.getBoundingClientRect().width/b.width}}""")
                    assert result['display']=='block' and result['cols']==('2' if width>=1024 else '1'),(lang,width,result)
                    assert result['ratio']>.9 and result['map']>.9,(lang,width,result)
                if width>=1024:
                    bounds=page.locator('.route-main').bounding_box()
                    assert bounds['width']>=min(width-100,1200),bounds
                    assert abs(bounds['x']-(width-bounds['width'])/2)<20,bounds
                    lefts=page.locator('#northeast .day-list').evaluate("""d=>Array.from(d.querySelectorAll('p')).flatMap(p=>{const r=document.createRange();r.selectNodeContents(p);return Array.from(r.getClientRects()).map(b=>b.left)})""")
                    assert max(lefts)-min(lefts)>300,(lang,width,lefts)
                if width in (390,1440,1920):
                    (root/'screenshots').mkdir(exist_ok=True)
                    page.screenshot(path=str(root/'screenshots'/f'usa-{lang}-{width}-intro.png'))
                    page.locator('#northeast .day-list').scroll_into_view_if_needed()
                    page.evaluate("window.scrollTo(0,document.querySelector('#northeast .day-list').getBoundingClientRect().top+scrollY-90)")
                    page.screenshot(path=str(root/'screenshots'/f'usa-{lang}-{width}-body.png'))
                assert not errors,errors
                page.locator('header a[hreflang]').click()
                assert ('/en/' in page.url)==(not en)
                print('USA',lang,width,'PASS')
                page.close()
            page=browser.new_page(viewport={'width':390,'height':900})
            page.goto(base+en+'/')
            assert page.locator('.route-list .route-card').nth(1).get_attribute('href')==en+'/routes/usa-prison-travel/'
            page.goto(base+en+'/routes.html')
            assert page.locator('article.itinerary').nth(1).locator('h2 a').get_attribute('href')==en+'/routes/usa-prison-travel/'
            page.close()
        browser.close()
finally:
    server.shutdown()

