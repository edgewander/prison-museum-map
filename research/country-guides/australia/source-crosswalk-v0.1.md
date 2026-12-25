# 原书 × UNESCO × 网站地图数据库｜合并去重表 V0.1
日期：2026-12-25
来源：book-source-extraction.md；map-index-extract.json；原书所列Australian Convict Sites 11处组成遗址。
注意：网站地图状态字段是编辑状态，不是独立的现场访问验证。

## 一、三套清单的对应关系
| 标准化地点 | 原书独立篇目 | UNESCO 11处 | 网站地图17条 | 处理 |
|---|---:|---:|---:|---|
| Fremantle Prison | 是 | 是 | 是 | 合并为一个地点；YHA作为住宿子条目关联 |
| Port Arthur Historic Site | 是 | 是 | 是 | 合并为一个地点 |
| Kingston and Arthur’s Vale / KAVHA | 是 | 是 | 是 | 合并为一个区域条目，子地点可另列 |
| Hyde Park Barracks | 是 | 是 | 是 | 合并为一个地点 |
| Cockatoo Island Convict Site / Wareamah | 是 | 是 | 是 | 合并为一个岛屿区域条目，保留双重/多重用途 |
| Old Melbourne Gaol | 是 | 否 | 是 | 保留 |
| St Helena Island | 是 | 否 | 是 | 保留；导览限制见核查文件 |
| Beechworth Gaol | 是 | 否 | 是 | 保留；当前可访问性需再确认 |
| Justice and Police Museum | 是 | 否 | 是 | 保留，但分类为司法/警务博物馆而非典型监狱 |
| Richmond Gaol | 是 | 否 | 是 | 保留；当前开放需再确认 |
| Trial Bay Gaol | 是 | 否 | 是 | 保留；官方当前可自助参观 |
| J Ward | 是 | 否 | 是 | 保留；预约导览待更新 |
| Old Dubbo Gaol | 是 | 否 | 是 | 保留；当前运营需更新 |
| Ross Female Factory | 是 | 否 | 是 | 保留；遗址型体验 |
| Old Government House and Domain | 否（总论提及关联历史） | 是 | 否 | 新增独立地点 |
| Old Great North Road | 否（总论/路线未独立篇） | 是 | 否 | 新增线性遗产路线 |
| Cascades Female Factory | 否（总论提及） | 是 | 否 | 新增独立地点，与Hobart其他监狱串联 |
| Brickendon Estate | 否 | 是 | 否 | 新增；与Woolmers作为邻近但独立管理的庄园分别建记录 |
| Woolmers Estate | 否 | 是 | 否 | 新增；与Brickendon分别建记录 |
| Darlington Probation Station / Maria Island | 否 | 是 | 否 | 新增岛屿区域地点 |
| Coal Mines Historic Site | 否（Port Arthur附近延伸） | 是 | 否 | 新增Tasman Peninsula步行支线 |
| Fremantle Prison YHA | 原书Fremantle篇中提及 | 否 | 是 | 不与监狱主条目重复；作为住宿子体验，须核对是否仍经营 |
| Adina Apartment Hotel Pentridge | 否 | 否 | 是 | 作为监狱改造住宿体验独立子条目，关联Pentridge precinct |
| Old Mount Gambier Gaol Accommodation | 否 | 否 | 是 | 作为南澳特色住宿候选；须核实经营状态与是否可看监狱遗迹 |

## 二、合并统计
- 原书独立地点篇目：14项。
- UNESCO组成遗址：11项。
- 网站地图澳大利亚记录：17项。
- 三者去重后当前基础地点/体验集合：约24个标准化地点（Brickendon/Woolmers拆分为两个；监狱住宿按体验子项保留，不与监狱主条目混同）。
- 地图现有17条全部能对应原书14个篇目中的地点或其文中住宿延伸；网站地图当前缺少UNESCO名单中至少6个值得独立地图化的地点：Old Government House、Old Great North Road、Cascades Female Factory、Brickendon、Woolmers、Darlington、Coal Mines（若将两座庄园分别计数，实际7条）。
- 其中部分UNESCO遗址不一定是独立“监狱博物馆”，但符合主题旅行的历史景观定义，应该在地图中单独标注并说明类型。

## 三、地图数据清理建议（暂不改前端/主分支）
1. 主地点与住宿子体验分开：Fremantle Prison ≠ Fremantle Prison YHA；Pentridge precinct ≠ Adina Hotel；Mt Gambier accommodation单独建体验页。
2. 采用统一字段：canonical_name、name_en、state_or_territory、locality、category、access_status、access_type、transport_mode、booking_required、route_module、source_url、last_verified。
3. access_status至少区分：open_public、guided_only、precinct_only、closed_temporarily、exterior_only、restricted、unknown。
4. 将Old Government House、Old Great North Road、Cascades、Brickendon、Woolmers、Darlington、Coal Mines列为待补入地图的独立地点记录；本轮只提交研究，不修改网站数据。
5. 不把旧地图条目的status=verified解释为现时开放已核验；必须有独立来源及核查日期。
