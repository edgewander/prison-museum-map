"""Generate standalone essay pages (essays/<slug>.html) with share metadata.

Reads the essays embedded in atlas.html, writes one static, shareable page per
essay, emits data/essays.js (id -> slug manifest) and rewrites homepage links
from atlas.html?panel=history&article=N to essays/<slug>.html.

Run from the repository root:  python tools/build_essays.py
"""
import html
import json
import re
from pathlib import Path

from atlas_runtime import ROOT, read_atlas

SITE = 'https://map.prison-art.cn'

# (section, id) -> readable slug. History essays (钩沉述往) and travel essays (亲历游记)
# live in separate atlas lists, so their numeric ids overlap and the section is part of the key.
HISTORY_SLUGS = {
    2: 'us-japanese-internment-camps',
    3: 'carman-art',
    4: 'occupation-of-alcatraz',
    5: 'american-prison-architecture',
    6: 'vintage-us-prison-postcards',
    7: 'daroca-prison-film-festival',
    8: 'millbank-penitentiary',
    9: 'rotary-jail',
    10: 'john-howard-prison-reformer',
    11: 'prison-god-temple',
    12: 'prison-pruno',
    13: 'angola-prison-rodeo',
    14: 'brian-burke-toothpick-park',
    15: 'bb-king',
    16: 'twenty-prison-songs',
    17: 'jail-time-records',
    18: 'dai-wangshu',
    19: 'egon-schiele',
    20: 'siqueiros-muralist',
    21: 'chiura-obata',
    22: 'mina-okubo-citizen-13660',
    23: 'hisako-hibi',
    24: 'esther-prison-painter',
    25: 'koestler-arts-award',
    26: 'mandela-prison-art',
    27: 'holmesburg-prison',
    28: 'frank-scherchel-mexico-prisons',
    29: 'pudu-prison-mural',
    30: 'reformatory',
    31: 'yinmatang-prison',
    32: 'gaoan-dubu-farm',
    33: 'active-gulag-prisons',
    34: 'lagos-biennale-2025',
    35: 'cebu-prison-dancing',
    36: 'parajanov-prison-art',
}
TRAVEL_SLUGS = {
    1: 'qinghai-prison-road-trip',
    2: 'chile-memory-museum',
    3: 'anhui-prison-route',
    4: 'leimaping-dabao-field-notes',
    5: 'russia-dark-tour',
    6: 'southeast-asia-prison-trip',
    7: 'prisons-as-tourism',
    8: 'prison-tourism-development',
    9: 'yujing-surface-prison-travel',
}
SLUGS = {('history', k): v for k, v in HISTORY_SLUGS.items()}
SLUGS.update({('travel', k): v for k, v in TRAVEL_SLUGS.items()})

SECTION_META = {
    'history': {'zh': '钩沉述往', 'label': '历史资料', 'panel': 'history',
                'note': '本文为狱望的历史资料长文，记录事件、人物与建筑背景，不代表相关场所今天的开放安排。'},
    'travel': {'zh': '亲历游记', 'label': '亲历游记', 'panel': 'travel',
               'note': '本文为作者的亲历记录，时间与现场情况截至文中所注日期。场所的当前开放状态请查看地图条目。'},
}


def clean(text):
    text = text.replace('\u200b', '').replace('\ufeff', '')
    return re.sub(r'\s+', ' ', text).strip()


def esc(text):
    return html.escape(text, quote=True)


def plain(content):
    return clean(re.sub(r'<[^>]+>', ' ', content))


def first_image(content):
    m = re.search(r'<img[^>]+src="([^"]+)"', content)
    return m.group(1) if m else ''


IMG_MAP_FILE = ROOT / 'data' / 'essay-images.json'
IMG_TAG_RE = re.compile(r'<img\b[^>]*>')


def load_image_map():
    """Legacy image name (e.g. "9.62.1") -> current hashed asset URL on prison-art.cn."""
    if IMG_MAP_FILE.exists():
        return json.loads(IMG_MAP_FILE.read_text(encoding='utf-8'))
    return {}


