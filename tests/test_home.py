"""Prison Planet V2 homepage regression: logo, sections, hero slideshow, responsive layout."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, os, json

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
        'labels': ['监狱的另一面', '世界监狱建筑演变史', '透过监狱看世界', '博物馆与文化空间', '住在监狱',
                   '吃在监狱', '消失的监狱',
                   '世界监狱博物馆地图', '监狱文创&纪念品'],
        'switch': '/en/',
        'tag': 'zh',
    },
    'en/index.html': {
        'lang': 'en',
        'headline': 'Prisons, can be this fun.',
        'labels': ['The Other Side of Prison', 'The Evolution of Prison Architecture', 'Through Prisons, Discover the World',
                   'Museums & cultural spaces', 'Staying in prison', 'Eat in a prison', 'Vanished prisons',
                   'World prison museums map',
                   'Prison creative goods & souvenirs'],
        'switch': '/',
        'tag': 'en',
    },
}
SECTION_IDS = ['discover', 'architecture', 'routes', 'museums', 'stay', 'eat', 'heritage',
               'map', 'merch']
# All 17 archived PRISON ART essays now live at standalone /essays/<slug>.html pages.
ESSAY_LINKS = {
    'heritage': ['holmesburg-prison', 'pudu-prison-mural', 'yinmatang-prison'],
    'museums': ['occupation-of-alcatraz'],
    'routes': ['prisons-as-tourism', 'prison-tourism-development', 'qinghai-prison-road-trip',
               'anhui-prison-route', 'leimaping-dabao-field-notes', 'russia-dark-tour',
               'southeast-asia-prison-trip', 'yujing-surface-prison-travel'],
}
PURPOSES = ['all', 'museum', 'heritage', 'merch', 'stay', 'eat', 'other']

def mock_route(r):
    u = r.request.url
    if 'giscus.app/client.js' in u:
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
                                 has_touch=width < 769, ignore_https_errors=True,
                                 reduced_motion='reduce')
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
            if width <= 700:
                assert page.locator('.slider-dots button').evaluate_all('(bs)=>bs.every(b=>b.offsetWidth>=44 && b.offsetHeight>=44)')
                assert page.locator('.home-search .purpose-chip').evaluate_all('(bs)=>bs.every(b=>b.offsetHeight>=40)')
            assert page.locator('.hero-slider img').evaluate_all('(imgs)=>imgs.every(i=>i.srcset.includes("480w"))')
            assert page.locator('.hero-slider img.on').count() == 1
            # Load performance: preloaded high-priority LCP hero, lazy secondary slides,
            # explicit dimensions on every image, and deferred iframe initialization.
            assert page.locator('link[rel="preload"][as="image"][fetchpriority="high"]').count() == 1
            assert 'rodeo-hero-opt.webp' in page.locator('link[rel="preload"][as="image"]').get_attribute('href')
            assert page.locator('.hero-slider img.on').get_attribute('fetchpriority') == 'high'
            assert page.locator('.hero-slider img:not(.on)').evaluate_all('(els)=>els.every(e=>e.loading==="lazy")')
            assert page.locator('main img:not([width]):not([height])').count() == 0
            for fid in ('architecture-map', 'map-preview'):
                assert page.locator('#' + fid).get_attribute('data-src'), (fid, 'deferred iframe src missing')
                assert not page.locator('#' + fid).get_attribute('src'), (fid, 'iframe should not load on initial paint')
            assert page.locator('main img').evaluate_all(
                '(els)=>els.every(e=>/\\.webp($|\\?)/i.test(e.getAttribute("src")||""))'), \
                'homepage thumbnails should all be WebP'
            assert page.locator('.hero-actions').count() == 0, 'hero CTA should be removed'
            first_caption = page.locator('#slide-place').inner_text()
            slide_link = page.locator('#hero-link')
            assert slide_link.count() == 1, 'hero photo needs a detail entry link'
            assert slide_link.get_attribute('href') == ('/places/angola-prison-rodeo.html' if spec['lang'] == 'zh-CN' else '/en/places/angola-prison-rodeo.html')
            assert page.locator('#slide-link').count() == 0, 'hero CTA copy should be removed'
            page.locator('.slider-dots button').nth(1).click()
            assert page.locator('#slide-place').inner_text() != first_caption, 'slideshow caption did not change'
            assert slide_link.get_attribute('href') == '/essays/cebu-prison-dancing.html', 'slide 2 should open the story'
            assert page.locator('.hero-slider img.on').get_attribute('src').lstrip('/') == 'cebu-jail-opt.webp'
            page.locator('.slider-dots button').nth(0).click()
            assert slide_link.get_attribute('href') == ('/places/angola-prison-rodeo.html' if spec['lang'] == 'zh-CN' else '/en/places/angola-prison-rodeo.html')

            # Sections in the approved order, with exact titles and quick index.
            headings = page.locator('main section[id] .section-head h2').all_inner_texts()
            assert headings == spec['labels'], (page_name, headings)
            section_ids = page.locator('main section[id]').evaluate_all('(els)=>els.map(e=>e.id)')
            assert section_ids == SECTION_IDS, (page_name, section_ids)
            assert section_ids.index('architecture') == 1, 'architecture must be the second section'
            assert page.locator('#architecture .architecture-cta').get_attribute('href') == ('/en/architecture.html' if spec['lang']=='en' else '/architecture.html')
            assert section_ids.index('routes') == 2, 'journeys must follow architecture'
            assert section_ids.index('museums') == 3
            assert section_ids.index('stay') == 4 and section_ids.index('eat') == 5, 'stays and food must follow museums'
            assert section_ids.index('heritage') == 6, 'vanished prisons must be the seventh section'
            assert section_ids.index('map') == 7, 'map must be above stories'
            assert section_ids.index('merch') == 8, 'creative goods must be the final section'
            assert page.locator('#essays').count() == 0, 'the Other/Essays band must be gone'
            assert page.locator('#routes .side-more').count() == 1
            routes_more = '更多 ↗' if spec['lang'] == 'zh-CN' else 'More ↗'
            assert page.locator('#routes .section-head a.more-link').inner_text().strip() == routes_more, 'routes entry must use the concise More label'
            assert page.locator('#routes .section-head a.more-link').get_attribute('href') == ('/routes.html' if spec['lang'] == 'zh-CN' else '/en/routes.html')
            assert '游记' not in page.locator('main .section-head h2').all_inner_texts(), 'a second Stories section is back'
            assert 'reimagined' not in section_ids and page.locator('#reimagined').count() == 0
            expected_map = '世界监狱博物馆地图' if spec['lang'] == 'zh-CN' else 'World prison museums map'
            assert page.locator('#map-title').inner_text() == expected_map, 'map title must name prison museums'
            assert '世界监狱地图' not in page.locator('main').inner_text(), 'short map title still present'
            assert '寻找历史上的监狱' not in page.locator('main').inner_text(), 'old heritage title still present'
            assert page.locator('footer a[href="/essays/prison-pruno.html"]').count() == 0, 'prison brew essay should be removed from footer'
            if width == 1440:
                wrap_w = page.locator('.stay-eat-wrap').evaluate('(el)=>el.getBoundingClientRect().width')
                col_w = page.locator('#stay').evaluate('(el)=>el.getBoundingClientRect().width')
                assert col_w >= (wrap_w - 28) / 2 - 2, ('stay/eat column too narrow', wrap_w, col_w)
            assert page.locator('#routes .route-list .route-card:visible').count() == 7
            if width == 1440:
                heights = page.locator('#routes .route-card:visible').evaluate_all('(els)=>els.map(e=>e.getBoundingClientRect().height)')
                assert min(heights) >= 90, ('route card too short / one-line layout', heights)
                assert page.locator('#routes .route-card p:visible').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>0)'), 'description line not rendered'
            assert page.locator('#routes .side-box').count() == 1
            assert page.locator('#routes .side-list li').count() == 8
            # Renamed section and removal of the superseded UK auto-generated route card.
            expected_route_title = '透过监狱看世界' if spec['lang'] == 'zh-CN' else 'Through Prisons, Discover the World'
            assert page.locator('#routes-title').inner_text() == expected_route_title
            assert expected_route_title in page.locator('.theme-index a[href="#routes"]').inner_text()
            assert '沿泰晤士河读司法史' not in page.locator('#routes').inner_text()
            assert page.locator('#routes a[href="/en/routes.html#london"]').count() == 0
            assert 'Royal power and the city jail' not in page.locator('#routes').inner_text()
            uk_new = '/routes/uk-15-days/' if spec['lang'] == 'zh-CN' else '/en/routes/uk-15-days/'
            assert page.locator(f'#routes .route-card[href="{uk_new}"]').count() == 1
            # v4.4: every route card and reading-list item has a second line (title + one-line note).
            assert page.locator('#routes .route-card p:visible').count() == 7, 'each of the 7 route cards needs its one-line description'
            assert page.locator('#routes .side-list small:visible').count() == 8, 'each reading-list item needs its one-line note'
            for route_slug in ('russia-dark-tour', 'southeast-asia-prison-trip'):
                assert page.locator(f'#routes a[href="essays/{route_slug}.html"], #routes a[href="/essays/{route_slug}.html"]').count() >= 1, route_slug
            for section, slugs in ESSAY_LINKS.items():
                for slug in slugs:
                    assert page.locator(f'#{section} a[href="essays/{slug}.html"], #{section} a[href="/essays/{slug}.html"]').count() >= 1, \
                        f'{page_name}: essay {slug} missing from #{section}'
            assert page.locator('a[href*="panel=history"][href*="article="]').count() == 0, 'essays must use standalone URLs'
            assert page.locator('a[href*="panel=travel"][href*="article="]').count() == 0, 'essays must use standalone URLs'

            # Homepage search: destination query + purpose filter over the 295-place atlas index.
            assert page.locator('.home-search #home-search-input').count() == 1
            chip_ids = page.locator('.home-search .purpose-chip').evaluate_all('(els)=>els.map(e=>e.dataset.purpose)')
            assert chip_ids == PURPOSES, (page_name, chip_ids)
            page.locator('#home-search-input').click()
            page.wait_for_selector('#home-search-results:not([hidden])', timeout=5000)
            assert page.locator('.search-popular-chip').count() == 6, 'idle state should suggest destinations'
            page.locator('#home-search-input').fill('英国' if spec['lang'] == 'zh-CN' else 'United Kingdom')
            page.wait_for_timeout(150)
            total_my = page.locator('.search-result').count()
            assert total_my >= 3, (page_name, 'Malaysia search should return several places', total_my)
            page.locator('.purpose-chip[data-purpose="stay"]').click()
            page.wait_for_timeout(150)
            stays = page.locator('.search-result').count()
            assert 0 < stays <= total_my
            detail_prefix = ('/places/', '/stays/') if spec['lang'] == 'zh-CN' else ('/en/places/', '/en/stays/')
            assert page.locator('.search-result[href*="museum="]').count() == 0, 'search should open detail pages, not atlas popups'
            search_hrefs = page.locator('.search-result').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert all(h.startswith(detail_prefix) for h in search_hrefs), (page_name, search_hrefs[:3])
            assert page.locator('.purpose-chip[data-purpose="stay"]').get_attribute('aria-pressed') == 'true'
            href0 = page.locator('.search-result').first.get_attribute('href')
            assert 'lang=en' not in href0, (page_name, href0)
            assert href0.startswith(detail_prefix), (page_name, href0)
            page.locator('#home-search-input').fill('zzzz-no-such-place')
            page.wait_for_timeout(120)
            assert page.locator('.search-result').count() == 0
            assert page.locator('#home-search-status').inner_text() and page.locator('#home-search-results').is_visible()
            page.locator('#home-search-input').fill('')
            page.locator('.purpose-chip[data-purpose="all"]').click()
            page.wait_for_timeout(120)
            page.locator('#home-search-input').press('Escape')
            assert page.locator('#home-search-results').is_hidden(), 'Escape should close search results'
            page.locator('#home-search-input').blur()

            # Share metadata: Open Graph, Twitter card and JSON-LD on the homepage.
            og_image = page.locator('meta[property="og:image"]').get_attribute('content')
            assert og_image == 'https://map.prison-art.cn/assets/share/home.jpg'
            assert page.locator('meta[property="og:title"]').get_attribute('content')
            assert page.locator('meta[property="og:description"]').get_attribute('content')
            assert page.locator('meta[name="twitter:card"]').get_attribute('content') == 'summary_large_image'
            ld = page.locator('script[type="application/ld+json"]').first.text_content()
            ld_data = json.loads(ld)
            assert any(n.get('@type') == 'WebSite' for n in ld_data['@graph']), 'WebSite JSON-LD missing'
            assert page.locator('link[rel="canonical"]').get_attribute('href') == (
                'https://map.prison-art.cn/' if spec['lang'] == 'zh-CN' else 'https://map.prison-art.cn/en/')
            hl = page.locator('link[rel="alternate"][hreflang]').evaluate_all('(els)=>els.map(e=>[e.hreflang,e.getAttribute("href")])')
            assert hl == [['zh-CN', 'https://map.prison-art.cn/'], ['en', 'https://map.prison-art.cn/en/'], ['x-default', 'https://map.prison-art.cn/']], (page_name, hl)
            ld_nodes = ld_data['@graph']
            site_node = next(n for n in ld_nodes if n.get('@type') == 'WebSite')
            assert site_node['url'] == ('https://map.prison-art.cn/' if spec['lang'] == 'zh-CN' else 'https://map.prison-art.cn/en/'), (page_name, site_node)
            assert site_node['potentialAction']['target']['urlTemplate'] == (
                'https://map.prison-art.cn/?q={search_term_string}' if spec['lang'] == 'zh-CN' else 'https://map.prison-art.cn/en/?q={search_term_string}')
            # PRISON ART merchandise: compact entry card, categories open in a dialog.
            cats = ['服装', '手机壳', '台历', '器物·摆件'] if spec['lang'] == 'zh-CN' else \
                   ['Apparel', 'Phone cases', 'Desk calendar', 'Objects & ornaments']
            assert page.locator('#merch .merch-shop').count() == 0, 'gallery should not sit inline'
            assert page.locator('#merch .merch-thumb').count() == 0, 'thumbnails should be hidden until opened'
            assert page.locator('#merch-panel').is_hidden(), 'merch panel should start closed'
            assert page.locator('#merch .merch-cat-card').count() == 4, 'four merchandise category cards expected'
            cat_cards = page.locator('#merch a.merch-cat-card')
            prefix = '/en/' if spec['lang'] == 'en' else '/'
            assert cat_cards.count() == 3, 'SANTA FU, CAPIC and Eastern State cards expected'
            assert cat_cards.nth(0).get_attribute('href') == prefix + 'merch/santa-fu/'
            assert cat_cards.nth(1).get_attribute('href') == prefix + 'places/capic-prison-products-shop.html'
            assert cat_cards.nth(2).get_attribute('href') == prefix + 'places/eastern-state-penitentiary.html'
            assert page.locator('#merch .merch-cat-card.merch-entry').count() == 1
            assert '前往狱望主站' not in page.locator('#merch').inner_text()
            assert '与「玩转监狱」同源' not in page.locator('#merch').inner_text()
            assert page.locator('#merch .merch-entry-thumbs img').count() == 4
            expected_more = '更多 ↗' if spec['lang'] == 'zh-CN' else 'More ↗'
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
            for noise in ('监狱私酿，走一个？', '半山芭旧大门与牛角包', '舌尖上的监狱', '全部地点目录', '狱望 · PRISON ART',
                          '以上是主题行程建议', 'Prison hooch, anyone?', 'All 364 places', 'Suggested durations are editorial estimates'):
                assert noise not in footer_text, ('footer noise still present', noise)
            if spec['lang'] == 'zh-CN':
                assert '狱望发起的监狱主题旅行项目。' in footer_text
                assert '一个由狱望 PRISON ART 发起' not in footer_text
            index_links = page.locator('.theme-index.catalog-band a').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert index_links == ['#' + i for i in SECTION_IDS], (page_name, index_links)
            anchor_links = page.locator('.anchor-bar a').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert anchor_links == ['#' + i for i in SECTION_IDS], (page_name, anchor_links)
            assert page.locator('.site-header nav').count() == 0, 'header nav must be replaced by the directory band'
            page.evaluate('window.scrollTo(0, 0)')
            page.wait_for_timeout(120)
            assert page.locator('.anchor-bar').get_attribute('class').find('show') < 0, 'anchor bar should start hidden'
            page.evaluate('window.scrollTo(0, document.querySelector("#catalog-band").getBoundingClientRect().bottom + window.scrollY + 200)')
            page.wait_for_timeout(150)
            assert page.locator('.anchor-bar.show').count() == 1, 'anchor bar should appear after the directory band'
            assert page.evaluate('parseInt(getComputedStyle(document.querySelector(".anchor-bar")).top) === document.querySelector(".site-header").offsetHeight')
            page.evaluate('window.scrollTo(0, 0)')
            page.wait_for_timeout(120)
            assert page.locator('.anchor-bar.show').count() == 0

            # Shared content registry: one destination can belong to several sections.
            shared = page.evaluate('()=>window.PRISON_SHARED')
            assert shared and shared['places']['55']['sections'] == ['heritage', 'eat'], (page_name, 'Pudu shared tags missing')
            assert page.locator('#eat [data-shared-id="55"]').count() == 1
            assert page.locator('#heritage [data-shared-id="55"]').count() == 1

            # Vanished prisons: interactive before/after comparison for Pudu Prison.
            assert page.locator('#heritage .gone-compare').count() == 1
            assert page.locator('#heritage .gone-frame img').count() == 2
            assert page.locator('#heritage .gone-more a').count() == 3
            assert '当监狱不再是监狱' not in page.locator('main').inner_text()
            assert '把一段经历带回家' not in page.locator('main').inner_text()
            assert '去过一座监狱，带走的不只是照片' not in page.locator('main').inner_text()
            assert page.locator('#heritage .gone-copy h3').inner_text().strip() == (
                '消失在购物中心里的半山芭监狱' if spec['lang'] == 'zh-CN' else 'Pudu Prison, gone beneath a shopping mall')
            assert page.locator('#heritage [href*="creativecommons.org/licenses/by-sa/3.0"]').count() == 1
            gone = page.locator('#heritage .gone-frame')
            clip_before = gone.evaluate('(el)=>getComputedStyle(el).getPropertyValue("--gone").trim()')
            assert clip_before == '56%', clip_before
            rng = page.locator('#heritage .gone-range')
            assert rng.evaluate('(el)=>getComputedStyle(el).touchAction') == 'none', 'touch drag must not scroll the page'
            assert rng.input_value() == '56'
            rng.focus()
            page.keyboard.press('ArrowLeft')
            assert rng.input_value() == '55'
            assert gone.evaluate('(el)=>getComputedStyle(el).getPropertyValue("--gone").trim()') == '55%'
            page.keyboard.press('End')
            assert rng.input_value() == '100'
            assert gone.evaluate('(el)=>getComputedStyle(el).getPropertyValue("--gone").trim()') == '100%'
            page.keyboard.press('Home')
            assert rng.input_value() == '0'
            main_text = page.locator('main').inner_text()
            for banned in ('同属', 'Also in:', '地点档案 #', 'Place record #', '展开全部', '上传的监狱', 'Uploaded photographs', 'gallery-label',
                           '狱望长文', '狱望原文', '读全文', '还有这些', '全部亲历长文', '全部住宿',
                           'PRISON ART essays', 'Original Chinese ↗', 'Read the essay', 'Read the full', 'All first-hand', 'All stays'):
                assert banned not in main_text, (page_name, 'low-end label still present', banned)
            # Section-level standfirsts stay removed; per-article one-liners are required (v4.4).
            assert page.locator('#routes .route-card p:visible').count() == 7, (page_name, 'route card description missing')
            assert page.locator('#routes .side-list small').count() == 8, (page_name, 'side-list description missing')
            assert page.locator('#heritage .gone-copy > p:not(.eyebrow):not(.gone-credit):not(.gone-hint)').count() == 0, (page_name, 'Pudu explanatory paragraph should be removed')
            for sec in ('discover', 'museums', 'stay', 'eat', 'routes', 'heritage'):
                assert page.locator(f'#{sec} .section-head > p').count() == 0, (page_name, sec, 'explanatory standfirst still present')
            if spec['lang'] == 'zh-CN':
                assert '不必把整趟旅行变成监狱打卡' not in main_text
                for gone in ('从牢房到文化空间', '建筑、消失的监狱，以及需要认真面对的历史记忆', '狱中餐食、旧监狱里的餐厅',
                             '把一夜交给旧牢房', '从殖民时期旧址到现代记忆场馆', '循着文学、艺术与人的故事',
                             'English stays guide', '全球 24 处旧监狱住宿指南', '旧监狱里的特别住宿'):
                    assert gone not in main_text, ('zh copy should be removed', gone)
                assert page.locator('#stay .brief:visible').count() == 6
                assert page.locator('#eat .photo-card:visible').count() == 6
                for banned_v4 in ('查看这处体验', '高墙内外', '走过高墙以后', '下一站，在哪里',
                                  '约 1000 种', '23 件', '364 处', '全部线路', '全部故事', '五处今昔对比'):
                    assert banned_v4 not in main_text, ('v4 copy should be removed', banned_v4)
                assert page.locator('#discover .exp-card strong').first.inner_text().strip() == '安哥拉监狱牛仔竞技'
                assert page.locator('#merch .merch-cat-card strong').first.inner_text().strip() == '德国 · SANTA FU'
                assert page.locator('.map-frame').evaluate('(el)=>getComputedStyle(el).backgroundColor') == 'rgba(0, 0, 0, 0)'
                assert page.locator('#routes .side-box h3').all_inner_texts() == ['游记']
                assert page.locator('#stay .more-line b').inner_text().strip() == '更多'
                route_note_text = page.locator('#routes').inner_text()
                for title in ('俄罗斯暗黑之旅', '东南亚监狱旅游流水账', '五嶽归来不看山，青海归来不看狱', '安徽监狱旅游线路提要', '雷马屏及大堡走访简报',
                              '作为旅游主题的监狱', '监狱旅游开发初探', '监狱游记：喻井'):
                    assert title in route_note_text, ('route essay missing', title)
                assert page.locator('#routes a[href*="prison-art.cn"]').count() == 0, 'outbound original-article links should be removed'
                assert page.locator('a[href*="stays-en.html"]').count() == 0, 'legacy English stays URL should not appear on the Chinese page'
            else:
                assert 'Discover the new lives of former prisons' not in main_text
                assert 'Architecture, prisons that disappeared' not in main_text
                assert 'Prison meals, restaurants inside former prisons' not in main_text
                assert 'Spend a night behind old walls' not in main_text
                assert 'From colonial sites to museums of memory' not in main_text
                assert 'Follow literature, art and personal histories' not in main_text
                assert page.locator('#routes .side-box h3').all_inner_texts() == ['Stories']
                assert page.locator('a[href="/stays.html"]').count() == 0, 'Chinese stays guide should not appear on the English page'
                assert page.locator('#stay .brief:visible').count() + page.locator('#stay .photo-card:visible').count() == 6
                assert page.locator('#eat .photo-card:visible').count() == 6
                assert page.locator('#discover .exp-card strong').first.inner_text().strip() == 'Angola Prison Rodeo'
                assert page.locator('#merch .merch-cat-card strong').first.inner_text().strip() == 'Germany · SANTA FU'
                for banned_v4 in ('See this experience', 'Stories behind the walls', 'Where to next?', 'All 364 places'):
                    assert banned_v4 not in main_text, ('v4 copy should be removed', banned_v4)
            assert page.locator('.gallery-label').count() == 0
            # Map links are the secondary entry (icon); primary clicks open the standalone place pages.
            map_links = page.locator('main a.map-link').count()
            assert map_links == page.locator('main a.map-link[href*="museum="]').count()
            assert map_links >= 3
            assert page.locator('#discover a.map-link').count() == 0, 'featured cards should open detail pages'
            assert page.locator('#merch a.map-link').count() == 0, 'merch cards should open detail pages'
            assert page.locator('#discover .exp-card').count() == 6
            assert page.locator('#discover .exp-card-big').count() == 2
            if width >= 1021:
                bigs = page.locator('#discover .exp-card-big').evaluate_all('(els)=>els.map(e=>Math.round(e.getBoundingClientRect().width))')
                assert bigs[0] > bigs[1], ('discover must not be a flat equal-width 3x2 grid', bigs)
                assert page.locator('#discover .exp-grid').evaluate('(el)=>getComputedStyle(el).gridTemplateColumns.split(" ").length') == 12
            exp_hrefs = page.locator('#discover .exp-card').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))')
            assert all(h.startswith(detail_prefix) for h in exp_hrefs), (page_name, exp_hrefs)
            assert len(set(exp_hrefs)) == 6
            assert page.locator('#discover .section-foot').count() == 0, 'discover foot links should be removed'
            assert page.locator('#discover .exp-text:visible, #discover .exp-cta:visible').count() == 0
            if spec['lang'] == 'zh-CN':
                assert page.locator('#stay [data-shared-cards="stay"] .brief-photo').count() == 6
                assert page.locator('#stay [data-shared-cards="stay"] .brief-detail').count() == 6
                assert page.locator('#stay [data-shared-cards="stay"] .map-link').count() == 6
                assert page.locator('#stay [data-shared-cards="stay"] h4 a').count() == 6
            else:
                assert page.locator('#stay .brief h4 a').count() == 3
            assert page.locator('#stay .photo-card').count() == 12
            assert page.locator('#museums .photo-card').count() == 12
            assert page.locator('#eat .section-intro').count() == 0
            if width == 1440:
                left = page.locator('#stay').bounding_box()
                right = page.locator('#eat').bounding_box()
                assert abs(left['height']-right['height']) < 2, (left,right)
                rows = lambda selector: page.locator(selector).evaluate_all('els=>els.map(e=>e.getBoundingClientRect().top)')
                lhs = rows('#stay .brief:visible, #stay .photo-card:visible')
                rhs = rows('#eat .photo-card:visible')
                assert all(abs(a-b)<2 for a,b in zip(lhs,rhs)), (lhs,rhs)
            # V4: stays and eating show six proper-name picks each in side-by-side columns;
            # the full shared galleries stay in the HTML source for crawlers and CMS pre-render.
            assert page.locator('#stay .brief:visible').count() + page.locator('#stay .photo-card:visible').count() == 6
            assert page.locator('#eat .photo-card:visible').count() == 6
            assert page.locator('#stay .photo-card').count() == 12
            assert page.locator('#museums .photo-card').count() == 12
            assert page.locator('#museums .filter-chip').count() == 6
            assert page.locator('#stay .filter-chip').count() == 4
            assert page.locator('#eat .filter-chip').count() == 3
            assert page.locator('#eat .photo-card').count() == 6
            eat_ids = set(page.locator('#eat .photo-card').evaluate_all('(els)=>els.map(e=>e.dataset.placeId)'))
            assert eat_ids == {'55', '296', '310', '313', '334', '339'}, ('dining gallery IDs', eat_ids)
            assert page.locator('#eat .photo-card.text-only-card img').count() == 0, 'text-only venues must not render empty images'
            assert page.locator('#eat .photo-card:not(.text-only-card) img').count() == 4
            # Dining cards are curated homepage highlights; category controls are intentionally hidden here.
            assert page.locator('#eat .filter-bar').is_hidden()
            assert page.locator('#museums .filter-chip[data-filter="all"]').get_attribute('aria-pressed') == 'true'
            page.locator('#museums .filter-chip[data-filter="art-space"]').click()
            assert page.locator('#museums .filter-chip[data-filter="art-space"]').get_attribute('aria-pressed') == 'true'
            assert page.locator('#museums .filter-chip[data-filter="all"]').get_attribute('aria-pressed') == 'false'
            mus_art = page.locator('#museums .photo-card')
            assert mus_art.count() == 2, ('art-space filter', mus_art.count())
            assert set(mus_art.evaluate_all('(els)=>els.map(e=>e.dataset.placeId)')) == {'201', '207'}
            assert page.locator('#museums .gallery-expand').count() == 0, 'no expand button when filtered results fit the display limit'
            assert '2' in page.locator('[data-filter-count="museums"]').inner_text()
            page.locator('#museums .filter-chip[data-filter="prison-museum"]').click()
            assert page.locator('#museums .photo-card').count() == 12
            assert '13' in page.locator('[data-filter-count="museums"]').inner_text(), 'filter count should include hidden matching cards'
            assert page.locator('#museums .gallery-expand').count() == 1, 'filtered results above the limit need a More control'
            page.locator('#museums .gallery-expand').click()
            assert page.locator('#museums .photo-card').count() == 13, 'More should reveal every matching museum'
            page.locator('#museums .gallery-expand').click()
            assert page.locator('#museums .photo-card').count() == 12, 'Less should collapse the filtered gallery'
            page.locator('#museums .filter-chip[data-filter="all"]').click()
            assert page.locator('#museums .photo-card').count() == 12
            assert page.locator('#museums .filter-chip[data-filter="all"]').get_attribute('aria-pressed') == 'true'

            for anchor in page.locator('a[href^="#"]').all():
                target = anchor.get_attribute('href')[1:]
                assert page.locator('#' + target).count() == 1, f'{page_name}: broken anchor #{target}'

            # Every photograph loads and none is stretched.
            for img in page.locator('main img').all():
                if not img.is_visible():
                    continue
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
            assert page.locator('header a[href="' + spec['switch'] + '"]').count() == 1, (page_name, spec['switch'])
            page.goto(base + '/' + page_name + '#discover', wait_until='domcontentloaded')
            assert page.locator('header a[href="' + spec['switch'] + '#discover"]').count() == 1, (page_name, spec['switch'])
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
