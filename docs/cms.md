# 玩转监狱 · 内容管理后台（CMS v1）操作说明

后台地址（合并上线后）：<https://map.prison-art.cn/admin/>

这是一个纯静态页面 + GitHub Actions 的轻量方案：不需要服务器、不需要数据库、没有第三方服务费。日常改一条内容只需在后台点「保存」，不需要 AI 参与，也不会跑整套测试。

---

## 一、它是怎么运转的

```text
浏览器（admin/index.html + admin/admin.js）
  1) 用你自己的 GitHub 令牌读取 data/cms-catalogue.json
  2) 点「保存」→ 只提交一个小 JSON 变更单 cms/inbox/<id>.json 到 main
        │
        ▼
GitHub Actions：.github/workflows/cms-apply.yml（同一个并发组，逐个排队执行）
  3) 运行 tools/cms_worker.py：先对齐最新 main，再按文件名顺序逐条处理队列：
       调用 tools/cms_apply.py：校验 → 应用变更 → 只重建受影响的页面
       成功 → [cms-build] 提交；失败 → 放进 cms/failed/ 并记录错误，继续下一条
  4) 每轮处理完清理没有被引用的后台上传图片，最后一次性推回 main
        │
        ▼
GitHub Pages 自动发布（约 2–4 分钟）
```

- **不重构现有架构**：数据仍写在原来的几个源文件里——`atlas.html`、`atlas-en.js`、`data/v17-enrich.json`、`data/shared-content.js`（归档另存 `cms/archive.json`）。网站外观、中英双语机制、SEO 结构都没有改动。
- **不需要 AI**：改字段、增删条目、隐藏恢复、排序、图集顺序、回退全部由 `tools/cms_apply.py` 处理，只重建受影响的城市页 / 国家页 / 详情页。
- **为什么不用 Decap CMS**：Decap 需要它自己的 Git Gateway / OAuth 代理（要么额外托管，要么自建 OAuth 服务），而且「分类多选、条目排序、隐藏/恢复、首页图集顺序」都要写自定义组件。本方案只需要 3 个静态文件 + 复用 GitHub 自身鉴权，没有新增服务。

### 新增的文件

| 路径 | 作用 |
| --- | --- |
| `admin/index.html`、`admin/admin.css`、`admin/admin.js` | 后台界面（电脑 / 手机自适应，纯静态） |
| `tools/cms_store.py` | 读写源文件的规范化层：写回后与原文件格式一致，没改内容时不会产生 diff |
| `tools/cms_apply.py` | 变更单引擎：校验、应用、回滚、调用构建脚本 |
| `tools/cms_worker.py` | 队列处理器：串行处理 `cms/inbox/` 待办、失败隔离、清理无引用上传图片 |
| `tools/cms_counts.py` | 页面里写死的统计数字（「295 处地点」等）按实际条目数同步 |
| `tools/cms_export.py` | 导出后台用的目录数据 `data/cms-catalogue.json` |
| `cms/archive.json` | 回收站（隐藏 / 删除的条目在这里，可恢复） |
| `cms/failed/` | 被自动校验拒绝的变更单和对应错误日志（仅供排查，不影响网站数据） |
| `.github/workflows/cms-apply.yml` | 应用变更单并提交结果的 Actions 工作流 |
| `tests/test_cms.py` | 离线单元测试（不联网、不启动浏览器） |
| `docs/cms.md` | 本说明 |

---

## 二、一次性准备（约 5 分钟，全部需要你本人在 GitHub 网页上完成）

> 下面两步涉及你的 GitHub 账号，只能由你亲自操作；AI 或任何人都无法代建令牌或写入仓库密钥。完成后再打开后台即可使用。

### 1. 建一个仅限本仓库的 GitHub 令牌（给后台用）

1. 打开 <https://github.com>，右上角头像 → **Settings**。
2. 左侧最下方 **Developer settings** → **Personal access tokens** → **Fine-grained personal access tokens** → 右上角 **Generate new token**。
3. 填写：
   - **Token name**：例如 `prison-cms-admin`（只是备注名）。
   - **Expiration**：建议 90 天（见下面「有效期与撤销」；到期后重新生成一个并重新登录后台即可）。
   - **Resource owner**：你的账号 `edgewander`。
   - **Repository access**：选 **Only select repositories** → 只勾 `edgewander/prison-museum-map`。