def optimize_content(content, title, image_map):
    """Prepare inline photos for the standalone /essays/ page.

    - legacy https://prison-art.cn/images/<name> URLs become the current hashed assets on the main site;
    - repo-local files (stories-media/..., 2.24.7.webp) become root-absolute so they resolve from /essays/;
    - photos that no longer exist are dropped instead of shipping broken <img> tags;
    - every remaining photo is lazy-loaded and gets a non-empty alt (article title + figure number).
    """
    content = content.replace('\u200b', '').replace('\ufeff', '')
    count = 0

    def repl(m):
        nonlocal count
        tag = m.group(0)
        src_m = re.search(r'\bsrc="([^"]*)"', tag)
        src = src_m.group(1) if src_m else ''
        if src.startswith('https://prison-art.cn/images/'):
            stem = src.rsplit('/', 1)[1].replace(' ', '').rsplit('.', 1)[0]
            new_src = image_map.get(stem)
        elif src.startswith(('http://', 'https://', '//', 'data:', '/')):
            new_src = src
        else:
            local = ROOT / src
            if not local.is_file() and (ROOT / 'essays' / src).is_file():
                local = ROOT / 'essays' / src
            new_src = '/' + src if local.is_file() else None
        if not new_src:
            return ''
        count += 1
        alt_m = re.search(r'\balt="([^"]*)"', tag)
        if alt_m and alt_m.group(1).strip():
            new_tag = tag
        elif alt_m:
            new_tag = tag.replace(alt_m.group(0), f'alt="{esc(title + "（配图 " + str(count) + "）")}"', 1)
        else:
            new_tag = tag.replace('<img', f'<img alt="{esc(title + "（配图 " + str(count) + "）")}"', 1)
        if src_m:
            new_tag = new_tag.replace(src_m.group(0), f'src="{new_src}"', 1)
        else:
            new_tag = new_tag.replace('<img', f'<img src="{new_src}"', 1)
        if 'loading=' not in new_tag:
            new_tag = new_tag.replace('<img', '<img loading="lazy"', 1)
        if 'decoding=' not in new_tag:
            new_tag = new_tag.replace('<img', '<img decoding="async"', 1)
        return new_tag

    out = IMG_TAG_RE.sub(repl, content)
    out = re.sub(r'[ \t]*<p>\s*</p>\s*', '', out)
    out = re.sub(r'[ \t]*<figure>\s*</figure>\s*', '', out)
    return out


def json_ld(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace('</', '<\\/')


def page_html(article, section, summary, minutes, related, image_map):
    meta = SECTION_META[section]
    slug = SLUGS[(section, article['id'])]
    title = clean(article['title'])
    url = f'{SITE}/essays/{slug}.html'
    image = f'{SITE}/assets/share/essay-{section}-{article["id"]}.jpg'
    full_title = f'{title}｜{meta["label"]} · 玩转监狱'
    description = summary[:118] + ('…' if len(summary) > 118 else '')
    ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'Article',
                'headline': title,
                'description': description,
                'datePublished': article['date'],
                'dateModified': article['date'],
                'inLanguage': 'zh-CN',
                'articleSection': meta['zh'],
                'author': {'@type': 'Organization', 'name': '狱望 PRISON ART', 'url': 'https://prison-art.cn/'},
                'publisher': {
                    '@type': 'Organization',
                    'name': '玩转监狱 · Prison Planet',
                    'url': SITE + '/',
                    'logo': {'@type': 'ImageObject', 'url': SITE + '/prison-planet-logo.webp'},
                },
                'image': image,
                'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
                'isPartOf': {'@type': 'WebSite', 'name': '玩转监狱 · Prison Planet', 'url': SITE + '/'},
            },
            {
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': '玩转监狱', 'item': SITE + '/'},
                    {'@type': 'ListItem', 'position': 2, 'name': meta['zh'], 'item': f'{SITE}/atlas.html?panel={meta["panel"]}'},
                    {'@type': 'ListItem', 'position': 3, 'name': title, 'item': url},
                ],
            },
        ],
    }
    related_html = ''.join(
        f'<li><a href="{SLUGS[(section, r["id"])]}.html"><span>{esc(clean(r["title"]))}</span>'
        f'<small>{r["date"]}</small></a></li>' for r in related
    )
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="zh-CN" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="玩转监狱 · Prison Planet">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta property="article:published_time" content="{article['date']}">
<meta property="article:section" content="{meta['zh']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{image}">
<link rel="stylesheet" href="essay.css">
<script type="application/ld+json">
{json_ld(ld)}
</script>
</head>
<body>
<a class="essay-skip" href="#essay-main">跳到正文</a>
<header class="essay-header">
 <div class="essay-header-inner">
  <a class="essay-brand" href="../index.html">
   <img src="../prison-planet-logo.webp" alt="玩转监狱 · Prison Planet" width="1536" height="1024">
   <span><strong>玩转监狱</strong><small>PRISON PLANET</small></span>
  </a>
  <nav aria-label="站点导航">
   <a href="../atlas.html?panel={meta['panel']}">{meta['zh']}</a>
   <a href="../atlas.html">世界监狱博物馆地图 ↗</a>
  </nav>
 </div>
