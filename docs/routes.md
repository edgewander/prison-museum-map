# 主题旅行线路页面模板

所有主题旅行线路页（法国、英国、澳大利亚、俄罗斯，以及后续新增线路）共用一套 HTML 结构与一份样式表，电脑、平板、手机的版式都由它统一决定，不需要为单条线路打布局补丁。

## 文件约定

| 文件 | 作用 |
| --- | --- |
| `assets/routes/australia/route.css` | **统一模板样式**（历史文件名，所有线路页都引用它） |
| `assets/routes/<线路>/route.css` | 可选覆盖，只放该线路特有的组件（目前只有 `russia/route.css`） |
| `routes/<线路>/index.html`、`en/routes/<线路>/index.html` | 中英文静态页面，结构必须一致 |
| `tests/test_route_layout.py` | 在 390 / 768 / 1440 / 1920 四个视口回归全部线路的版式 |

每个页面 `<head>` 依次加载：

```html
<link rel="stylesheet" href="/home.css">
<link rel="stylesheet" href="/stories.css">
<link rel="stylesheet" href="/english.css">
<link rel="stylesheet" href="/assets/routes/australia/route.css">
<!-- 仅俄罗斯额外加载 -->
<link rel="stylesheet" href="/assets/routes/russia/route.css">
```

`<body class="notebook au-route">`（俄罗斯为 `notebook au-route ru-route`），`au-route` 是模板开关。

## 页面结构（必须遵守）

```html
<main id="main" class="shell route-main">
  <div class="article-top">          <!-- 返回链接、eyebrow、h1、.lead、.route-stats -->
  <figure class="hero-photo">        <!-- 一张主图 + figcaption 署名 -->
  <section class="intro-copy">       <!-- 背景导语；可用 details.heritage 折叠 -->
  <section class="route-overview">   <!-- 可选：figure.itinerary-map 线路图 + nav.route-steps 日程导航 -->
  <article class="city-section" id="...">
    <div class="city-heading">       <!-- eyebrow + h2 -->
    <!-- 媒体列：三选一，见下 -->
    <div class="day-list">           <!-- 若干个 section.day -->
  </article>
  <section class="planning">         <!-- 预算、预约、备选；可含 details.heritage / .alternatives -->
  <section class="closing">          <!-- 可选：来源说明 p.source-note -->
</main>
```

`city-section` 支持三种写法，模板按内容自动排布：

1. **左图右文**（英国、澳大利亚）：`city-heading` → `figure.route-photo` → `div.day-list`。
2. **左地图右文**（俄罗斯）：`city-heading` → `aside`（内放 `figure.itinerary-map.regional-map`）→ `div.day-list`。
3. **无独立媒体列**（法国，照片写在每天的 `section.day` 里）：`city-heading` → `div.day-list`。

新增线路只要从这三种里选一种，不需要改 CSS。若线路有专属组件（例如俄罗斯的多幅区域图），再新增 `assets/routes/<线路>/route.css`，只写差异部分。

## 断点与版式

| 宽度 | 版式 |
| --- | --- |
| `≥ 1024px` 桌面 | 画布 1200px 居中（与站点页头对齐）；主图铺满 1200px、统一 2:1 居中裁切；导语两栏阅读；线路图卡片加宽；`city-section` 为 `0.94fr / 1.36fr` 两栏；无媒体列的日程自动变成**两栏流式**；`planning` 两栏、`.alternatives` 横跨两栏 |
| `861–1023px` 小桌面/横屏平板 | 画布 1200px 内自适应，`city-section` 保持图+文两栏，导语单栏 |
| `≤ 860px` 平板竖屏 | 所有 `city-section` 叠为单栏（图在上、文在下）；`alternatives` 单列 |
| `≤ 700px` 手机 | 页头折行、日程导航两列、图限高 380px；其余与旧版一致 |
| `≤ 370px` 小屏手机 | 日程导航单列 |

约定：

- 桌面端主图按 `2:1` 居中裁切，选图时把主体放在画面中部；正文图片用 `object-fit: contain` 完整显示，不裁切。
- 每日配图直接写在 `section.day` 内即可（`figure.route-photo`），桌面端限高 420px。
- 线路页不要写内联 `style`、固定宽度或额外的布局 `<style>`；确有需要就放到该线路的可选覆盖 CSS 里。
- 数字、日期、照片署名等口径沿用各页现有的 `figcaption` / `source-note` 写法。

## 新增一条线路的检查清单

1. 复制一份现有线路页的 `<head>` 与外壳（含 4 个 `<link>`、`body class="notebook au-route"`、`main.shell.route-main`）。
2. 按上面的结构写正文，每个 `city-section` 选一种媒体写法。
3. 图片放到 `assets/routes/<线路>/`，线路图 SVG 用 `<figure class="itinerary-map"><h3>…</h3><div class="itinerary-map-grid">…</div></figure>`，编号列表用 `<ol class="map-key">`。
4. 把页面加进 `tools/build_sitemap.py` 的 `BASE_PAIRS`、`routes.html` / `en/routes.html` 的线路卡片。
5. 运行回归（默认 Playwright Chromium；本机可用 `CHROMIUM_PATH` 指向已装的 Chrome）：

   ```bash
   python tests/test_route_layout.py
   python tests/test_france_route.py
   ```

   `test_route_layout.py` 会检查 390 / 768 / 1440 / 1920 四个视口下无横向溢出、桌面 1200px 居中、主图 2:1、导语双栏、有媒体列与无媒体列两种 `city-section` 的排布，以及 390 手机端仍是单列。
