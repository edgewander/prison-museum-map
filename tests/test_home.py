"""Prison Planet V2 homepage regression: logo, sections, hero slideshow, responsive layout."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, os

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
out = Path('screenshots')
out.mkdir(exist_ok=True)

VIEWPORTS = [(1440, 900), (768, 1024), (390, 844), (320, 568)]
EDITIONS = {
    'index.html': {
        'lang': 'zh-CN',
        'headline': '监狱，可以这么玩。',
        'labels': ['监狱可以这么玩', '当监狱不再是监狱', '消失的监狱',
                   '吃在监狱', '住在监狱', '监狱博物馆', '高墙内外的故事',
                   '跟着监狱去旅行', '世界监狱博物馆地图', '把一段经历带回家'],
        'switch': 'en.html',
        'tag': 'zh',
    },
    'en.html': {
        'lang': 'en',
        'headline': 'Prisons, can be this fun.',
        'labels': ['Ways to play', 'Prisons reimagined', 'Vanished prisons',
                   'Eating in prison', 'Staying in prison', 'Prison museums',
                   'Stories behind the walls', 'Journeys',
                   'World prison museums map', 'Take a story home'],
        'switch': 'index.html',
        'tag': 'en',
    },
}
SECTION_IDS = ['discover', 'reimagined', 'heritage', 'eat', 'stay',
               'museums', 'stories', 'routes', 'map', 'merch']
# All 17 archived PRISON ART essays, grouped under their relevant homepage category.
ESSAY_LINKS = {
    'discover': [13, 35],
    'heritage': [27, 29, 31],
    'museums': [4],
    'stories': [10, 36, 25],
    'routes': [7, 8, 1, 3, 4, 5, 6, 9],
}

def mock_route(r):
    u = r.request.url
    if 'unpkg.com/leaflet@1.9.4/dist/leaflet.js' in u:
        r.fulfill(path='/tmp/map-leaflet.js', content_type='application/javascript')
    elif 'unpkg.com/leaflet@1.9.4/dist/leaflet.css' in u:
        r.fulfill(path='/tmp/map-leaflet.css', content_type='text/css')
    elif 'giscus.app/client.js' in u or 'html2canvas' in u:
        r.fulfill(body='', content_type='application/javascript')
    elif 'tile.openstreetmap.org/' in u:
        r.abort()
    else:
        r.continue_()

with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, executable_path=os.environ.get('CHROMIUM_PATH'),
                            args=['--no-sandbox', '--ignore-certificate-errors'])

    for page_name, spec in EDITIONS.items():
        for width, height in VIEWPORTS:
            ctx = br.new_context(viewport={'width': width, 'height': height},
                                 device_scale_factor=1, is_mobile=width < 769,
                                 has_touch=width < 769, ignore_https_errors=True)
            ctx.route('**/*', mock_route)
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base + '/' + page_name, wait_until='domcontentloaded', timeout=20000)
            assert page.locator('html').get_attribute('lang') == spec['lang']

            # No horizontal overflow, even at 320px.
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), \
                f'{page_name} {width}: horizontal overflow'

            # Real logo appears once in the header only; no duplicate in the hero, no PP monogram.
            assert page.locator('.brand-mark').count() == 0, 'PP placeholder still present'
            assert page.locator('header .brand-logo').count() == 1
            assert page.locator('.hero-logo').count() == 0, 'duplicate hero logo still present'
            assert page.locator('header .brand-logo, .hero .hero-logo').count() == 1
            info = page.locator('header .brand-logo').evaluate("""(img)=>({
                ok: img.complete && img.naturalWidth > 0,
                ratio: img.naturalWidth / img.naturalHeight,
                fit: getComputedStyle(img).objectFit
            })""")
            assert info['ok'], f'{page_name}: header logo failed to load'
            assert abs(info['ratio'] - 1.5) < 0.01, f'header logo: unexpected ratio {info["ratio"]}'
            assert info['fit'] == 'contain', 'header logo must not be cropped'

            # First screen presents the header logo, headline and three-photo slideshow.
            assert page.locator('.hero h1').text_content() == spec['headline']
            assert page.locator('.hero-copy .eyebrow').count() == 0, f'{page_name}: hero eyebrow should be removed'
            assert page.locator('.hero-slogan').text_content().strip() == 'Make Prison Tourism Great Again!'
            page.wait_for_function("""()=>{
                const m=document.querySelector('.hero-measure'), s=document.querySelector('.hero-slogan');
                return m && s && Math.abs(m.getBoundingClientRect().width - s.getBoundingClientRect().width) <= 2;
            }""", timeout=10000)
            hero = page.evaluate("""() => {
                const r = s => document.querySelector(s).getBoundingClientRect();
                return {logo: r('header .brand-logo'), title: r('.hero h1'), photo: r('.hero-slider')};
            }""")
            assert hero['logo']['top'] < height and hero['logo']['bottom'] > 0
            assert hero['title']['top'] < height and hero['title']['bottom'] > 0
            assert hero['photo']['top'] < height * 1.2
            if width <= 980:
                assert hero['photo']['top'] >= hero['title']['bottom'] - 1, \
                    f'{page_name} {width}: hero should stack in one column'
            assert page.locator('.hero-slider img').count() == 3
            assert page.locator('.slider-dots button').count() == 3
            assert page.locator('.hero-slider img.on').count() == 1
            assert page.locator('.hero-actions').count() == 0, 'hero CTA should be removed'
            first_caption = page.locator('#slide-place').inner_text()
            page.locator('.slider-dots button').nth(1).click()
            assert page.locator('#slide-place').inner_text() != first_caption, 'slideshow caption did not change'
            assert page.locator('.hero-slider img.on').get_attribute('src') == 'cebu-jail.webp'
            page.locator('.slider-dots button').nth(0).click()

            # Sections in the approved order, with exact titles and quick index.
            headings = page.locator('main section[id] .section-head h2').all_inner_texts()
            assert headings == spec['labels'], (page_name, headings)
            section_ids = page.locator('main section[id]').evaluate_all('(els)=>els.map(e=>e.id)')
            assert section_ids == SECTION_IDS, (page_name, section_ids)
            assert section_ids.index('reimagined') < section_ids.index('stories'), 'reimagined must be promoted'
            assert section_ids.index('heritage') < section_ids.index('stories'), 'vanished prisons must be promoted'
            assert section_ids.index('map') > section_ids.index('routes'), 'map must come after journeys'
            assert section_ids.index('merch') > section_ids.index('map'), 'prison-made must be the final section'
            expected_map = '世界监狱博物馆地图' if spec['lang'] == 'zh-CN' else 'World prison museums map'
            assert page.locator('#map-title').inner_text() == expected_map, 'map title must name prison museums'
            assert '世界监狱地图' not in page.locator('main').inner_text(), 'short map title still present'
            assert '寻找历史上的监狱' not in page.locator('main').inner_text(), 'old heritage title still present'
            assert page.locator('#eat a[href*="article=12"]').count() == 1, 'prison brew essay missing'
            assert page.locator('#routes .route-notes .brief').count() == 5
            assert page.locator('#routes a[href*="panel=travel&article=5"]').count() >= 1
            assert page.locator('#routes a[href*="panel=travel&article=6"]').count() >= 1
            for section, ids in ESSAY_LINKS.items():
                for article_id in ids:
                    assert page.locator(f'#{section} a[href*="article={article_id}"]').count() >= 1, \
                        f'{page_name}: essay {article_id} missing from #{section}'
            # PRISON ART merchandise: compact entry card, categories open in a dialog.
            cats = ['服装', '手机壳', '台历', '器物·摆件'] if spec['lang'] == 'zh-CN' else \
                   ['Apparel', 'Phone cases', 'Desk calendar', 'Objects & ornaments']
            assert page.locator('#merch .merch-shop').count() == 0, 'gallery should not sit inline'
            assert page.locator('#merch .merch-thumb').count() == 0, 'thumbnails should be hidden until opened'
            assert page.locator('#merch-panel').is_hidden(), 'merch panel should start closed'
            assert page.locator('#merch-shop a').count() == 0 and page.locator('#merch-panel a').count() == 0
            assert '前往狱望主站' not in page.locator('#merch').inner_text()
            assert '与「玩转监狱」同源' not in page.locator('#merch').inner_text()
            assert page.locator('#merch .merch-entry-thumbs img').count() == 4
            expected_more = '查看更多' if spec['lang'] == 'zh-CN' else 'More'
            assert page.locator('#merch-open').inner_text().strip() == expected_more
            page.locator('#merch-open').scroll_into_view_if_needed()
            page.locator('#merch-open').click()
            assert page.locator('#merch-panel').is_visible(), 'merch panel did not open'
            assert page.locator('#merch-panel .merch-cat h4').evaluate_all(
                '(els)=>els.map(e=>e.firstChild.textContent.trim())') == cats, 'merch categories mismatch'
            assert page.locator('#merch-panel .merch-cat h4 span').all_inner_texts() == ['5', '8', '5', '5']
            assert page.locator('#merch-panel .merch-thumb').count() == 23, 'expected 23 merch thumbnails'
            for idx in (0, 5, 13, 18):
                img = page.locator('#merch-panel .merch-thumb img').nth(idx)
                img.scroll_into_view_if_needed()
                img.evaluate("(img)=>{img.loading='eager'}")
                src = img.get_attribute('src')
                page.wait_for_function(
                    """src=>Array.from(document.images).some(i=>i.getAttribute('src')===src && i.complete && i.naturalWidth>0)""",
                    arg=src, timeout=15000)
            page.locator('#merch-panel .merch-thumb').first.scroll_into_view_if_needed()
            page.locator('#merch-panel .merch-thumb').first.click()
            assert page.locator('.merch-lightbox').is_visible(), 'merch lightbox did not open'
            page.keyboard.press('Escape')
            assert not page.locator('.merch-lightbox').is_visible(), 'merch lightbox did not close'
            assert page.locator('#merch-panel').is_visible(), 'panel should stay open after lightbox closes'
            page.keyboard.press('Escape')
            assert page.locator('#merch-panel').is_hidden(), 'merch panel did not close'
            footer_text = page.locator('footer').inner_text()
            if spec['lang'] == 'zh-CN':
                assert '狱望发起的监狱主题旅行项目。' in footer_text
                assert '一个由狱望 PRISON ART 发起' not in footer_text
            index_links = page.locator('.theme-index a').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert index_links == ['#' + i for i in SECTION_IDS], (page_name, index_links)
            header_links = page.locator('.site-header nav a').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert header_links == ['#' + i for i in SECTION_IDS], (page_name, header_links)

            # Shared content registry: one destination can belong to several sections.
            shared = page.evaluate('()=>window.PRISON_SHARED')
            assert shared and shared['places']['55']['sections'] == ['heritage', 'eat'], (page_name, 'Pudu shared tags missing')
            assert page.locator('#eat [data-shared-id="55"]').count() == 1
            assert page.locator('#heritage [data-shared-id="55"]').count() == 1
            main_text = page.locator('main').inner_text()
            for banned in ('同属', 'Also in:', '地点档案 #', 'Place record #', '展开全部', '上传的监狱', 'Uploaded photographs', 'gallery-label',
                           '狱望长文', '狱望原文', '读全文', '还有这些', '全部亲历长文', '全部住宿',
                           'PRISON ART essays', 'Original Chinese ↗', 'Read the essay', 'Read the full', 'All first-hand', 'All stays'):
                assert banned not in main_text, (page_name, 'low-end label still present', banned)
            # Explanatory one-liners under section titles are removed site-wide (editorial sections).
            for sec in ('discover', 'reimagined', 'heritage', 'eat', 'stay', 'museums', 'stories', 'routes'):
                assert page.locator(f'#{sec} .section-head > p').count() == 0, (page_name, sec, 'explanatory standfirst still present')
            if spec['lang'] == 'zh-CN':
                assert '不必把整趟旅行变成监狱打卡' not in main_text
                for gone in ('从牢房到文化空间', '建筑、消失的监狱，以及需要认真面对的历史记忆', '狱中餐食、旧监狱里的餐厅',
                             '把一夜交给旧牢房', '从殖民时期旧址到现代记忆场馆', '循着文学、艺术与人的故事',
                             'English stays guide', '全球 24 处旧监狱住宿指南', '旧监狱里的特别住宿'):
                    assert gone not in main_text, ('zh copy should be removed', gone)
                assert '24 处由旧监狱改造的酒店与旅舍' in main_text
                assert page.locator('#routes .route-notes h3').inner_text().strip() == '线路推荐'
                assert page.locator('#routes .route-notes .more-line b').inner_text().strip() == '更多游记'
                assert page.locator('#stay .more-line b').inner_text().strip() == '更多'
                route_note_text = page.locator('#routes .route-notes').inner_text()
                for title in ('俄罗斯暗黑之旅', '东南亚监狱旅游流水账', '五嶽归来不看山，青海归来不看狱', '安徽监狱旅游线路提要', '雷马屏及大堡走访简报'):
                    assert title in route_note_text, ('route card missing', title)
                for a in page.locator('#routes .route-notes .brief .card-meta a').all():
                    assert a.inner_text().strip() == '全文 ↗', ('route card link label', a.inner_text())
                assert page.locator('#routes .route-notes .brief .card-meta a').count() == 5
                assert page.locator('#routes a[href*="prison-art.cn"]').count() == 0, 'outbound original-article links should be removed'
                route_more = page.locator('#routes .route-notes .more-line').inner_text()
                for title in ('作为旅游主题的监狱', '监狱旅游开发初探', '监狱游记：喻井'):
                    assert title in route_more
                for moved in ('五嶽归来不看山，青海归来不看狱', '安徽监狱旅游线路提要', '雷马屏及大堡走访简报', '俄罗斯暗黑之旅', '东南亚监狱旅游流水账'):
                    assert moved not in route_more, ('route titles belong to the route cards, not the notes list', moved)
                assert page.locator('a[href*="stays-en.html"]').count() == 0, 'English stays guide should not appear on the Chinese page'
            else:
                assert 'Discover the new lives of former prisons' not in main_text
                assert 'Architecture, prisons that disappeared' not in main_text
                assert 'Prison meals, restaurants inside former prisons' not in main_text
                assert 'Spend a night behind old walls' not in main_text
                assert 'From colonial sites to museums of memory' not in main_text
                assert 'Follow literature, art and personal histories' not in main_text
                assert page.locator('#routes .route-notes h3').inner_text().strip() == 'Recommended routes'
                assert page.locator('#routes .route-notes .more-line b').inner_text().strip() == 'More travel notes'
                assert page.locator('#routes .route-notes .brief .card-meta a').count() == 5
                assert page.locator('#routes .route-notes .brief .card-meta a').first.inner_text().strip() == 'Full text ↗'
                assert page.locator('a[href*="stays.html"]').count() == 0, 'Chinese stays guide should not appear on the English page'
            assert page.locator('.gallery-label').count() == 0
            # Map links are represented by an icon rather than verbose place-record text.
            assert page.locator('main a.map-link').count() >= 12
            assert page.locator('main a.map-link[href*="museum="]').count() >= 12
            assert page.locator('#discover a.map-link').count() == 2
            if spec['lang'] == 'zh-CN':
                assert page.locator('#merch a.map-link').count() == 2
                assert page.locator('#stay [data-shared-cards="stay"] .brief-photo').count() == 6
            assert page.locator('#stay .photo-card').count() == 12
            assert page.locator('#museums .photo-card').count() == 12
            assert page.locator('#stay .gallery-expand').count() == 1
            assert page.locator('#stay .gallery-expand').inner_text().strip() == expected_more
            if width == 1440 and page_name == 'index.html':
                page.locator('#stay .gallery-expand').click()
                assert page.locator('#stay .photo-card').count() == 21
                assert page.locator('#stay .gallery-expand').inner_text().strip() == '收起'
                page.locator('#stay .gallery-expand').click()
                assert page.locator('#stay .photo-card').count() == 12
            for anchor in page.locator('a[href^="#"]').all():
                target = anchor.get_attribute('href')[1:]
                assert page.locator('#' + target).count() == 1, f'{page_name}: broken anchor #{target}'

            # Every photograph loads and none is stretched.
            for img in page.locator('main img').all():
                img.scroll_into_view_if_needed()
                img.evaluate("(img)=>{img.loading='eager'}")
                src = img.get_attribute('src')
                page.wait_for_function(
                    """src=>Array.from(document.images).some(i=>i.getAttribute('src')===src && i.complete && i.naturalWidth>0)""",
                    arg=src, timeout=15000)
                assert img.evaluate('(img)=>img.naturalWidth>0'), src
                assert img.evaluate('(img)=>getComputedStyle(img).objectFit') != 'fill', src

            # Embedded atlas is non-interactive by default and can be activated.
            page.locator('#map').scroll_into_view_if_needed()
            frame = page.frame_locator('#map-preview')
            frame.locator('.leaflet-container').wait_for(timeout=20000)
            valid_ids = set(frame.locator('#map').evaluate('(el)=>Object.keys(ATLAS_EN).map(Number)'))
            linked_ids = page.evaluate("""Array.from(document.querySelectorAll('a[href*="museum="]'))
                .map(a=>Number(new URL(a.href).searchParams.get('museum')))""")
            assert linked_ids and set(linked_ids) <= valid_ids, 'invalid museum deep link'
            assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents') == 'none'
            page.locator('#map-toggle').click()
            assert page.locator('#map-toggle').get_attribute('aria-pressed') == 'true'
            assert page.locator('#map-preview').evaluate('(el)=>getComputedStyle(el).pointerEvents') == 'auto'
            page.locator('#map-toggle').click()
            assert page.locator('#map-toggle').get_attribute('aria-pressed') == 'false'

            # Language switch keeps the current section anchor.
            assert page.locator('header a[href="' + spec['switch'] + '"]').count() == 1
            page.goto(base + '/' + page_name + '#discover', wait_until='domcontentloaded')
            assert page.locator('header a[href="' + spec['switch'] + '#discover"]').count() == 1
            assert not errors, (page_name, width, errors)

            if width == 1440:
                page.screenshot(path=str(out / f'{spec["tag"]}-desktop-1440.png'), full_page=True)
                page.evaluate('window.scrollTo(0,0)')
                page.wait_for_timeout(300)
                page.screenshot(path=str(out / f'{spec["tag"]}-desktop-1440-hero.png'))
            if width in (390, 320):
                page.evaluate('window.scrollTo(0,0)')
                page.wait_for_timeout(300)
                page.screenshot(path=str(out / f'{spec["tag"]}-mobile-{width}.png'), full_page=True)
            ctx.close()
            print(f'PASS {page_name} {width}x{height}: logo, sections, slideshow, images, map, language switch', flush=True)
    br.close()
print('V2 HOME ALL PASSED', flush=True)