4. **Repository permissions**（展开后逐项设置）：
   - **Contents** → `Read and write`（必须：读目录、提交变更单、上传图片、查看修改记录）。
   - **Actions** → `Read-only`（可选：让后台显示「已上线 / 构建失败」状态；不勾也能用，只是改为轮询页面数据判断）。
   - 其余权限全部保持 `No access`。
5. 点 **Generate token**，立刻复制以 `github_pat_` 开头的字符串（页面关掉就再也看不到，但可随时撤销或重建）。
6. 这个令牌只存在你自己的浏览器里，不要发给别人、不要写进任何文件。

### 2. 给仓库配 Actions 的推送密钥 `CMS_TOKEN`（只建一次）

`.github/workflows/cms-apply.yml` 构建完成后要以机器人身份把 `[cms-build]` 提交推回 `main`，并顺带触发 GitHub Pages 发布，所以需要一个仓库密钥（与上面后台用的令牌可以是同一个，也可以另建一个）：

1. 用上面的步骤**再建一个** fine-grained 令牌（同样只选 `edgewander/prison-museum-map`、Contents: Read and write；名字可叫 `prison-cms-bot`，有效期自行选择，建议与上一个错开）。
2. 打开仓库页面 `https://github.com/edgewander/prison-museum-map` → **Settings** → 左侧 **Secrets and variables** → **Actions** → **New repository secret**。
3. **Name** 填 `CMS_TOKEN`（必须一字不差），**Secret** 粘贴刚复制的令牌 → **Add secret**。
4. 没有这个密钥时，工作流会在第一步直接报错并提示 `Missing repository secret CMS_TOKEN`，网站数据不会被改动。

### 3. 令牌有效期与撤销

- **有效期**：fine-grained 令牌默认最长一年，GitHub 页面上会显示到期日；建议后台令牌设 90 天，并在日历里记一下。到期后：后台登录会提示「Token 无效或已过期」，重新按第 1 步建一个新令牌、粘贴登录即可；如果 `CMS_TOKEN` 密钥也设了到期日，则需要在 GitHub 重新生成并更新该 secret（否则保存会在 Actions 第一步报错）。
- **撤销 / 泄露处理**：GitHub → Settings → Developer settings → Fine-grained personal access tokens → 点对应令牌 → **Revoke**（或 Delete）。撤销后：
  - 后台令牌：已登录的浏览器下一次请求即被拒绝，再点保存会失败并提示；重新登录需要新令牌。
  - `CMS_TOKEN`：工作流无法推回结果，保存会显示构建失败且网站数据不变；在仓库 Settings → Secrets 里更新为新令牌即可恢复。
- **后台的登录存储**：登录时默认只存 `sessionStorage`（关掉标签页即清除）；只有主动勾选「在这台设备记住登录」才存 `localStorage`。公用电脑不要勾选。点右上角「退出」会同时清除两处令牌。

### 4. 打开后台

访问 <https://map.prison-art.cn/admin/>，粘贴令牌登录。
- 勾选「在这台设备记住登录」→ 令牌存进浏览器 localStorage；不勾 → 只用本次会话（sessionStorage，关闭浏览器即失效）。
- 点「退出」会清除本机保存的令牌。
- 想在手机 / 另一台电脑用，重复登录即可，不需要再配任何东西。

---

## 三、日常操作

### 1. 找条目

- 顶部「条目」页：搜索框可搜中文名、英文名、国家、地区、地址、编号；下方可按**国家 / 用途类别 / 访问状态**筛选。
- 列表每一行右侧的小标签是：`住宿页`（该条目在 /stays/ 有独立页面）、`酒店`（地图上用 🏨 图标）、访问状态（已核对 / 待核实 / 暂停开放 等）和用途分类。

### 2. 改一条内容

点开条目后是一个整屏抽屉，分几块：