</header>
<main id="essay-main" class="essay">
 <p class="essay-eyebrow">{meta['zh']} / {meta['label']}</p>
 <h1>{esc(title)}</h1>
 <p class="essay-meta"><time datetime="{article['date']}">{article['date']}</time><span>约 {minutes} 分钟</span><span>狱望 PRISON ART</span></p>
 <aside class="essay-note">
  <strong>编辑说明</strong>
  <p>{meta['note']} <a href="../atlas.html?panel={meta['panel']}&amp;article={article['id']}">在地图中查看相关条目与资料来源 ↗</a></p>
 </aside>
 <article class="essay-body">
{optimize_content(article['content'], title, image_map)}
 </article>
 <footer class="essay-end">
  <p class="essay-end-brand">玩转监狱 · Prison Planet <span>Make Prison Tourism Great Again!</span></p>
  <nav class="essay-actions" aria-label="继续阅读">
   <a href="../atlas.html?panel={meta['panel']}&amp;article={article['id']}">在地图资料中打开本文 ↗</a>
   <a href="../atlas.html">打开世界监狱博物馆地图 ↗</a>
   <a href="../index.html">回到玩转监狱首页 ↗</a>
  </nav>
 </footer>
 <section class="essay-related" aria-labelledby="related-title">
  <h2 id="related-title">更多{meta['zh']}</h2>
  <ul>
{related_html}
  </ul>
 </section>
</main>
<footer class="essay-footer"><p>狱望发起的监狱主题旅行项目。文章与照片版权归原作者所有；实地参观请尊重场所规定、历史记忆与个人隐私。</p></footer>
</body>
</html>
'''


def write_css():
    css = '''/* Standalone essay pages: editorial reading column, 760px, cream and ink palette. */
