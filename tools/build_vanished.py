"""Build the bilingual 'Vanished prisons' feature (/vanished.html and /en/vanished.html).

Five demolished prisons with a then/now pair of images, what happened, and what can still be
seen on site: the Bastille (Paris), Millbank Penitentiary (London), Sugamo Prison (Tokyo),
Pudu Prison (Kuala Lumpur) and Newgate Gaol (London).

Images live in assets/heritage/ with the credits/sources recorded below; share cards in assets/share/.
Run from the repository root:  python tools/build_vanished.py
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_runtime import ROOT  # noqa: E402
from build_places import header_html, footer_html  # noqa: E402
from build_stay_pages import SITE  # noqa: E402

SHARE = {'zh': 'assets/share/vanished.jpg', 'en': 'assets/share/vanished-en.jpg'}

# (anchor, image pair, image alts, credit html, meta, title, happened, now)
CASES = [
    {
        'id': 'bastille',
        'then': ('assets/heritage/bastille-then.jpg', 1200, 912),
        'now': ('assets/heritage/bastille-now.jpg', 1200, 800),
        'creditZh': '昔：让-皮埃尔·乌埃尔《攻打巴士底狱》（1789，公有领域，维基共享资源）· 今：Guillaume Flament，CC BY-SA 4.0，维基共享资源',
        'creditEn': 'Then: Jean-Pierre Houël, “Storming of the Bastille” (1789, public domain, Wikimedia Commons) · Now: Guillaume Flament, CC BY-SA 4.0, Wikimedia Commons',
        'dates': ('巴黎 · 1370–1791', 'Paris · 1370–1791'),
        'titleZh': '巴士底狱：从要塞到巴士底广场',
        'titleEn': 'The Bastille: from fortress to a Paris square',
        'altThenZh': '描绘 1789 年 7 月 14 日攻打巴士底狱的画作',
        'altThenEn': 'Painting of the storming of the Bastille on 14 July 1789',
        'altNowZh': '今天的巴黎巴士底广场与七月柱',
        'altNowEn': 'Place de la Bastille and the July Column in Paris today',
        'chipZh': '已拆除 · 广场与纪念柱',
        'chipEn': 'Demolished · square & memorial column',
        'happenedZh': '巴士底狱建于 1370–1383 年，原为巴黎东侧的防御要塞，后来成为法国王权关押政治犯与国家囚犯的监狱。1789 年 7 月 14 日，巴黎民众攻占巴士底狱，这一天后来成为法国国庆日。监狱于 1790 年 11 月动工拆除，1791 年内拆平。',
        'happenedEn': 'Built between 1370 and 1383 as a fortress guarding the eastern edge of Paris, the Bastille later became a royal prison for political and state prisoners. It was stormed on 14 July 1789 — now France’s national day — and demolished between late 1790 and 1791.',
        'nowZh': '今天原址是巴士底广场（Place de la Bastille），中央的七月柱（Colonne de Juillet，1840 年落成）纪念的是 1830 年七月革命，并非监狱本身。监狱建筑本体已无存，部分石料据记载被用于协和桥等建筑；广场周边与地铁站内可以看到巴士底相关的标识，但不要指望找到完整的牢房或墙基。',
        'nowEn': 'The site is now Place de la Bastille. The July Column in the middle (completed 1840) commemorates the July Revolution of 1830, not the prison itself. No part of the fortress is left standing; some of its stone was reportedly reused in buildings such as the Pont de la Concorde. Signage and station names recall the Bastille, but do not expect to find cells or foundations.',
        'linksZh': '',
        'linksEn': '',
    },
    {
        'id': 'millbank',
        'then': ('assets/heritage/millbank-then.jpg', 508, 313),
        'now': ('assets/heritage/millbank-now.jpg', 1200, 873),
        'creditZh': '昔：Thomas Hosmer Shepherd 石版画，1829 年出版（公有领域，维基共享资源）· 今：Tony Hisgett，CC BY 2.0，维基共享资源',
        'creditEn': 'Then: Thomas Hosmer Shepherd lithograph, published 1829 (public domain, Wikimedia Commons) · Now: Tony Hisgett, CC BY 2.0, Wikimedia Commons',
        'dates': ('伦敦 · 1816–1892', 'London · 1816–1892'),
        'titleZh': '米尔班克监狱：现代监狱的第一次实验',
        'titleEn': 'Millbank Penitentiary: Britain’s first national penitentiary',
        'altThenZh': '19 世纪石版画中的米尔班克感化院六角形建筑与放射状监区',
        'altThenEn': 'Nineteenth-century lithograph of the hexagonal Millbank Penitentiary',
        'altNowZh': '泰特英国美术馆外观，原址的一部分',
        'altNowEn': 'Tate Britain, which stands on part of the Millbank site today',
        'chipZh': '已拆除 · 无建筑遗存',
        'chipEn': 'Demolished · no prison fabric remains',
        'happenedZh': '米尔班克国家感化院 1816 年启用，是英国第一座国家级感化院，也是 19 世纪监狱改革的试验场：六角形围墙内是同心排列的牢房，把“单独监禁、劳动改造”的想法付诸实践。监狱于 1890 年关闭，1892 年起逐步拆除。',
        'happenedEn': 'Millbank National Penitentiary opened in 1816 as Britain’s first national penitentiary and a laboratory for 19th-century prison reform: concentric rings of cells inside a hexagonal wall, built around solitary confinement and hard labour. It closed in 1890 and was demolished from 1892.',
        'nowZh': '原址今天属于伦敦威斯敏斯特区的米尔班克街区，主要建筑是 1897 年开馆的泰特英国美术馆（Tate Britain）与周边住宅、院校，没有留下可辨认的监狱建筑。想追溯它的设计思想，可以读本站长文《米尔班克监狱》。',
        'nowEn': 'The site lies in the Millbank area of Westminster and is now occupied largely by Tate Britain (opened 1897) and neighbouring housing and colleges. No identifiable prison building survives. Our long-form essay on Millbank (in Chinese) traces its design and afterlife.',
        'linksZh': '<a href="/places/former-millbank-penitentiary-site.html">米尔班克监狱条目 ↗</a> · <a href="/essays/millbank-penitentiary.html">读《米尔班克监狱》 ↗</a> · <a href="https://www.tate.org.uk/visit/tate-britain" target="_blank" rel="noopener noreferrer">泰特英国美术馆 ↗</a>',
        'linksEn': '<a href="/en/places/former-millbank-penitentiary-site.html">Millbank site entry ↗</a> · <a href="/essays/millbank-penitentiary.html">Read the Millbank essay (zh) ↗</a> · <a href="https://www.tate.org.uk/visit/tate-britain" target="_blank" rel="noopener noreferrer">Tate Britain ↗</a>',
    },
    {
        'id': 'sugamo',
        'then': ('assets/heritage/sugamo-then.jpg', 1000, 697),
        'now': ('assets/heritage/sugamo-now.jpg', 1200, 798),
        'creditZh': '昔：1949 年巢鸭拘置所照片（公有领域，维基共享资源）· 今：Kakidai，CC BY-SA 3.0，维基共享资源',
        'creditEn': 'Then: Sugamo Prison, Tokyo, 1949 (public domain, Wikimedia Commons) · Now: Kakidai, CC BY-SA 3.0, Wikimedia Commons',
        'dates': ('东京 · 1895–1971', 'Tokyo · 1895–1971'),
        'titleZh': '巢鸭监狱：商业地标下的东京审判记忆',
        'titleEn': 'Sugamo Prison: Tokyo Trial memory under a shopping complex',
        'altThenZh': '1949 年的巢鸭拘置所俯瞰照片',
        'altThenEn': 'Aerial view of Sugamo Prison, Tokyo, in 1949',
        'altNowZh': '建在巢鸭监狱原址上的东京池袋太阳城',
        'altNowEn': 'Sunshine City in Ikebukuro, built on the former Sugamo Prison site',
        'chipZh': '已拆除 · 公园内有慰灵碑',
        'chipEn': 'Demolished · small peace memorial in the park',
        'happenedZh': '巢鸭监狱 1895 年设立，后改称巢鸭刑务所、东京拘留所。二战后被盟军接管，成为关押东京审判甲级战犯的主要场所；1948 年 12 月 23 日，东条英机等 7 名甲级战犯在此被执行死刑。1958 年监狱关闭，1971 年原有建筑被拆除。',
        'happenedEn': 'Sugamo Prison opened in 1895 and was later renamed Sugamo Penitentiary and Tokyo Detention House. After the Second World War the Allied occupation turned it into the main holding site for Class-A war-crimes suspects at the Tokyo Trial; seven defendants, including Tōjō Hideki, were hanged there on 23 December 1948. The prison closed in 1958 and its buildings were demolished in 1971.',
        'nowZh': '原址上盖起了池袋太阳城（Sunshine City，1978 年落成）和东池袋中央公园，几乎没有监狱痕迹。慰灵碑就在东池袋中央公园的西北角：一块不大的石碑，正面刻着“祈愿永久和平”，背面只有几行与东京审判有关的文字，周围没有系统说明。据公开报道，这块碑立于 1980 年 6 月 21 日。',
        'nowEn': 'Sunshine City (completed 1978) and Higashi-Ikebukuro Central Park now cover the site, and almost nothing recalls the prison. The memorial you asked about is a small stone in the park’s north-west corner inscribed “Pray for eternal peace”, with only a few lines about the Tokyo Trial on the back and no broader explanation around it. Public reports date the stone to 21 June 1980.',
        'linksZh': '<a href="https://www.news.cn/world/20260504/6d68d67d84a844909a629a70570f9d17/c.html" target="_blank" rel="noopener noreferrer">新华社：消失的巢鸭监狱（2026-05-04） ↗</a>',
        'linksEn': '<a href="https://www.news.cn/world/20260504/6d68d67d84a844909a629a70570f9d17/c.html" target="_blank" rel="noopener noreferrer">Xinhua report on vanished Sugamo Prison (2026-05-04, zh) ↗</a>',
    },
    {
        'id': 'pudu',
        'then': ('assets/heritage/pudu-2011.jpg', 1280, 853),
        'now': ('吉隆坡半山芭监狱遗址.jpg', 1434, 1080),
        'creditZh': '昔：Cmglee，CC BY-SA 3.0，维基共享资源（2011 年 2 月）· 今：本站地点图档（LaLaport 内的旧大门与 CHEF KECIK 面包坊）',
        'creditEn': 'Then: Cmglee, CC BY-SA 3.0, Wikimedia Commons (February 2011) · Now: site photograph (surviving gate and CHEF KECIK bakery at LaLaport)',
        'dates': ('吉隆坡 · 1895–2012', 'Kuala Lumpur · 1895–2012'),
        'titleZh': '半山芭监狱：只留下一道门和一面墙',
        'titleEn': 'Pudu Prison: one gate and a stretch of wall survive',
        'altThenZh': '2011 年拆除中的半山芭监狱西墙、岗楼与壁画残迹',
        'altThenEn': 'Pudu Prison’s west wall and watchtower during demolition in 2011',
        'altNowZh': '半山芭监狱原址上的 LaLaport 商场与保留的旧大门',
        'altNowEn': 'LaLaport mall on the Pudu Prison site, with the surviving old gate',
        'chipZh': '已拆除 · 保留大门残段',
        'chipEn': 'Demolished · gate fragment preserved',
        'happenedZh': '半山芭监狱 1895 年由英殖民政府启用，1996 年关闭，2009–2012 年间拆除。监狱外墙曾有 270 公尺长的壁画，由三名囚犯在 1983 年耗时数月完成，一度是“世界最长壁画”。',
        'happenedEn': 'Opened by the British colonial administration in 1895, Pudu Prison closed in 1996 and was demolished between 2009 and 2012. Its outer wall carried a 270-metre mural painted by three inmates in 1983 and once billed as the world’s longest mural.',
        'nowZh': '原址现在是 LaLaport BBCC 商场。只有 1895 年的监狱大门和一小段围墙留了下来，大门围合出一个小院，里面是面包坊 CHEF KECIK 与“大门广场”。首页的今昔对比滑块用的就是这处案例。',
        'nowEn': 'The site is now the LaLaport BBCC mall. Only the 1895 gate and a short stretch of wall remain; the gate frames a small courtyard occupied by the CHEF KECIK bakery and “Gate Plaza”. The before/after slider on the homepage uses this case.',
        'linksZh': '<a href="/places/pudu-prison-gate-at-lalaport.html">吉隆坡半山芭监狱遗址详情 ↗</a> · <a href="/essays/pudu-prison-mural.html">读《马来西亚半山芭监狱与最长壁画》 ↗</a>',
        'linksEn': '<a href="/en/places/pudu-prison-gate-at-lalaport.html">Pudu Prison Gate entry ↗</a> · <a href="/essays/pudu-prison-mural.html">Read the Pudu mural essay (zh) ↗</a>',
    },
    {
        'id': 'newgate',
        'then': ('assets/heritage/newgate-then.jpg', 574, 376),
        'now': ('assets/heritage/newgate-now.jpg', 523, 900),
        'creditZh': '昔：George Shepherd 绘《纽盖特监狱西景》，19 世纪初（公有领域，维基共享资源）· 今：Nevilley，CC BY-SA 3.0，维基共享资源',
        'creditEn': 'Then: George Shepherd, “West View of Newgate” (early 19th century, public domain, Wikimedia Commons) · Now: Nevilley, CC BY-SA 3.0, Wikimedia Commons',
        'dates': ('伦敦 · 12 世纪–1904', 'London · 12th century–1904'),
        'titleZh': '纽盖特监狱：老贝利法院底下消失的监牢',
        'titleEn': 'Newgate Gaol: the prison beneath the Old Bailey',
        'altThenZh': '19 世纪初纽盖特监狱西侧外观版画，街上可见刑场人群',
        'altThenEn': 'Engraving of Newgate Gaol’s west front in the early 19th century',
        'altNowZh': '伦敦中央刑事法院（老贝利）外观，建于纽盖特监狱原址',
        'altNowEn': 'The Central Criminal Court (Old Bailey), built on the Newgate site',
        'chipZh': '已拆除 · 原址为法院',
        'chipEn': 'Demolished · replaced by the criminal court',
        'happenedZh': '纽盖特监狱的历史可追溯到 12 世纪，是伦敦最著名的旧监狱之一。现存最后一座监狱建筑由 George Dance the Younger 设计，1770–1783 年建成；1902 年停用，1904 年拆除。1868 年以前，公开处决就在监狱外的街上举行。',
        'happenedEn': 'Newgate Gaol dates back to the 12th century and was one of London’s best-known prisons. Its last building was designed by George Dance the Younger and completed in 1770–1783; it closed in 1902 and was demolished in 1904. Until 1868, public executions took place in the street outside.',
        'nowZh': '原址上是 1902–1907 年建成的中央刑事法院（Central Criminal Court，俗称 Old Bailey）；法院立面仍保留着与司法、监禁相关的雕像与铭文，但纽盖特监狱本身没有留下可参观的牢房。',
        'nowEn': 'The Central Criminal Court — the Old Bailey — was built on the site between 1902 and 1907. Its façade still carries statues and inscriptions about justice and imprisonment, but no cells or prison fabric survive to visit.',
        'linksZh': '',
        'linksEn': '',
    },
]


def esc(v):
    return html.escape(str(v or ''), quote=True)


def case_html(c, lang):
    is_zh = lang == 'zh'
    title = c['titleZh'] if is_zh else c['titleEn']
    then, now = c['then'], c['now']
    return f'''<article class="vcase" id="{c['id']}">
<p class="stay-eyebrow">{esc(c['dates'][0 if is_zh else 1])}</p>
<h2>{esc(title)}</h2>
<p class="vchip"><span class="stay-badge" data-status="closed">{esc(c['chipZh'] if is_zh else c['chipEn'])}</span></p>
<div class="vpair">
<figure><img src="/{then[0]}" alt="{esc(c['altThenZh'] if is_zh else c['altThenEn'])}" width="{then[1]}" height="{then[2]}" loading="lazy" decoding="async"><figcaption>{'过去 · 旧影' if is_zh else 'Then · archive image'}</figcaption></figure>
<figure><img src="/{now[0]}" alt="{esc(c['altNowZh'] if is_zh else c['altNowEn'])}" width="{now[1]}" height="{now[2]}" loading="lazy" decoding="async"><figcaption>{'现在 · 原址' if is_zh else 'Now · the site today'}</figcaption></figure>
</div>
<div class="vtext">
<p><strong>{'发生了什么' if is_zh else 'What happened'}</strong>{esc(c['happenedZh'] if is_zh else c['happenedEn'])}</p>
<p><strong>{'现在能看到什么' if is_zh else 'What you can see now'}</strong>{esc(c['nowZh'] if is_zh else c['nowEn'])}</p>
<p class="vcredit">{'图片：' if is_zh else 'Images: '}{esc(c['creditZh'] if is_zh else c['creditEn'])}</p>
{f'<p class="vlinks">{c["linksZh"] if is_zh else c["linksEn"]}</p>' if (c['linksZh'] if is_zh else c['linksEn']) else ''}
</div>
</article>'''


def page_html(lang):
    is_zh = lang == 'zh'
    url = f'{SITE}/vanished.html' if is_zh else f'{SITE}/en/vanished.html'
    home = f'{SITE}/' if is_zh else f'{SITE}/en/'
    list_url = f'{SITE}/places.html' if is_zh else f'{SITE}/en/places.html'
    if is_zh:
        title = '消失的监狱：巴士底狱、米尔班克、巢鸭、半山芭与纽盖特今昔｜玩转监狱'
        desc = '五座已拆除的监狱：巴黎巴士底狱、伦敦米尔班克监狱、东京巢鸭监狱、吉隆坡半山芭监狱与伦敦纽盖特监狱——它们如何消失、原址现在是什么、还留下哪些遗迹与纪念标志。'
        h1 = '消失的监狱：五处旧址的今昔'
        lead = '监狱拆掉之后，原地会变成什么？从巴黎的广场、伦敦的美术馆与法院，到东京公园角落里的一块慰灵碑，这里用今昔对照照片记录五座已消失监狱的结局。'
        meta_line = '5 处案例 · 今昔对照 · 图片均注明出处与许可'
        toc_h = '跳到案例'
        crumb2 = '消失的监狱'
        back = '← 回到首页'
        footer_extra = ''
    else:
        title = 'Vanished Prisons: Bastille, Millbank, Sugamo, Pudu & Newgate | Prison Planet'
        desc = 'Five demolished prisons — the Bastille in Paris, Millbank in London, Sugamo in Tokyo, Pudu in Kuala Lumpur and Newgate in London — what happened, what stands there now, and what traces remain.'
        h1 = 'Vanished prisons: five sites, then and now'
        lead = 'What happens to a place after the prison is pulled down? From a Paris square and a London gallery and court to a small peace stone in a Tokyo park, here are five demolished prisons in then-and-now photographs.'
        meta_line = '5 cases · then-and-now pairs · every image credited and licensed'
        toc_h = 'Jump to a case'
        crumb2 = 'Vanished prisons'
        back = '← Back to home'
        footer_extra = ''
    toc = ''.join(
        f'<li><a href="#{c["id"]}">{esc((c["titleZh"] if is_zh else c["titleEn"]).split("：")[0].split(":")[0])}</a></li>' for c in CASES)
    cases = '\n'.join(case_html(c, lang) for c in CASES)
    share = f'{SITE}/{SHARE[lang]}'
    graph = {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'CollectionPage',
                '@id': url + '#webpage',
                'url': url,
                'name': title,
                'description': desc,
                'inLanguage': 'zh-CN' if is_zh else 'en',
                'isPartOf': {'@id': home + '#website'},
                'breadcrumb': {'@id': url + '#breadcrumb'},
                'primaryImageOfPage': share,
                'publisher': {'@id': SITE + '/#organization'},
                'mainEntity': {
                    '@type': 'ItemList',
                    'name': h1,
                    'numberOfItems': len(CASES),
                    'itemListElement': [
                        {'@type': 'ListItem', 'position': i + 1,
                         'name': c['titleZh'] if is_zh else c['titleEn'],
                         'url': f'{url}#{c["id"]}'} for i, c in enumerate(CASES)
                    ],
                },
            },
            {
                '@type': 'BreadcrumbList',
                '@id': url + '#breadcrumb',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet', 'item': home},
                    {'@type': 'ListItem', 'position': 2, 'name': crumb2, 'item': url},
                ],
            },
        ],
    }
    html_lang = 'zh-CN' if is_zh else 'en'
    og_locale = 'zh_CN' if is_zh else 'en_US'
    site_name = '玩转监狱 · Prison Planet' if is_zh else 'Prison Planet'
    og_alt = '消失的监狱：五处旧址今昔' if is_zh else 'Vanished prisons: five sites then and now'
    return f'''<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="zh-CN" href="{SITE}/vanished.html">
<link rel="alternate" hreflang="en" href="{SITE}/en/vanished.html">
<link rel="alternate" hreflang="x-default" href="{SITE}/vanished.html">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site_name}">
<meta property="og:locale" content="{og_locale}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{share}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{share}">
<script type="application/ld+json">
{json.dumps(graph, ensure_ascii=False, indent=1)}
</script>
<link rel="stylesheet" href="/places/place.css">
</head>
<body>
<a class="stay-skip" href="#hub-main">{'跳到正文' if is_zh else 'Skip to content'}</a>
{header_html(lang, None, 'places').replace('href="/en/places.html" lang="en"', 'href="/en/vanished.html" lang="en"').replace('href="/stays.html" lang="zh-CN"', 'href="/vanished.html" lang="zh-CN"')}
<main id="hub-main" class="hub vanished">
<nav class="place-crumbs" aria-label="{"面包屑" if is_zh else "Breadcrumb"}"><a href="{"/" if is_zh else "/en/"}">{"首页" if is_zh else "Prison Planet"}</a> / <span aria-current="page">{esc(crumb2)}</span></nav>
<h1>{esc(h1)}</h1>
<p class="hub-lead">{esc(lead)}</p>
<p class="meta-line">{esc(meta_line)}</p>
<ul class="toc" aria-label="{toc_h}">{toc}</ul>
{cases}
<div class="stay-actions"><a href="{"/" if is_zh else "/en/"}">{back}</a><a href="{"/vanished.html" if not is_zh else "/en/vanished.html"}" hreflang="{"zh-CN" if not is_zh else "en"}" lang="{"zh-CN" if not is_zh else "en"}">{"中文" if not is_zh else "English"}</a></div>
</main>
{footer_html(lang)}
</body>
</html>
'''


def share_card(lang):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:  # pragma: no cover
        print('PIL unavailable, skipping share card:', exc)
        return
    W, H = 1200, 630
    PAPER, INK, ACCENT, MUTED = (246, 243, 235), (36, 59, 50), (194, 84, 42), (93, 111, 102)
    img = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, W - 40, H - 40], outline=(214, 207, 192), width=2)
    fonts = [r'C:/Windows/Fonts/msyhbd.ttc', r'C:/Windows/Fonts/msyh.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    serif = r'C:/Windows/Fonts/georgiab.ttf'

    def font(path, size):
        for cand in (path, fonts[0], fonts[1], fonts[2]):
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                continue
        return ImageFont.load_default()

    # past / now halves of the Pudu pair as a backdrop strip
    pair = [('assets/heritage/pudu-2011.jpg', (0, 0, 1000, 853)), ('吉隆坡半山芭监狱遗址.jpg', (700, 300, 1434, 1080))]
    x = 88
    for rel, crop in pair:
        try:
            im = Image.open(ROOT / rel).convert('RGB').crop(crop).resize((330, 210), Image.LANCZOS)
            img.paste(im, (x, 78))
            x += 346
        except Exception:
            pass
    d.rectangle([88, 326, 144, 332], fill=ACCENT)
    d.text((88, 346), 'VANISHED PRISONS · 消失的监狱', font=font(fonts[0], 26), fill=ACCENT)
    title = '五座已拆除的监狱，今天变成了什么？' if lang == 'zh' else 'Five demolished prisons, then and now'
    tfont = font(serif if lang != 'zh' else fonts[0], 54 if lang == 'zh' else 62)
    d.text((88, 396), title, font=tfont, fill=INK)
    d.text((88, H - 108), 'map.prison-art.cn', font=font(serif, 24), fill=MUTED)
    try:
        logo = Image.open(ROOT / 'prison-planet-logo.webp').convert('RGBA')
        lh = 70
        lw = round(logo.width * lh / logo.height)
        img.paste(logo.resize((lw, lh), Image.LANCZOS), (W - 88 - lw, H - 120), logo.resize((lw, lh), Image.LANCZOS))
    except Exception:
        pass
    out = ROOT / SHARE[lang]
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, 'JPEG', quality=86, optimize=True, progressive=True)


def main():
    (ROOT / 'vanished.html').write_text(page_html('zh'), encoding='utf-8', newline='\n')
    out = ROOT / 'en' / 'vanished.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page_html('en'), encoding='utf-8', newline='\n')
    share_card('zh')
    share_card('en')
    print('vanished pages written (zh + en) and share cards rebuilt')


if __name__ == '__main__':
    main()
