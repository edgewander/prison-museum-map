from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
import os
import threading
root=Path(__file__).resolve().parents[1];server=ThreadingHTTPServer(('127.0.0.1',8769),partial(SimpleHTTPRequestHandler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:8769'
with sync_playwright() as pw:
 (root/'screenshots').mkdir(exist_ok=True)
 b=pw.chromium.launch(args=['--no-sandbox'], **({'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}))
 for en in ('','/en'):
  for w in (320,390,768,1024,1440,1920):
   p=b.new_page(viewport={'width':w,'height':900});errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
   p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
   p.goto(base+en+'/routes/italy-15-days/');p.locator('figure img').evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
   p.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
   assert p.locator('article.city-section').count()==11
   assert p.locator('.itinerary-map').count()==2
   assert p.locator('.day').count()==25
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(en,w,p.evaluate('document.documentElement.scrollWidth'))
   g=p.locator('#turin .day-list').evaluate('d=>({cols:getComputedStyle(d).gridTemplateColumns,ratio:d.getBoundingClientRect().width/d.parentElement.getBoundingClientRect().width,display:getComputedStyle(d).display})')
   assert g['display']=='grid' and g['ratio']>.95 and len(g['cols'].split())==(2 if w>900 else 1),(en,w,g)
   assert not errors,errors
   if w in (390,1440):
    p.screenshot(path=f'screenshots/{en.strip("/") or "zh"}-{w}-intro.png')
    p.locator('#turin').scroll_into_view_if_needed();p.screenshot(path=f'screenshots/{en.strip("/") or "zh"}-{w}-body.png')
   p.locator('header a[hreflang]').click();assert ('/en/' in p.url)==(not en)
   print(en or 'zh',w,'PASS',g,flush=True);p.close()
  p=b.new_page();p.goto(base+en+'/');assert p.locator('.route-list .route-card:visible').nth(4).get_attribute('href')==en+'/routes/italy-15-days/'
  p.goto(base+en+'/routes.html');assert p.locator('article.itinerary#italy-15 h2 a').get_attribute('href')==en+'/routes/italy-15-days/'
 b.close()
server.shutdown()