| 区块 | 可改内容 |
| --- | --- |
| 中文信息 | 名称、地区、国家/地区、类别（普通地点 / 酒店）、核验日期、票价、开放时间、地址、经纬度、官网、中文简介 |
| 英文信息 | Name、Location、Description、Visitor info / tickets、Visit checked、Visit source URL / label |
| 访问状态与核验 | 当前访问状态（开放 / 需预约 / 仅特定日期 / 仅外观 / 待核实 / 已关闭 / 已拆除）、核对日期、资料来源链接、来源名称（中/英）——这几个字段会显示在详情页的「访问信息」块 |
| 分类（可多选） | 用途、首页栏目、标签；一个条目可以同时属于多个分类 |
| 图片与版权 | 更换/上传/移除图片；图片来源（中）、Photo credit (EN)、来源或许可链接（显示在详情页照片下方） |
| 资料来源 | 每行一条：`名称 \| 链接`，显示在详情页的引用列表 |
| 目录展示顺序 | 置顶 / 上移 / 下移 / 置底（点一下立即提交） |

改完点右上角「保存」。底部会显示「有未保存的修改」。抽屉右上角还有「查看中文页 ↗ / English page ↗」可以直接看线上页面。

**填写约定**（与全站标准一致）：
- 日期一律 `YYYY-MM-DD`；像 `2026-9-29` 这样的漏零写法会在保存前自动补零为 `2026-09-29`，不存在的日期（如 `2026-02-30`）会直接提示并阻止提交；票价 / 时间不确定时写「待核实」或注明来源日期，不要编造。
- 经纬度是十进制小数（纬度 -90~90，经度 -180~180），新增条目必填。
- 中英文要对应着改（英文四个字段 Name / Location / Description / Visitor info 不能为空）。

### 3. 新增条目

点右上角「＋ 新增条目」：填好中英文必填项、用途类别（如 `museum`）、首页栏目（如 `museums`）、标签，保存即可，新编号自动取当前最大编号 + 1。

限制（第一版有意保守）：
- 地区只能从现有 8 个地区里选；**新增一个从未有过的国家**需要先在 `tools/build_topics.py` 的 `COUNTRY_COPY` 补国家页文案，否则保存时会被拒绝并提示具体缺哪个国家。
- 新条目默认 `普通地点`；住宿条目（住在监狱的 25 处）的图集卡片与 /stays/ 页面文案仍在 `stays.html` 里，后台只能改它的文字字段。

### 4. 换图片

1. 在「图片与版权」里点「上传图片 / 更换图片」，选一张本地图片。
2. 浏览器会自动压缩（最长边 1600、JPG 质量 0.86），文件名自动生成 `cms-<编号>-<时间戳>.jpg`，**点保存时**才会上传到仓库根目录。
3. 保存成功后，被换掉或清空的 `cms-*.jpg` 旧图会由构建自动删除（它已被新图替换，不再被任何条目或图集引用）；未与「保存」一起生效的孤图也会在处理队列结束时清掉。其它非 `cms-*` 命名的图片不受影响，不会被删除。
4. 图片下方的「来源 / 版权」「Photo credit」「来源链接」请一并填写，会展示在详情页照片下方。
5. 住宿条目（`/stays/` 卡片）的图片在 `stays.html` 中维护，后台暂不支持换。

### 5. 隐藏 / 恢复 / 删除

- 抽屉底部「隐藏条目」：从地图、目录、检索、首页图集中消失，但记录完整进 `cms/archive.json`；「回收站」页可一键「恢复」。
- 「删除条目」：同样进回收站（标记为已删除），可恢复。
- 住宿条目暂不支持隐藏 / 删除（`/stays/` 页依赖它），需人工处理。

### 6. 排序

- **单条目顺序**：编辑抽屉底部「目录展示顺序」，控制地图列表、`/places.html` 目录与「同类地点」的默认顺序。
- **首页图集顺序**：顶部「首页图集顺序」页，选栏目后上移/下移，点「保存顺序」。它改的是 `data/shared-content.js` 里的 `galleries`。

### 7. 修改记录与版本回退

