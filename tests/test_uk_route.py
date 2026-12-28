import os
from playwright.sync_api import sync_playwright
from pathlib import Path
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from urllib.parse import urlparse
from html.parser import HTMLParser
import re
root=Path(__file__).resolve().parent.parent
server=ThreadingHTTPServer(('127.0.0.1',8767),partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
Path('screenshots').mkdir(exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(args=['--no-sandbox'], **({'executable_path':os.environ['CHROMIUM_PATH']} if 'CHROMIUM_PATH' in os.environ else {}))
 for en in (False,True):
  path=('/en' if en else '')+'/routes/uk-15-days/'
  for width in (320,390,768,1440):
   p=b.new_page(viewport={'width':width,'height':900})
   errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   p.route('**/*',lambda route:route.continue_() if route.request.url.startswith('http://127.0.0.1:8767') else route.abort())
   p.goto('http://127.0.0.1:8767'+path)
   p.locator('figure img').evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
   p.wait_for_function("Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
   assert p.locator('article.city-section').count()==6
   assert p.locator('section.day').count()==15
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),(path,width,p.evaluate('document.documentElement.scrollWidth'))
   p.locator('summary').click();assert p.locator('details').get_attribute('open') is not None
   p.locator('summary').click();assert not errors,errors
   if width in (390,1440):p.screenshot(path=f'screenshots/uk-{"en" if en else "zh"}-{width}.png',full_page=True)
   p.locator('header a[hreflang]').click();assert '/en/' in p.url if not en else '/en/' not in p.url
   print(path,width,'PASS')
   p.close()
 for en in (False,True):
  p=b.new_page(viewport={'width':390,'height':900})
  p.goto('http://127.0.0.1:8767'+('/en' if en else '')+'/')
  assert [a.get_attribute('href').split('/')[-2] for a in p.locator('.route-list .route-card:visible').all()]==['netherlands-prison-travel','japan-prison-travel','canada-prison-travel','germany-prison-travel','italy-15-days','usa-prison-travel','russia-prison-travel']
  p.goto('http://127.0.0.1:8767'+('/en' if en else '')+'/routes.html')
  p.locator('#uk-15').get_by_role('link').first.click()
  assert 'uk-15-days' in p.url
  print('route listing',en,'PASS')
 b.close()
server.shutdown()

# National-route maps and France itinerary are exercised by the existing CI job.
import runpy
runpy.run_path(str(root/'tests/test_france_route.py'), run_name='__main__')

runpy.run_path(str(root/'tests/test_russia_route.py'), run_name='__main__')

runpy.run_path(str(root/'tests/test_usa_route.py'), run_name='__main__')

