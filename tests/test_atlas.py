from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, json, os
from catalogue_expectations import TOTAL, COUNTS
def mapped_count(page):
 return page.evaluate("""() => {
   const ids = Object.keys(markers).filter(id=>map.hasLayer(markers[id])).map(Number);
   map.eachLayer(l=>{if(l.atlasIds) ids.push(...l.atlasIds)});
   const expected = getFilteredMuseums().filter(m=>markers[m.id]).map(m=>m.id);
   if(ids.sort().join()!==expected.sort().join()) throw Error('Missing, extra or duplicated map pins');
   return ids.length;
 }""")

class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/atlas.html'
out=Path('screenshots');out.mkdir(exist_ok=True)
with sync_playwright() as pw:
 br=pw.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox','--ignore-certificate-errors'])
 for width,height in [(1440,900),(390,844),(360,740),(320,568)]:
  ctx=br.new_context(viewport={'width':width,'height':height}, device_scale_factor=1, is_mobile=width<769, has_touch=width<769,ignore_https_errors=True)
  def route(r):
   u=r.request.url
   if 'giscus.app/client.js' in u:r.fulfill(body='',content_type='application/javascript')
   elif 'tile.openstreetmap.org/' in u:r.abort()  # deterministic network-outage simulation
   elif 'basemaps.cartocdn.com/' in u:raise AssertionError('Deprecated authenticated tiles requested')
   else:r.continue_()
  ctx.route('**/*',route)
  page=ctx.new_page()
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded',timeout=20000)
  page.wait_for_function('typeof map !== "undefined" && map && document.querySelectorAll(".museum-item").length===EXPECTED_TOTAL'.replace('EXPECTED_TOTAL',str(TOTAL)),timeout=20000)
  page.wait_for_timeout(1200)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} page overflow'
  assert page.locator('.atlas-cluster').count()>0
  assert mapped_count(page)==page.evaluate('Object.keys(markers).length')
  assert page.evaluate("typeof window.atlasArticles==='undefined'")
  if width==390:
   page.evaluate("document.querySelector('.atlas-cluster').click()")
   page.wait_for_function('map.getZoom()>1.5')
   page.wait_for_timeout(500)
   assert mapped_count(page)>0
  assert page.evaluate('MUSEUMS.every(m=>PLACE_PAGES[m.id] && PLACE_INFO[m.id] && ATLAS_EN[m.id])')
  assert page.locator('#total-count').inner_text()==str(TOTAL)
  assert page.evaluate('MUSEUMS.length===EXPECTED_TOTAL && new Set(MUSEUMS.map(m=>m.id)).size===EXPECTED_TOTAL'.replace('EXPECTED_TOTAL',str(TOTAL)))
  assert page.evaluate("MUSEUMS.find(m=>m.id===295).hours.includes('暂不开放') && MUSEUMS.find(m=>m.id===295).hours.includes('实地确认')")
  assert page.evaluate('[62,286,287,288,289,290,291,292,293,294,295].every(id=>markers[id]&&MUSEUMS.find(m=>m.id===id).sources.length>1)')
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
  # Three-state editorial verification (已核 / 待核 / 暂停开放) is independent of check-ins, shared by pins, list and timeline.
  assert page.locator('#access-select option').all_inner_texts()==[f'全部核验状态 · {TOTAL}',f"已核 · {COUNTS['verified']}",f"待核 · {COUNTS['unconfirmed']}",f"暂停开放 · {COUNTS['closed']}"]
  assert '已核' in page.locator('.trust-legend').inner_text() and '待核' in page.locator('.trust-legend').inner_text() and '暂停开放' in page.locator('.trust-legend').inner_text()
  page.locator('#access-select').select_option('closed')
  assert page.locator('.museum-item').count()==COUNTS['closed']
  assert mapped_count(page)==COUNTS['closed']
  assert page.locator('#item-295 .access-badge').inner_text()=='暂停开放'
  assert 'status=closed' in page.url
  page.locator('#btn-timeline').click()
  assert page.locator('.tl-item').count()==COUNTS['closed']
  assert page.locator('.tl-item .access-badge').count()==COUNTS['closed']
  page.locator('#btn-all').click()
  page.locator('#access-select').select_option('verified')
  assert page.locator('.museum-item').count()==COUNTS['verified']
  assert page.locator('#btn-timeline').inner_text()=='时间轴'
  assert page.locator('.museum-item .access-badge').first.inner_text()=='已核'
  page.locator('#access-select').select_option('all')
  assert page.locator('.museum-item').count()==TOTAL
  page.locator('#search-box').fill('东州监狱')
  assert page.locator('.museum-item').count()==1
  assert mapped_count(page)==1
  page.locator('.museum-item .item-info').click()
  page.wait_for_function('floatingVisible', timeout=5000)
  page.wait_for_timeout(300)
  assert page.locator('.floating-popup .popup-name').inner_text().find('东州监狱')>=0
  assert '资料核验' in page.locator('.floating-popup .access-detail').inner_text() and '已核' in page.locator('.floating-popup .access-detail').inner_text()
  page.wait_for_function("document.querySelector('.atlas-world-note').textContent.includes('暂不可用')", timeout=10000)
  b=page.locator('.floating-popup-inner').bounding_box()
  assert b['x']>=-1 and b['x']+b['width']<=width+1 and b['y']>=-1 and b['y']+b['height']<=height+1,(width,b)
  if width==390:page.screenshot(path=str(out/'atlas-mobile-detail.png'))
  page.locator('.popup-check-btn').click()
  page.wait_for_function('document.querySelector("#checked-count").textContent==="1"',timeout=10000)
  assert page.locator('#checked-count').inner_text()=='1'
  assert page.evaluate('localStorage.getItem("prison_checked")') is None, 'no legacy writes'
  assert page.locator('.popup-share-btn').is_visible()
  if width==390:
   assert page.evaluate('typeof html2canvas')=='undefined'
   assert page.locator('script[src*="giscus.app"]').count()==0
   page.locator('.popup-share-btn').click()
   with page.expect_download(timeout=15000) as event:
    page.locator('.btn-save').first.click()
   assert event.value.path().read_bytes().startswith(bytes([137,80,78,71]))
  saved=page.evaluate('Object.keys(window.PrisonJourney.getState().records).length')
  page.reload(wait_until='domcontentloaded')
  page.wait_for_function('typeof map !== "undefined" && map && document.querySelectorAll(".museum-item").length===EXPECTED_TOTAL'.replace('EXPECTED_TOTAL',str(TOTAL)))
  page.wait_for_function('window.PrisonJourney && Object.keys(window.PrisonJourney.getState().records).length>0',timeout=10000)
  assert page.evaluate('Object.keys(window.PrisonJourney.getState().records).length')==saved
  assert page.evaluate('localStorage.getItem("prison_checked")') is None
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
  assert page.locator('.tl-item').count()==TOTAL
  if width < 769:page.locator('#drawer-close-btn').click()
  else:
   page.locator('#hamburger-btn').click();assert not page.locator('#sidebar').is_visible()
   page.locator('#hamburger-btn').click();assert page.locator('#sidebar').is_visible()
  assert not errors, (width,errors)
  print(f'PASS {width}x{height}: map, filter, details, check-in persistence, 5 panels, stats, timeline, list toggle; no JS runtime errors',flush=True)
  ctx.close()
 # The editorial homepage is intentionally independent of the atlas layout.
 for width,height in [(1440,900),(768,1024),(390,844),(320,568)]:
  ctx=br.new_context(viewport={'width':width,'height':height}, device_scale_factor=1, is_mobile=width<769, has_touch=width<769,ignore_https_errors=True)
  ctx.route('**/*',route)
  page=ctx.new_page()
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url.replace('atlas.html','index.html'),wait_until='domcontentloaded',timeout=20000)
  page.locator('.hero-slider img').first.evaluate('(img)=>img.decode()')
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} homepage overflow'
  assert page.evaluate('document.documentElement.scrollHeight > innerHeight * 3'), 'homepage must scroll naturally'
  assert page.locator('#discover .exp-card').count()==6
  assert page.locator('#eat .photo-card').count()==6
  assert page.locator('#stay .brief').count()==6
  assert page.locator('#stay .photo-card').count()==12
  assert page.locator('#museums .photo-card').count()==12
  assert page.locator('#museums .filter-chip').count()==6
  assert page.locator('.hero-slider img').count()==3
  assert page.locator('#merch .merch-cat-card').count()==4
  assert page.locator('.route-card:visible').count()==7
  for img in page.locator('main img').all():
   if not img.is_visible():
    continue
   img.scroll_into_view_if_needed()
   img.evaluate("(img)=>{img.loading='eager'}")
   src=img.get_attribute('src')
   page.wait_for_function("src=>Array.from(document.images).some(i=>i.getAttribute('src')===src && i.complete && i.naturalWidth>0)",arg=src,timeout=20000)
   assert img.evaluate('(img)=>img.naturalWidth>0'), src
  # Every image and homepage section link is real; all cards link to actual atlas records.
  page.locator('#map').scroll_into_view_if_needed()
  frame=page.frame_locator('#map-preview')
  frame.locator('.leaflet-container').wait_for(timeout=20000)
  assert frame.locator('html').evaluate('(el)=>el.classList.contains("atlas-embed")')
  assert frame.locator('#header').is_hidden()
  assert frame.locator('#map').evaluate('(el)=>{const b=map.getBounds();return b.getWest()<=-170&&b.getEast()>=170}')
  assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents')=='none'
  page.locator('#map-toggle').click()
  assert page.locator('#map-toggle').get_attribute('aria-pressed')=='true'
  assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents')=='auto'
  page.locator('#map-toggle').click()
  assert page.locator('#map-toggle').get_attribute('aria-pressed')=='false'
  page.evaluate('window.scrollTo(0,0)')
  page.wait_for_timeout(500)
  if width in [1440,390]: page.screenshot(path=str(out/f'home-{width}.png'),full_page=True)
  page.locator('a[href="atlas.html?museum=55"]').first.click()
  page.wait_for_url('**/atlas.html?museum=55',timeout=12000)
  page.wait_for_function('window.floatingVisible === true && typeof activeMarkerId !== "undefined" && activeMarkerId===55',timeout=12000)
  assert '半山芭' in page.locator('.floating-popup .popup-name').inner_text()
  shared_labels = page.locator('.floating-popup .popup-shared').inner_text()
  assert '消失的监狱' in shared_labels and '吃在监狱' in shared_labels
  page.locator('.floating-popup-close').click()
  page.locator('#header h1 a').click()
  page.wait_for_url(url.replace('atlas.html',''))
  page.locator('a[href="stories.html"]').first.click()
  page.wait_for_url('**/stories.html')
  assert page.locator('#field article').count()==10
  assert page.locator('#architecture article').count()==2
  assert page.locator('#new-destinations article').count()==4
  assert page.locator('#new-destinations a[href^="atlas.html?museum="]').count()==10
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} stories overflow'
  for img in page.locator('main img').all():
   if not img.is_visible():
    continue
   img.scroll_into_view_if_needed()
   img.evaluate("(img)=>{img.loading='eager'}")
   src=img.get_attribute('src')
   page.wait_for_function("src=>Array.from(document.images).some(i=>i.getAttribute('src')===src && i.complete && i.naturalWidth>0)",arg=src,timeout=20000)
   assert img.evaluate('(img)=>img.naturalWidth>0'), src
  for link in page.locator('.notebook-index a').all():
   assert page.locator(link.get_attribute('href')).count()==1
  if width in [1440,390]: page.screenshot(path=str(out/f'stories-{width}.png'),full_page=True)
  page.locator('.brand').click()
  page.wait_for_url('**/index.html')
  page.goto(url+'?panel=routes',wait_until='domcontentloaded')
  page.wait_for_function('document.querySelector(\'[data-atlas-panel="routes"]\').getAttribute("aria-pressed")==="true"')
  assert page.locator('#bottom-panel').is_visible()
  assert not errors, (width,errors)
  ctx.close()
  print(f'PASS {width}x{height}: editorial homepage, real photos, scroll, map activation, place and route deep links',flush=True)
 # English atlas must preserve the same data and support both search languages.
 for width,height in [(1440,900),(390,844)]:
  ctx=br.new_context(viewport={'width':width,'height':height},is_mobile=width<769,has_touch=width<769,ignore_https_errors=True)
  ctx.route('**/*',route)
  page=ctx.new_page()
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url+'?lang=en',wait_until='load')
  page.wait_for_url('**/en/atlas.html',timeout=12000)
  assert page.locator('html').get_attribute('lang')=='en'
  assert page.locator('#total-count').inner_text()==str(TOTAL)
  if width<769: page.locator('#hamburger-btn').click()
  assert page.locator('#access-select option').all_inner_texts()==[f'All verification states · {TOTAL}',f"Verified · {COUNTS['verified']}",f"To confirm · {COUNTS['unconfirmed']}",f"Closed · {COUNTS['closed']}"]
  page.locator('#access-select').select_option('verified')
  assert page.locator('.museum-item').count()==COUNTS['verified']
  assert mapped_count(page)==COUNTS['verified']
  assert page.locator('#item-55 .access-badge').inner_text()=='Verified'
  page.locator('#search-box').fill('Pudu Prison Gate')
  assert page.locator('.museum-item').count()==1
  assert page.locator('#item-55').count()==1
  page.locator('#access-select').select_option('all')
  page.locator('#search-box').fill('半山芭')
  assert page.locator('#item-55').count()==1
  page.locator('#search-box').fill('')
  assert page.locator('.museum-item').count()==TOTAL
  assert page.evaluate("""Object.keys(ATLAS_EN).length===EXPECTED_TOTAL && MUSEUMS.every(m=>{const e=ATLAS_EN[m.id];return e && e.name && e.location && e.desc && e.travel})""".replace('EXPECTED_TOTAL',str(TOTAL)))
  assert page.evaluate("""MUSEUMS.every(m=>document.querySelector('#item-'+m.id+' .item-name').textContent.includes(ATLAS_EN[m.id].name))""")
  if width<769: page.locator('#drawer-close-btn').click()
  # Every record opens with an English title, summary and visitor guidance.
  assert page.evaluate("""MUSEUMS.every(m=>{showPopup(m);const p=document.querySelector('.floating-popup');return p.querySelector('.popup-name').textContent===ATLAS_EN[m.id].name && p.textContent.includes(ATLAS_EN[m.id].desc) && p.textContent.includes(ATLAS_EN[m.id].travel)})""")
  page.evaluate('showPopup(MUSEUMS.find(m=>m.id===295))')
  assert 'Under construction, not open' in page.locator('.floating-popup').inner_text()
  assert page.locator('.popup-sources a').count()>=2
  page.locator('.floating-popup-close').click()
  page.evaluate('showPopup(MUSEUMS.find(m=>m.id===55))')
  assert 'Pudu Prison Gate' in page.locator('.popup-name').inner_text()
  assert page.locator('.access-detail .access-badge').get_attribute('data-status')=='verified'
  assert 'Public exterior only' in page.locator('.access-detail').inner_text()
  assert 'Visitor information checked 2026-12-23' in page.locator('.popup-body').inner_text()
  assert page.locator('.popup-body a[href="https://mitsui-shopping-park.com.my/lalaportbbcc/"]').count()>=1
  assert 'Visited' in page.locator('.popup-check-btn').inner_text() or 'visited' in page.locator('.popup-check-btn').inner_text()
  page.locator('.floating-popup-close').click()
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  assert not errors,errors
  ctx.close()
  print(f'PASS {width}: English atlas and bilingual search',flush=True)
 # English editorial experience including the previously missing embedded map.
 for width,height in [(1440,900),(768,1024),(390,844),(320,568)]:
  ctx=br.new_context(viewport={'width':width,'height':height},is_mobile=width<769,has_touch=width<769,ignore_https_errors=True)
  ctx.route('**/*',route)
  page=ctx.new_page()
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(url.replace('atlas.html','en/'),wait_until='domcontentloaded')
  assert page.locator('html').get_attribute('lang')=='en'
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} English home overflow'
  assert page.locator('#discover .exp-card').count()==6
  assert page.locator('#eat .photo-card').count()==6
  assert page.locator('#stay .brief').count()==3
  assert page.locator('#stay .photo-card').count()==12
  assert page.locator('#museums .photo-card').count()==12
  assert page.locator('.hero-slider img').count()==3
  assert page.locator('#merch .merch-cat-card').count()==4
  assert page.locator('.route-card:visible').count()==7
  for img in page.locator('main img').all():
   if not img.is_visible():
    continue
   img.scroll_into_view_if_needed()
   # Lazy loading may not have selected the image source at the instant scroll finishes.
   img.evaluate("(img)=>{img.loading='eager'}")
   src=img.get_attribute('src')
   page.wait_for_function("""src=>Array.from(document.images).some(img=>img.getAttribute('src')===src && img.complete && img.naturalWidth>0)""",arg=src,timeout=15000)
   assert img.evaluate('(img)=>img.naturalWidth>0'), src
  page.locator('#map').scroll_into_view_if_needed()
  frame=page.frame_locator('#map-preview')
  frame.locator('.leaflet-container').wait_for(timeout=20000)
  assert frame.locator('html').get_attribute('lang')=='en'
  assert frame.locator('.atlas-world-control button').inner_text()=='World'
  assert 'North America' in frame.locator('.atlas-world-label').all_inner_texts()
  assert frame.locator('#map').evaluate('(el)=>Object.keys(ATLAS_EN).length===EXPECTED_TOTAL && !!map'.replace('EXPECTED_TOTAL',str(TOTAL)))
  assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents')=='none'
  page.locator('#map-toggle').click()
  assert page.locator('#map-toggle').get_attribute('aria-pressed')=='true'
  assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents')=='auto'
  page.locator('#map-toggle').click()
  assert page.locator('#map-toggle').get_attribute('aria-pressed')=='false'
  valid_ids=frame.locator('#map').evaluate('(el)=>Object.keys(ATLAS_EN).map(Number)')
  def ids_on_page():
   return page.evaluate("""Array.from(document.querySelectorAll('a[href*="museum="]')).map(a=>Number(new URL(a.href).searchParams.get('museum')))""")
  assert set(ids_on_page()) <= set(valid_ids)
  if width in [1440,390]: page.screenshot(path=str(out/f'en-home-{width}.png'),full_page=True)
  page.goto(url.replace('atlas.html','en/routes.html#malaysia'),wait_until='domcontentloaded')
  page.wait_for_url('**/en/routes.html#malaysia')
  page.wait_for_function("document.querySelectorAll('.itinerary').length===17", timeout=15000)
  assert page.locator('.itinerary').evaluate_all("(els)=>els.map(el=>el.id)")==[
   'spain-regional','netherlands-9','japan','canada-10','germany-15','italy-15','usa-ten','russia-seven',
   'france-15','uk-15','australia-15','london','chile','malaysia','fremantle','serbia','albania']
  assert page.locator('.visit-facts a[href^="https://"]').count()==12
  assert page.locator('#japan h2 a').get_attribute('href') == '/en/routes/japan-prison-travel/'
  assert page.locator('#japan a.text-link').get_attribute('href') == '/en/routes/japan-prison-travel/'
  assert '£38' in page.locator('#london').inner_text()
  assert page.locator('.itinerary-intro h1').inner_text() == 'Through Prisons, Discover the World'
  assert page.locator('.itinerary-intro > *').count() == 1
  assert page.locator('.notebook-index').count() == 0
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} English routes overflow'
  assert set(ids_on_page()) <= set(valid_ids)
  assert set(ids_on_page()) == {27,176,177,166,173,264,263,55,56,57,274,273,287,286,292,293,294}
  if width in [1440,390]: page.screenshot(path=str(out/f'en-routes-{width}.png'),full_page=True)
  page.locator('#malaysia a[href="/en/atlas.html?museum=55"]').click()
  page.wait_for_url('**/en/atlas.html?museum=55',timeout=12000)
  page.wait_for_function('typeof floatingVisible !== "undefined" && floatingVisible && typeof activeMarkerId !== "undefined" && activeMarkerId===55',timeout=12000)
  assert 'Pudu Prison Gate' in page.locator('.popup-name').inner_text()
  page.goto(url.replace('atlas.html','en/stories.html'),wait_until='domcontentloaded')
  assert page.locator('#field article').count()==12
  assert page.locator('#architecture article').count()==2
  assert page.locator('#new-destinations article').count()==4
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{width} English journal overflow'
  assert set(ids_on_page()) <= set(valid_ids)
  for link in page.locator('.notebook-index a').all():
   assert page.locator(link.get_attribute('href')).count()==1
  for img in page.locator('main img').all():
   if not img.is_visible():
    continue
   img.scroll_into_view_if_needed()
   # Lazy loading may not have selected the image source at the instant scroll finishes.
   img.evaluate("(img)=>{img.loading='eager'}")
   src=img.get_attribute('src')
   page.wait_for_function("""src=>Array.from(document.images).some(img=>img.getAttribute('src')===src && img.complete && img.naturalWidth>0)""",arg=src,timeout=15000)
   assert img.evaluate('(img)=>img.naturalWidth>0'), src
  if width in [1440,390]: page.screenshot(path=str(out/f'en-journal-{width}.png'),full_page=True)
  page.locator('nav a[href="/stories.html"]').click()
  page.wait_for_url('**/stories.html')
  page.locator('nav a[href="/en/stories.html"]').click()
  page.wait_for_url('**/en/stories.html')
  assert not errors, (width,errors)
  ctx.close()
  print(f'PASS {width}x{height}: English homepage, embedded map, 7 itineraries, 12 field notes, language switch and atlas links',flush=True)
 # Accommodation feature: both languages, mobile layout and combined filters.
 for width,height in [(1440,900),(320,568)]:
  ctx=br.new_context(viewport={'width':width,'height':height})
  ctx.route('**/*',route)
  page=ctx.new_page()
  for name,home,target,tag in [('stays.html','index.html','**/stays.html','stays'),('/en/stays.html','en/index.html','**/en/stays.html','stays-en')]:
   page.goto(url.replace('atlas.html',home),wait_until='domcontentloaded')
   page.locator(f'a[href="{name}"]').first.click()
   page.wait_for_url(target)
   assert page.locator('article').count()==25
   assert page.locator('a.stay-detail-link').count()==25, 'every stay card needs a detail link'
   detail_prefix='/en/stays/' if tag=='stays-en' else '/stays/'
   hrefs=page.locator('a.stay-detail-link').evaluate_all('(els)=>els.map(a=>a.getAttribute("href"))')
   assert all(h.startswith(detail_prefix) and h.endswith('.html') for h in hrefs), (tag, hrefs[:3])
   assert page.locator(f'#country').count()==1
   assert page.locator('.photo-feature figure').count()==3
   for img in page.locator('.photo-feature img').all():
    img.scroll_into_view_if_needed()
    img.evaluate("(img)=>{img.loading='eager'}")
    src=img.get_attribute('src')
    page.wait_for_function("""src=>Array.from(document.images).some(img=>img.getAttribute('src')===src && img.complete && img.naturalWidth>0)""",arg=src,timeout=15000)
   assert page.locator('.photo-feature a[href*="creativecommons.org/licenses/by-sa/"]').count()==3
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
   assert set(ids_on_page()) <= set(valid_ids)
   page.select_option('#country','GB')
   assert page.locator('article:visible').count()==4
   page.select_option('#category','2')
   assert page.locator('article:visible').count()==1
   page.select_option('#country','')
   page.select_option('#category','')
   assert page.locator('article:visible').count()==25
   page.screenshot(path=str(out/f'{tag}-{width}.png'),full_page=True)
  ctx.close()
  print(f'PASS {width}: bilingual stays, home links, atlas IDs, combined filters',flush=True)
 # Verify homepage and itinerary language switches preserve section anchors.
 ctx=br.new_context(viewport={'width':390,'height':844})
 ctx.route('**/*',route)
 page=ctx.new_page()
 for src,dst,section in [('index.html','/en/','discover'),('en/index.html','/','map'),('routes.html','/en/routes.html','japan'),('en/routes.html','/routes.html','malaysia')]:
  page.goto(url.replace('atlas.html',src)+'#'+section,wait_until='domcontentloaded')
  assert page.locator('header a[href="'+dst+'#'+section+'"]').count()==1
  assert page.locator('#'+section).count()==1
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 ctx.close()
 print('PASS bilingual section links',flush=True)
 # Shared access-filter URLs restore selection and survive language changes.
 ctx=br.new_context(viewport={'width':390,'height':844})
 ctx.route('**/*',route)
 page=ctx.new_page()
 page.goto(url+'?status=closed',wait_until='domcontentloaded')
 page.wait_for_function('typeof map !== "undefined" && !!map')
 assert page.locator('#access-select').input_value()=='closed'
 assert page.evaluate('getFilteredMuseums().map(m=>m.id).sort((a,b)=>a-b)') == [62,151,174,178,203,268,295,309,338,404,414,434]
 page.locator('#access-select').evaluate("(el)=>{el.value='verified';el.dispatchEvent(new Event('change'))}")
 assert 'status=verified' in page.url
 assert 'status=verified' in page.locator('a[aria-label="Switch to English"]').get_attribute('href')
 page.reload(wait_until='domcontentloaded')
 assert page.locator('#access-select').input_value()=='verified'
 assert page.locator('#sidebar-header a[href="/routes.html"]').count()==1
 page.locator('button[aria-label="清除核验状态筛选"]').evaluate('(el)=>el.click()')
 assert page.locator('#access-select').input_value()=='all'
 assert 'status=' not in page.url and 'access=' not in page.url
 ctx.close()
 print('PASS shareable access filter',flush=True)
 # All 17 archived essays linked from the homepage, plus the prison brew essay.
 ctx=br.new_context(viewport={'width':1440,'height':900})
 ctx.route('**/*',route)
 page=ctx.new_page()
 ESSAYS=[('history',4,'阿尔卡特兹岛'),('history',10,'约翰·霍华德'),('history',13,'安哥拉监狱'),
   ('history',25,'科斯特勒'),('history',27,'霍姆斯堡监狱'),('history',29,'半山芭监狱'),
   ('history',31,'饮马塘监狱'),('history',35,'Happy Jail'),('history',36,'帕拉杰诺夫'),
   ('travel',1,'青海'),('travel',3,'安徽'),('travel',4,'雷马屏'),('travel',5,'北方之星航线'),
   ('travel',6,'二十天打卡了十处监狱博物馆'),('travel',7,'作为自由'),('travel',8,'监狱旅游'),
   ('travel',9,'喻家碥'),('history',12,'Pruno')]
 for panel,article,needle in ESSAYS:
  page.goto(url+'?panel='+panel+'&article='+str(article),wait_until='domcontentloaded')
  page.locator('.ha-overlay').wait_for(timeout=15000)
  text=page.locator('.ha-overlay').inner_text()
  assert needle in text, (panel,article)
  if (panel,article)==('history',4):
   assert page.locator('.ha-overlay .ha-essay-link').get_attribute('href')=='/essays/occupation-of-alcatraz.html'
  if (panel,article)==('travel',1):
   assert page.locator('.ha-overlay .ha-essay-link').get_attribute('href')=='/essays/qinghai-prison-road-trip.html'
  assert len(text)>200, (panel,article,'empty body')
  for img in page.locator('.ha-overlay img').all():
   src=img.get_attribute('src')
   if src.startswith('http'): continue  # Older essays reference the external PRISON ART image host.
   img.evaluate("(img)=>{img.loading='eager'}")
   page.wait_for_function("src=>Array.from(document.images).some(i=>i.getAttribute('src')===src && i.complete && i.naturalWidth>0)",arg=src,timeout=15000)
   assert img.evaluate('(img)=>img.naturalWidth>0'), (panel,article,src)
  page.locator('.ha-overlay-back').first.click()
  assert page.locator('.ha-overlay').count()==0
 ctx.close()
 print('PASS article deep links',flush=True)
 # Compare local cold navigations under the same network policy.
 for path in ('index.html','atlas.html','en/atlas.html','places.html','en/places.html'):
  page=br.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
  page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url.rsplit('/',1)[0]+'/') else r.abort())
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.on('console',lambda msg: errors.append(msg.text) if msg.type=='error' and 'ERR_FAILED' not in msg.text else None)
  page.add_init_script("""window.layoutShifts=0;
   new PerformanceObserver(list=>list.getEntries().forEach(e=>{
     if(!e.hadRecentInput) window.layoutShifts+=e.value
   })).observe({type:'layout-shift',buffered:true})""")
  page.goto(url.replace('atlas.html',path),wait_until='load')
  page.wait_for_timeout(1500)
  metrics=page.evaluate("""() => {
   const nav=performance.getEntriesByType('navigation')[0];
   const resources=performance.getEntriesByType('resource').filter(e=>e.name.startsWith(location.origin+'/'));
   return {loadMs:Math.round(nav.loadEventEnd),html:nav.encodedBodySize,
     images:resources.filter(e=>e.initiatorType==='img'||/\\.(webp|jpg|png)$/.test(e.name)).reduce((s,e)=>s+e.encodedBodySize,0),
     shifts:window.layoutShifts,markers:document.querySelectorAll('.leaflet-marker-icon').length}
  }""")
  print('MOBILE_SAMPLE',path,metrics,'errors',errors[:2],flush=True)
  if path.endswith('places.html'):
   page.locator('#region-index a[href="#region-europe"]').click()
   page.locator('#region-europe .region-return').click()
   assert page.url.endswith('#region-index')
  page.close()
 br.close()
print('ALL PASSED',flush=True)