顶部「修改记录」页列出 `atlas.html` 最近的提交。点「回退到此」会提交一个回退变更单：工作流把这几个数据文件（`atlas.html`、`atlas-en.js`、`data/v17-enrich.json`、`data/shared-content.js`、`cms/archive.json`）恢复成那个版本的内容，再自动重建页面。回退本身也是一次提交，不满意可以再回退回来。

### 8. 保存之后

- 编辑抽屉顶部与页面横幅同步显示进度：提交中 → 上传图片 / 已提交（sha）→ 等待构建 → 已更新上线（或失败 / 被校验拒绝的具体原因）。保存失败时会恢复保存按钮、保留已填文字和待上传图片，可直接修正后重试；成功后再关闭抽屉，未保存提示自动清除。
- 连续保存、多标签页或多设备同时保存：工作流在同一个并发组里排队，队列按文件名顺序逐条处理，每条单独提交；不会互相覆盖，也不会丢单。等待期间在本页面再次点保存会被拦住（提示「上一个保存还在处理中」）。
- 某一条变更单校验失败时，只有这一条被放进 `cms/failed/`（连同错误日志），同一队列里的其它请求照常生效；后台横幅会直接显示中文原因（例如「图片文件尚未上传」「地区无效」），并给出失败日志链接。修正后重新保存即可。
- 如果构建/推送过程中有人直接往 main 推送了别的内容，工作流会自动对齐最新 main 重试整轮，不会把别人的提交冲掉；超过重试上限或其它异常时，横幅显示「自动构建失败」，数据不会被改坏，可到 Actions 日志排查。
- 全流程一般 2–4 分钟。等待期间不要反复刷新后台；提交后可以直接刷新网站页面看效果（Pages 部署完成即可见）。

---

## 四、增量范围（为什么日常改动不会引发全站重写）

后台保存一次，改动大致限于：

- 源数据：`atlas.html` / `atlas-en.js` / `data/v17-enrich.json` / `data/shared-content.js` 里对应的那一行或一条；
- 该条目的中文 / 英文详情页（及分享图，仅当图片或名称变化）；
- 它所在的国家页、城市页（仅当数量、成员或文案计数变化）；
- `data/search-index.js`、`data/place-images.json`、`data/place-pages.js`、`data/place-info.js`、`sitemap.xml`、`data/cms-catalogue.json`。

不跑测试、不触及其它 290 多条详情页。详情页上的「全部地点目录」链接已改成不带数字的文案，所以增删条目不会再让 500 多个页面一起变动。

整套重建（万一需要手工跑）：

```bash
python tools/build_en.py && python tools/build_schema.py && python tools/build_places.py \
  && python tools/build_stay_pages.py && python tools/build_topics.py \
  && python tools/prerender_home.py && python tools/build_search_index.py && python tools/build_sitemap.py
```

---

## 五、本地预览与测试

- 离线单元测试：`python tests/test_cms.py`（覆盖：编辑字段、分类多选、改英文名固定旧地址、日期规范化、新增、隐藏/删除/恢复、排序、图集顺序、回退、住宿条目限制、计数同步、替换/清空图片后的上传清理、队列孤儿图片清理）。
- 后台浏览器回归测试：`python tests/test_admin_ui.py`（使用模拟 GitHub API，覆盖日期补零、新增/替换图片、普通及大尺寸手机照片压缩、图文同时修改、文字修改、上传失败与校验拒绝后保留草稿并重试、手机视口）。
- 后台页面在 `admin/index.html` 里带了 Content-Security-Policy：只允许加载本站脚本/样式和访问 `api.github.com`；本地预览的同源读取已放行。
- 本地只读预览：在分支的仓库根目录运行 `python -m http.server 8765`，打开 <http://localhost:8765/admin/?preview=1>。预览模式只在 localhost 生效，只读（可浏览、可试用表单，保存/上传/提交记录停用），不会写入仓库，也不需要令牌。手机上预览可用 `http://<电脑局域网 IP>:8765/admin/?preview=1`（需绑定 0.0.0.0）。
- 正式后台（登录后）的保存会直接写入 main 并触发部署，所以先在本地预览里熟悉操作。

---

## 六、安全说明