:root{--paper:#f6f3eb;--ink:#243b32;--teal:#1f5c66;--accent:#c2542a;--muted:#5d6f66;--line:rgba(36,59,50,.18)}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.95 "Noto Serif SC","Songti SC","STSong","Source Han Serif SC",Georgia,serif}
a{color:var(--teal);text-underline-offset:4px}
a:hover{color:var(--accent)}
.essay-skip{position:absolute;left:-999px;top:0;background:var(--ink);color:#fff;padding:8px 14px;z-index:10}
.essay-skip:focus{left:12px;top:12px}
.essay-header{border-bottom:1px solid var(--line)}
.essay-header-inner{max-width:1080px;margin:0 auto;padding:14px 24px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.essay-brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;color:var(--ink)}
.essay-brand img{height:44px;width:auto;object-fit:contain;display:block}
.essay-brand strong{display:block;font:700 17px/1.1 "Microsoft YaHei","PingFang SC",sans-serif;letter-spacing:.06em}
.essay-brand small{display:block;font:600 10px/1.4 "Microsoft YaHei",sans-serif;letter-spacing:.2em;color:var(--muted)}
.essay-header nav{display:flex;gap:22px;flex-wrap:wrap;font:14px/1.5 "Microsoft YaHei","PingFang SC",sans-serif}
.essay-header nav a{text-decoration:none}
.essay{max-width:800px;margin:0 auto;padding:48px 24px 72px}
.essay-eyebrow{margin:0 0 14px;font:600 12px/1.4 "Microsoft YaHei","PingFang SC",sans-serif;letter-spacing:.22em;text-transform:uppercase;color:var(--accent)}
.essay h1{margin:0 0 18px;font:700 clamp(30px,5vw,46px)/1.28 Georgia,"Songti SC","STSong",serif;letter-spacing:.01em;overflow-wrap:anywhere}
.essay-meta{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 26px;color:var(--muted);font:13px/1.6 "Microsoft YaHei","PingFang SC",sans-serif}
.essay-note{margin:0 0 34px;padding:14px 18px;border-left:3px solid var(--teal);background:rgba(31,92,102,.06);font:14px/1.75 "Microsoft YaHei","PingFang SC",sans-serif;color:#33473e}
.essay-note strong{display:block;margin-bottom:2px;font-size:12px;letter-spacing:.16em;color:var(--teal)}
.essay-note p{margin:0}
.essay-body{overflow-wrap:anywhere}
.essay-body p{margin:0 0 1.2em}
.essay-body img{display:block;max-width:100%;height:auto;margin:20px auto;border-radius:4px}
.essay-body a{word-break:break-word}
.essay-end{margin:44px 0 0;padding:24px 0 0;border-top:1px solid var(--line)}
.essay-end-brand{margin:0 0 12px;font:700 15px/1.6 "Microsoft YaHei",sans-serif;letter-spacing:.04em}
.essay-end-brand span{display:block;font:600 11px/1.8 "Microsoft YaHei",sans-serif;letter-spacing:.14em;color:var(--accent)}
.essay-actions{display:flex;flex-wrap:wrap;gap:10px 22px;font:14px/1.6 "Microsoft YaHei","PingFang SC",sans-serif}
.essay-related{margin-top:44px}
.essay-related h2{margin:0 0 14px;font:700 20px/1.4 Georgia,"Songti SC",serif}
.essay-related ul{list-style:none;margin:0;padding:0;display:grid;gap:0}
.essay-related li{border-top:1px solid var(--line)}
.essay-related li:last-child{border-bottom:1px solid var(--line)}
.essay-related a{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:12px 2px;text-decoration:none;color:var(--ink);font:16px/1.55 "Noto Serif SC","Songti SC","STSong",serif}
.essay-related a:hover{color:var(--accent)}
.essay-related small{flex:none;color:var(--muted);font:12px/1.5 "Microsoft YaHei",sans-serif}
.essay-footer{border-top:1px solid var(--line);padding:22px 24px 36px;color:var(--muted);font:12px/1.7 "Microsoft YaHei","PingFang SC",sans-serif}
.essay-footer p{max-width:800px;margin:0 auto}
@media (max-width:560px){
 .essay{padding:32px 18px 56px}
 .essay-header-inner{padding:10px 18px}
 .essay-brand img{height:36px}
 .essay-related a{flex-direction:column;gap:2px}
}
'''
    (ROOT / 'essays' / 'essay.css').write_text(css, encoding='utf-8')


LINK_RE = re.compile(r'atlas\.html\?(?:lang=en(?:&amp;|&))?panel=(history|travel)(?:&amp;|&)article=(\d+)')


def rewrite_links(essays):
    changed = []
    for rel in ('index.html', 'en.html', 'data/shared-content.js'):
        path = ROOT / rel
        text = path.read_text(encoding='utf-8')

        def repl(m):
            key = f'{m.group(1)}-{m.group(2)}'
            if key not in essays:
                return m.group(0)
            return f'essays/{essays[key]["slug"]}.html'
        new = LINK_RE.sub(repl, text)
        if new != text:
            path.write_text(new, encoding='utf-8')
            changed.append(rel)
    return changed


def main():
    data = read_atlas()
    articles = []
    for a in data['history']:
        articles.append((a, 'history'))
    for a in data['travel']:
        articles.append((a, 'travel'))
    ids = {(section, a['id']) for a, section in articles}
    missing = ids - set(SLUGS)
    extra = set(SLUGS) - ids
    assert not missing and not extra, f'slug map mismatch: missing={missing} extra={extra}'
    assert len(set(SLUGS.values())) == len(SLUGS), 'duplicate slugs'

    (ROOT / 'essays').mkdir(exist_ok=True)
    write_css()
    image_map = load_image_map()
    manifest = {}
    by_section = {'history': [], 'travel': []}
    for a, section in articles:
        by_section[section].append(a)

    for a, section in articles:
        title = clean(a['title'])
        text = plain(a['content'])
        summary = text[:150]
        minutes = max(1, round(len(text) / 400))
        peers = sorted(by_section[section], key=lambda x: (-int(x['date'].replace('-', '')), x['id']))
        idx = next(i for i, x in enumerate(peers) if x['id'] == a['id'])
        related = (peers[idx + 1:] + peers[:idx])[:4]
        slug = SLUGS[(section, a['id'])]
        out = ROOT / 'essays' / f'{slug}.html'
        out.write_text(page_html(dict(a, title=title), section, summary, minutes, related, image_map), encoding='utf-8')
        manifest[f'{section}-{a["id"]}'] = {
            'id': a['id'], 'slug': slug, 'title': title, 'section': section,
            'panel': SECTION_META[section]['panel'], 'date': a['date'],
            'file': f'essays/{slug}.html',
        }

    ordered = sorted(manifest, key=lambda x: (x.split('-')[0] != 'history', int(x.split('-')[1])))
    lines = ['/* 长文独立页面清单：由 tools/build_essays.py 生成，请勿手改。 */',
             'window.PRISON_ESSAYS = {']
    for i, k in enumerate(ordered):
        comma = ',' if i < len(ordered) - 1 else ''
        lines.append(f' {json.dumps(k)}: {json.dumps(manifest[k], ensure_ascii=False)}{comma}')
    lines.append('};')
    (ROOT / 'data' / 'essays.js').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    changed = rewrite_links(manifest)
    print(f'wrote {len(manifest)} essays, data/essays.js; rewrote links in {changed}')


if __name__ == '__main__':
    main()
