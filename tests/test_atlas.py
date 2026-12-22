from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, json, os
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
out=Path('screenshots');out.mkdir(exist_ok=True)
with sync_playwright() as pw:
 br=pw.chromium.launch(headless=True,args=['--no-sandbox','--ignore-certificate-errors'])
 for width,height in [(1440,900),(390,844),(360,740),(320,568)]:
  ctx=br.new_context(viewport={'width':width,'height':height}, device_scale_factor=1, is_mobile=width<769, has_touch=width<769,ignore_https_errors=True)
  def route(r):
   u=r.request.url
   if 'unpkg.com/leaflet@1.9.4/dist/leaflet.js' in u:r.fulfill(path='/tmp/map-leaflet.js',content_type='application/javascript')
   elif 'unpkg.com/leaflet@1.9.4/dist/leaflet.css' in u:r.fulfill(path='/tmp/map-leaflet.css',content_type='text/css')
   elif 'giscus.app/client.js' in u or 'html2canvas' in u:r.fulfill(body='',content_type='application/javascript')
   elif 'tile.openstreetmap.org/' in u:r.abort()  # deterministic network-outage simulation
   elif 'basemaps.cartocdn.com/' in u:raise AssertionError('Deprecated authenticated tiles requested')
   else:r.continue_()
  ctx.route('**/*',route)
  page=ctx.new_page()
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded',timeout=20000)
  page.wait_for_function('typeof map !== "undefined" && map && document.querySelectorAll(".museum-item").length===287',timeout=20000)
  page.wait_for_timeout(1200)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} page overflow'
  assert page.locator('#total-count').inner_text()=='287'
  assert page.evaluate('MUSEUMS.length===287 && new Set(MUSEUMS.map(m=>m.id)).size===287')
  assert page.evaluate('[286,287].every(id=>markers[id]&&MUSEUMS.find(m=>m.id===id).sources.length>1)')
  assert page.evaluate("""Object.entries({263:[-33.046196,-71.627576],265:[-34.536642,-58.465333],268:[-39.484479,176.918793],269:[-30.87733,153.07019],272:[-37.80781,144.96513],281:[-33.869444,151.2125]}).every(([id,[lat,lng]])=>{const m=MUSEUMS.find(m=>m.id===Number(id));return m.lat===lat&&m.lng===lng&&m.sources.length>=2&&markers[id]&&Math.abs(markers[id].getLatLng().lat-lat)<0.00001})""")
  assert page.evaluate("MUSEUMS.find(m=>m.id===268).hours.includes('暂不对公众开放') && MUSEUMS.find(m=>m.id===281).ticket==='免费入场'")
  assert page.locator('#map').bounding_box()['height']>240
  assert page.locator('.leaflet-atlas-world-pane path').count()>100, 'local geographic basemap missing'
  assert 'Natural Earth' in page.locator('.leaflet-control-attribution').inner_text()
  if width==1440: page.screenshot(path=str(out/'atlas-desktop.png'))
  if width==390: page.screenshot(path=str(out/'atlas-mobile-map.png'))
  if width==1440:
   page.locator('#search-box').fill('尼什红十字')
   assert page.locator('.museum-item').count()==1
   page.locator('.museum-item .item-info').click()
   page.wait_for_function('floatingVisible')
   assert page.locator('.popup-sources a').count()==4
   assert '300' in page.locator('.floating-popup .popup-body').inner_text()
   page.locator('.floating-popup-close').click()
   page.locator('#search-box').fill('')
  # mobile drawer / desktop list
  if width < 769: 
   page.locator('#hamburger-btn').click();page.wait_for_timeout(350)
   assert page.locator('#sidebar').evaluate('(el)=>el.classList.contains("drawer-open")')
   if width==390:page.screenshot(path=str(out/'atlas-mobile-list.png'))
  page.locator('#search-box').fill('东州监狱')
  assert page.locator('.museum-item').count()==1
  assert page.evaluate('Object.values(markers).filter(m=>map.hasLayer(m)).length')==1
  page.locator('.museum-item .item-info').click()
  page.wait_for_function('floatingVisible', timeout=5000)
  page.wait_for_timeout(300)
  assert page.locator('.floating-popup .popup-name').inner_text().find('东州监狱')>=0
  page.wait_for_function("document.querySelector('.atlas-world-note').textContent.includes('暂不可用')", timeout=10000)
  b=page.locator('.floating-popup-inner').bounding_box()
  assert b['x']>=-1 and b['x']+b['width']<=width+1 and b['y']>=-1 and b['y']+b['height']<=height+1,(width,b)
  if width==390:page.screenshot(path=str(out/'atlas-mobile-detail.png'))
  page.locator('.popup-check-btn').click()
  assert page.locator('#checked-count').inner_text()=='1'
  assert page.locator('.popup-share-btn').is_visible()
  saved=page.evaluate('localStorage.getItem("prison_checked")')
  page.reload(wait_until='domcontentloaded')
  page.wait_for_function('typeof map !== "undefined" && map && document.querySelectorAll(".museum-item").length===287')
  assert page.evaluate('localStorage.getItem("prison_checked")')==saved
  for key in ['events','routes','history','travel','giscus']:
   page.locator(f'[data-atlas-panel="{key}"]').click()
   assert page.locator('#bottom-panel').evaluate('(el)=>el.classList.contains("atlas-open")')
   assert page.locator(f'[data-atlas-panel="{key}"]').get_attribute('aria-pressed')=='true'
   assert page.locator('#bottom-panel').bounding_box()['height']>80
  page.locator('[data-atlas-panel="map"]').click()
  assert not page.locator('#bottom-panel').is_visible()
  page.locator('#stats-bar').click()
  assert page.locator('#stats-overlay').is_visible()
  page.locator('.btn-stats-close').click()
  assert not page.locator('#stats-overlay').is_visible()
  if width < 769:page.locator('#hamburger-btn').click()
  page.locator('#btn-timeline').click()
  assert page.locator('.tl-item').count()==287
  if width < 769:page.locator('#drawer-close-btn').click()
  else:
   page.locator('#hamburger-btn').click();assert not page.locator('#sidebar').is_visible()
   page.locator('#hamburger-btn').click();assert page.locator('#sidebar').is_visible()
  assert not errors, (width,errors)
  print(f'PASS {width}x{height}: map, filter, details, check-in persistence, 5 panels, stats, timeline, list toggle; no JS runtime errors',flush=True)
  ctx.close()
 br.close()
print('ALL PASSED',flush=True)