- 令牌只存在你自己的浏览器里：默认仅本次会话（sessionStorage），主动勾选「记住登录」才写入 localStorage；由浏览器直连 GitHub API，仓库和网站源码中不包含任何令牌。登录提交后输入框会被清空，页面不再保留明文。
- 后台页面有 Content-Security-Policy（CSP），禁止加载外部脚本、禁止内联脚本与表单外发，只能连 `api.github.com`；即使页面被注入内容也无法把令牌发到别处。
- `/admin/` 页面带 `noindex,nofollow`，不会被搜索引擎收录；没有令牌的人打开只能看到登录框。
- 建议令牌只授权 `edgewander/prison-museum-map` 一个仓库、只给 Contents 读写（可选 Actions 只读），并设置有效期；到期或泄露时到 GitHub 撤销重发即可，后台重新登录新令牌。
- Actions 里的 `CMS_TOKEN` 是仓库密钥，只在工作流里以环境变量注入，不会打印到日志；它只在 `.github/workflows/cms-apply.yml` 的 checkout 和推送步骤使用。

---

## 七、已知限制（第一版）

1. 住宿条目（25 处 `/stays/`）：只能改文字字段，卡片图片、卡片文案、隐藏/删除需人工改 `stays.html` 及其生成脚本。
2. 新增条目不能直接开新国家（需先在 `tools/build_topics.py` 的 `COUNTRY_COPY` 补文案）。
3. 首页「看点 / 精选」卡片、故事文章（`essays/`）、旅行线路（`routes*/`）的文案不在后台范围。
4. 「修改记录」只列 `atlas.html` 的历史；回退也只恢复数据文件，不含构建脚本。
5. 后台上传的 `cms-*.jpg` 会在被替换/清空或无人引用时自动清理；手工放进仓库根目录的其它图片不在此列，不会被自动删除。
6. `cms/failed/` 下的失败记录不会自动清除（每个只有几 KB），用于以后排查；需要时可在 GitHub 上手动删除，不影响运行。

---

## 八、复用到游荡者日历

这套方案对仓库的要求只有三条：数据在若干文本文件里、有一组「源文件 → 静态页面」的构建脚本、仓库托管在 GitHub Pages。迁移时只需要：

1. 复制 `admin/` 三个文件，把 `REPO` 改成目标仓库；字段区（`renderEditor` 的 HTML）按对方的数据结构改；
2. 复制 `cms_apply.py` / `cms_store.py` / `cms_export.py`，把读写那几段换成对方的数据文件（如节日的 JSON / JS）；
3. 复制 `cms-apply.yml`，改构建命令与路径过滤；
4. 建一个 `CMS_TOKEN` 密钥，打开 `<站点>/admin/`。

无需服务器、无需数据库，后续两站可以共用同一套令牌与操作习惯。

## 文章管理

在后台选择「文章管理」 → 选择文章及中文／English → 打开文章 → 修改 → 预览修改 → 发布修改。现支持十个国家的旅行线路、旅行栏目页和 SANTA FU 文创文章，共 24 个页面。

- 可编辑标题、段落、表格文字、图片说明和图片地址；普通段落可以新增或删除。带有链接或强调格式的文字会分成多个可编辑片段，原有链接和格式保留。页面结构、地图、导航和代码不开放编辑。
- 图片更换需已有站内图片路径（以 / 开头）或 HTTPS 图片链接；本版没有文章图片文件上传功能。请同时核对图片来源与版权说明。
- 发布使用现有 GitHub Token 的 Contents 写权限，直接提交单个静态文章文件（不走地图点位的重建队列），GitHub Pages 随后自动部署。发布提示表示 GitHub 已接受提交，不代表线上缓存已经刷新。
- 打开文章读取最新的 GitHub blob SHA。若其他编辑者先提交，旧版本保存会被拒绝，避免覆盖新内容。修改保留在当前窗口；请先复制需要保留的修改，再重新打开最新文章。
- 每次发布都保留独立 Git 提交；「历史版本」链接可查看或从 GitHub 恢复以前的正文。栏目卡片、SEO 元数据及对应另一语言不会随正文自动修改。
