# 六国增补交付索引

20份研究JSON均已实际读取并成功解析。合计90条地点候选（澳4、英8、法11、美36、俄17、意14）及1项美国活动。另有意大利已入库9处、澳大利亚另外5项（含3条CMS队列及2项状态研究），合计105项处理口径，不是净新增。

## 原始资料（以文件为准）
- [australia-intake-2026-12-27-part3.json](../research/australia-intake-2026-12-27-part3.json)
- [uk-intake-2026-12-27-part1.json](../research/uk-intake-2026-12-27-part1.json)
- [uk-intake-2026-12-27-part2.json](../research/uk-intake-2026-12-27-part2.json)
- [uk-intake-2026-12-27-part3.json](../research/uk-intake-2026-12-27-part3.json)
- [france-intake-2026-12-27-part1.json](../research/france-intake-2026-12-27-part1.json)
- [france-intake-2026-12-27-part2.json](../research/france-intake-2026-12-27-part2.json)
- [france-intake-2026-12-27-part3.json](../research/france-intake-2026-12-27-part3.json)
- [usa-intake-2026-12-27-part1.json](../research/usa-intake-2026-12-27-part1.json)
- [usa-intake-2026-12-27-part2.json](../research/usa-intake-2026-12-27-part2.json)
- [usa-intake-2026-12-27-part3.json](../research/usa-intake-2026-12-27-part3.json)
- [usa-intake-2026-12-27-part4.json](../research/usa-intake-2026-12-27-part4.json)
- [usa-intake-2026-12-27-part5.json](../research/usa-intake-2026-12-27-part5.json)
- [usa-intake-2026-12-27-part6.json](../research/usa-intake-2026-12-27-part6.json)
- [russia-intake-2026-12-27-part1.json](../research/russia-intake-2026-12-27-part1.json)
- [russia-intake-2026-12-27-part2.json](../research/russia-intake-2026-12-27-part2.json)
- [russia-intake-2026-12-27-part3.json](../research/russia-intake-2026-12-27-part3.json)
- [russia-intake-2026-12-27-part4.json](../research/russia-intake-2026-12-27-part4.json)
- [italy-intake-2026-12-27-part2.json](../research/italy-intake-2026-12-27-part2.json)
- [italy-intake-2026-12-27-part3.json](../research/italy-intake-2026-12-27-part3.json)
- [italy-intake-2026-12-27-part4.json](../research/italy-intake-2026-12-27-part4.json)
- [初始清单](route-database-intake-2026-12-27.md)
- [澳大利亚缺项](australia-database-gap-check-2026-12-27.md)
- [澳洲队列1](../cms/inbox/route-database-australia-20261227-01.json)
- [澳洲队列2](../cms/inbox/route-database-australia-20261227-02.json)

## 执行门槛
本文件是索引，不是已核验上线数据。先读取最新main及所有源文件；按英文名、别名、地址、坐标、实体关系去重；分别标记新增、更新、已存在、暂缓。逐条验证来源URL、历史陈述、当前访问、坐标和逐图版权；无证据不发布为开放。保留现有ID、用户数据、并行修改；澳洲队列先检查是否已应用，不重复提交。区分地点与活动、纪念地与原监狱、同址多用途。生成统一CMS数据和待核清单，测试中英文地图、分类、搜索、详情、sitemap，再部署并核对线上。不得把研究状态当成事实核验完成。