# 六国数据库增补验收明细（2026-12-27）

本文件记录本轮六国研究候选的处置结果：新增 57 处、更新 3 处、暂缓 33 项、已在库/重复 0 项。
全部新增均通过 `tools/cms_apply.py` 的 `create` 操作写入数据源并重建静态站点，坐标为 2026-12-27 经 Wikipedia/Wikimedia 地理数据或 OpenStreetMap/Nominatim 核对的门牌或入口点。

## 一、新增清单（57 处，ID 309–365）

| ID | 国家 | 中文名 | 英文名 | 状态 | 照片 |
|---|---|---|---|---|---|
| 309 | 英国 | 雷丁监狱 | Reading Gaol | 暂时关闭 | 有（本地化） |
| 310 | 英国 | 卡农门托尔布斯旧监狱酒馆 | Canongate Tolbooth / Tolbooth Tavern | 正常开放 | 有（本地化） |
| 311 | 英国 | 爱丁堡老托尔布斯监狱旧址 | Old Tolbooth site, Edinburgh | 已拆除 | — |
| 312 | 英国 | 什鲁斯伯里监狱 | Shrewsbury Prison | 正常开放 | 有（本地化） |
| 313 | 英国 | 利物浦布赖德韦尔酒馆 | The Bridewell Pub | 正常开放 | — |
| 314 | 英国 | 贝德福德约翰·霍华德雕像 | Statue of John Howard, Bedford | 正常开放 | — |
| 315 | 英国 | 克鲁姆林路旧法院 | Crumlin Road Courthouse | 仅观看外观 | 有（本地化） |
| 316 | 英国 | 约翰·班扬博物馆 | John Bunyan Museum & Library | 特定日期开放 | — |
| 317 | 法国 | 巴士底狱旧址 | Site of the Bastille | 已拆除 | 有（本地化） |
| 318 | 法国 | 巴士底狱自由塔遗迹（亨利-加利广场） | Bastille Liberty Tower remains - Square Henri-Galli | 正常开放 | 有（本地化） |
| 319 | 法国 | 圣拉扎尔监狱旧址（弗朗索瓦丝·萨冈媒体图书馆） | Former Saint-Lazare Prison - Mediatheque Francoise Sagan | 待核 | — |
| 320 | 法国 | 甘冈旧监狱摄影艺术中心（GwinZegal） | GwinZegal Art Centre - Former Guingamp Prison | 正常开放 | 有（本地化） |
| 321 | 法国 | 吕内尔监狱塔博物馆 | Musee de la Tour des Prisons, Lunel | 正常开放 | — |
| 322 | 法国 | 戛纳皇家堡垒铁面人博物馆 | Musee du Masque de fer et du Fort Royal | 特定日期开放 | — |
| 323 | 法国 | 卡迪亚克公爵城堡 | Chateau ducal de Cadillac | 正常开放 | 有（本地化） |
| 324 | 法国 | 安纳西岛宫 | Palais de l'Isle, Annecy | 正常开放 | — |
| 325 | 法国 | 圣米歇尔山修道院 | Abbey of Mont-Saint-Michel | 正常开放 | 有（本地化） |
| 326 | 法国 | 丰特夫罗皇家修道院 | Royal Abbey of Fontevraud | 正常开放 | 有（本地化） |
| 327 | 意大利 | 皮亚诺萨岛阿格里帕监狱 | Pianosa Agrippa Prison | 预约参观 | — |
| 328 | 意大利 | 戈尔戈纳监狱岛 | Gorgona Penal Island | 预约参观 | — |
| 329 | 意大利 | 萨卢佐卡斯蒂利亚监狱记忆博物馆 | La Castiglia - Museo della Memoria Carceraria | 特定日期开放 | 有（本地化） |
| 330 | 意大利 | 阿韦利诺波旁监狱 | Carcere Borbonico di Avellino | 特定日期开放 | — |
| 331 | 意大利 | 威尼斯囚产商店（Store Malefatte e Meraviglie di Rio Terà） | Store Malefatte e Meraviglie di Rio Tera | 特定日期开放 | — |
| 332 | 意大利 | 费内斯特雷莱要塞 | Forte di Fenestrelle | 预约参观 | — |
| 333 | 意大利 | 罗马犯罪学博物馆 | Museo Criminologico di Roma | 待核 | — |
| 334 | 意大利 | InGalera监狱餐厅 | InGalera | 待核 | — |
| 335 | 美国 | 伯灵顿县监狱博物馆 | Burlington County Prison Museum | 特定日期开放 | 有（本地化） |
| 336 | 美国 | 内华达州立监狱 | Nevada State Prison | 特定日期开放 | 有（本地化） |
| 337 | 美国 | 福尔瑟姆监狱博物馆 | Folsom Prison Museum | 特定日期开放 | — |
| 338 | 美国 | 老蒙大拿监狱博物馆 | Old Montana Prison Complex | 暂时关闭 | 有（本地化） |
| 339 | 美国 | 布拉希山州立监狱历史遗址 | Historic Brushy Mountain State Penitentiary | 特定日期开放 | 有（本地化） |
| 340 | 美国 | 俄勒冈电影博物馆 | Oregon Film Museum | 正常开放 | 有（本地化） |
| 341 | 美国 | 胡桃街监狱旧址纪念牌 | Walnut Street Prison Historical Marker | 已拆除 | — |
| 342 | 美国 | 怀俄明领地监狱州立历史遗址 | Wyoming Territorial Prison State Historic Site | 特定日期开放 | 有（本地化） |
| 343 | 美国 | 史密斯堡国家历史遗址 | Fort Smith National Historic Site | 特定日期开放 | 有（本地化） |
| 344 | 美国 | 自由监狱原址复原馆 | Liberty Jail Visitors' Center | 正常开放 | — |
| 345 | 美国 | 查尔斯顿旧城市监狱 | Old City Jail, Charleston | 预约参观 | — |
| 346 | 美国 | 沃拉沃拉堡博物馆监狱展 | Fort Walla Walla Museum - Prison Exhibits | 正常开放 | — |
| 347 | 美国 | 遗产博物馆（蒙哥马利） | The Legacy Museum | 特定日期开放 | — |
| 348 | 美国 | 戴维斯县旋转监狱 | Daviess County Squirrel Cage Jail | 预约参观 | — |
| 349 | 美国 | 新墨西哥州旧主监狱 | Old Main, Penitentiary of New Mexico | 预约参观 | — |
| 350 | 美国 | 格利森监狱 | Gleeson Jail | 待核 | — |
| 351 | 美国 | 曼扎纳尔日裔拘禁营遗址 | Manzanar National Historic Site | 正常开放 | — |
| 352 | 美国 | 图勒湖日裔拘禁营遗址 | Tule Lake National Monument | 待核 | — |
| 353 | 美国 | 心山日裔拘禁营遗址 | Heart Mountain Relocation Center | 待核 | — |
| 354 | 美国 | 米尼多卡日裔拘禁营遗址 | Minidoka National Historic Site | 特定日期开放 | 有（本地化） |
| 355 | 美国 | 托帕兹日裔拘禁营遗址 | Topaz War Relocation Center | 待核 | — |
| 356 | 美国 | 阿马奇（格拉纳达）日裔拘禁营遗址 | Amache National Historic Site | 正常开放 | — |
| 357 | 美国 | 波斯顿日裔拘禁营遗址 | Poston War Relocation Center | 待核 | — |
| 358 | 美国 | 希拉河日裔拘禁营遗址 | Gila River War Relocation Center | 待核 | — |
| 359 | 美国 | 罗韦尔日裔拘禁营遗址 | Rohwer War Relocation Center | 待核 | — |
| 360 | 美国 | 杰罗姆日裔拘禁营遗址 | Jerome War Relocation Center | 待核 | — |
| 361 | 俄罗斯 | 托博尔斯克监狱城堡 | Tobolsk Prison Castle | 特定日期开放 | 有（本地化） |
| 362 | 俄罗斯 | 托木斯克内务人民委员部监狱博物馆 | NKVD Investigation Prison - Centre for Historical Memory | 特定日期开放 | — |
| 363 | 俄罗斯 | 什利谢利堡要塞（旧监狱与新监狱） | Oreshek Fortress - Old and New Prisons | 待核 | — |
| 364 | 俄罗斯 | 莫斯科索洛韦茨基石 | Solovetsky Stone, Moscow | 待核 | 有（本地化） |
| 365 | 俄罗斯 | 阿赫玛托娃纪念雕像 | Anna Akhmatova Monument | 待核 | 有（本地化） |

## 二、更新清单（3 处）

| ID | 条目 | 更新内容 | 来源 |
|---|---|---|---|
| 151 | 阿伯丁托尔布斯博物馆 | 坐标修正为 57.148021, -2.094033；开放状态记为 `closed`（维修闭馆，预计 2027 年春重开）；中英文参观提示与核验日期更新 | sites.aberdeencity.gov.uk/AAGM/plan-your-visit/tolbooth-museum |
| 167 | 克鲁姆林路监狱博物馆 | 修正错误坐标（原 52.940657,-3.63365 位于威尔士）为 54.609467,-5.942164（贝尔法斯特）；补 `open` 状态与官网来源 | OpenStreetMap / crumlinroadgaol.com |
| 298 | 圣斯特凡诺岛波旁监狱 | 补充 2026-07-22 修复后的全景监狱移交市政府、后续工程与开放时间未定；保持 `reservation` | invitalia.it 新闻稿 |

## 三、暂缓 / 不收录清单（33 项候选）

| 候选（中文 / 英文） | 国别 | 处理 | 原因 |
|---|---|---|---|
| 达灵顿囚犯缓刑站 / Darlington Probation Station | 澳大利亚 | 暂缓 | UNESCO 遗产仅给出遗产边界参考坐标，非游客入口；Maria Island 登岛与站点开放待核。 |
| 大北路囚犯道路遗址 / Old Great North Road | 澳大利亚 | 暂缓 | UNESCO 参考坐标为遗产地属性点，实际访点（如 Devines Hill）与入口未核。 |
| 旧总督府及领地 / Old Government House and Domain | 澳大利亚 | 暂缓 | UNESCO 参考坐标非游客入口，国家信托开放日与票务未核。 |
| 布里肯登与伍尔默斯庄园 / Brickendon and Woolmers Estates | 澳大利亚 | 暂缓 | 两处农庄各自入口与开放日未核，UNESCO 点仅为遗产边界参考。 |
| 吕内尔路易·费亚德艺术空间 / Espace Louis Feuillade | 法国 | 暂缓 | 展期、开放时间与入口坐标均无法核实。 |
| 特拉基旧监狱博物馆 / Old Truckee Jail Museum | 美国 | 暂缓 | 仅在阵亡将士纪念日至劳动节周末由志愿者视情况开放，2026–27 年安排与精确入口未核。 |
| 堪萨斯州立监狱旧址 / Historic Kansas State Penitentiary | 美国 | 暂缓 | 导览在现役 Lansing 惩教设施内进行，集合点、年龄限制执行与预约细则未取得官方确认。 |
| 马里科帕县司法博物馆 / Maricopa County Justice Museum | 美国 | 暂缓 | 官网无明确开放安排与坐标，无法核实当前是否仍开放。 |
| 普雷斯顿监狱旅馆 / JailHouse Inn (Preston, MN) | 美国 | 暂缓 | 住宿类条目需核实当前运营、预订与门牌坐标；与 ID 226 新港 Jailhouse Inn 同名但为不同地点，未混同。 |
| 罗克维尔旧监狱旅馆 / Old Jail Inn | 美国 | 暂缓 | 同上：住宿运营、房型与入口坐标未获官方确认。 |
| 克利夫顿牢房旅宿 / The Cell Block | 美国 | 暂缓 | 同上：住宿运营与坐标未核。 |
| 怀科夫监狱旅馆 / Wykoff Jail Haus | 美国 | 暂缓 | 同上：住宿运营与坐标未核。 |
| 泰勒斯福尔斯旧监狱民宿 / Old Jail Bed & Breakfast | 美国 | 暂缓 | 同上：住宿运营与坐标未核。 |
| 黄泉镇监狱套房 / Jailhouse Suites | 美国 | 暂缓 | 仅 Tower 套房明确位于旧监狱建筑内，历史建筑身份与坐标待核。 |
| 埃尔卡德监狱旅馆 / Elkader Jail House Inn | 美国 | 暂缓 | 同上：住宿运营与坐标未核。 |
| 圣吉米尼亚诺旧监狱 / Former San Domenico Prison | 意大利 | 暂缓 | 研究资料所指建筑（城内旧修道院）与 OSM 记录的现役监狱并非同一处，遗址边界与进入方式待核。 |
| 福尔内利旧监狱 / Former Fornelli Prison | 意大利 | 暂缓 | 阿西纳拉岛公园明确注明监狱内部暂不可参观；仅岛域本身可作为徒步目的地，保留待核。 |
| 弗卢林塔楼旅宿 / Flurin | 意大利 | 暂缓 | 属住宿类条目，需按住宿条目流程核实运营、坐标与房型。 |
| 沃尔泰拉狱中剧场 / Compagnia della Fortezza | 意大利 | 暂缓 | 属年度演出活动而非永久地点，2026 夏季已结束、2027 档期未公布，不设固定地图点。 |
| 圣米凯莱感化院 / Carlo Fontana House of Correction, San Michele | 意大利 | 暂缓 | 现为部委办公与修复中建筑群，公众进入范围与开放状态无法核实。 |
| 文托泰内政治流放遗迹 / Ventotene Political Exile Heritage | 意大利 | 暂缓 | 主体流放建筑 1980 年拆除，现存为零散街区标识与专题导览，无单一可定位参观点。 |
| 托博尔斯克囚徒旅舍 / Uznik Hostel | 俄罗斯 | 暂缓 | 研究资料提到旧监狱内 16 床位旅舍，但当前运营与预订渠道未能确认。 |
| 圣彼得堡索洛韦茨基石 / Solovetsky Stone, Saint Petersburg | 俄罗斯 | 暂缓 | 特里茨卡亚广场纪念石坐标与现状未能独立核实（本批已收录莫斯科索洛韦茨基石与阿赫玛托娃雕像两处有可靠坐标的纪念地）。 |
| 政治迫害受害者斯芬克斯纪念碑 / Sphinx Memorial | 俄罗斯 | 暂缓 | 确切地址与现状未能核实。 |
| 哀恸之墙 / Wall of Grief | 俄罗斯 | 暂缓 | 雕塑坐标在俄文维基与 OSM 查询不一致，未能取得可靠入口点，保留待核。 |
| 顿斯科耶墓地 / Donskoye Cemetery memorials | 俄罗斯 | 暂缓 | 墓地面积大、纪念区分散，需实地或馆方指引明确访点，暂不设笼统点位。 |
| 赤塔十二月党人博物馆 / Decembrists Museum, Chita | 俄罗斯 | 暂缓 | 主题为十二月党人苦役与流放，非监狱建筑本体；坐标与开放时间待核。 |
| 沃尔孔斯基家族故居 / Volkonsky House Museum | 俄罗斯 | 暂缓 | 故居纪念主题为流放生活，非监禁场所；入口坐标与开放时间待核。 |
| 特鲁别茨科伊家族故居博物馆 / Trubetskoy House Museum | 俄罗斯 | 暂缓 | 建筑与原居住关系、入口坐标待核。 |
| 契诃夫《萨哈林岛》文学艺术博物馆 / Chekhov Sakhalin Island Book Museum | 俄罗斯 | 暂缓 | 文学博物馆，非监狱遗址；坐标与开放安排待核。 |
| 科雷马记忆博物馆 / Kolyma Memory Museum | 俄罗斯 | 暂缓 | 位于亚戈德诺耶，运营与预约方式近年变动，未能核实当前开放。 |
| 卡德克昌废弃矿业城镇 / Kadykchan | 俄罗斯 | 暂缓 | 废弃城镇存在坍塌建筑与矿井风险，且并非营区本体；仅适合作为专题阅读，不建议作为参观点收录。 |
| 纳瓦尔尼墓地 / Alexei Navalny grave | 俄罗斯 | 暂缓 | 葬于莫斯科鲍里索沃公墓，具体墓位坐标、墓地管理与悼念访问条件敏感且无法核实，暂不设地图点。 |

## 四、重复与已在库核查

- 90 条候选与现有 307 条目录按名称、英文名、地址与坐标比对：唯一精确同名项为「Jailhouse Inn」，命中 ID 226（罗得岛州纽波特，13 Marlborough Street）；本轮美国明尼苏达州普雷斯顿 JailHouse Inn 已作为独立候选暂缓，未与 ID 226 合并。
- 意大利 ID 297–305 九处已入库条目未重复新增；澳大利亚 ID 306–308 三处已由此前批次入库，本次勘误/补录之间无重叠。
- 「克鲁姆林路旧法院」（新增 ID 315）与既有 ID 167「克鲁姆林路监狱博物馆」为克鲁姆林路两侧不同建筑，均保留。
- 「戴维斯县旋转监狱」（ID 348）与既有 ID 239「蒙哥马利县旋转监狱」（印第安纳州克劳福德维尔）、ID 220「爱荷华州松鼠笼监狱」（康瑟尔布拉夫斯）为不同地点。
- 「圣米歇尔山修道院」（ID 325）与既有 ID 127「圣米歇尔监狱」（法国图卢兹）无关，后者为图卢兹全景监狱。
- 「布拉希山州立监狱」（ID 339）与既有 ID 238「密苏里州立监狱博物馆」等无重叠。

## 五、图片来源与版权核查

| 条目 ID | 本地文件 | 作者 | 许可 | 来源文件页 |
|---|---|---|---|---|
| 309 | intake-uk-reading-gaol.jpg | Andrew Smith | CC BY-SA 2.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Reading_Prison_1.JPG |
| 310 | intake-uk-canongate-tolbooth.jpg | Kilnburn | Attribution · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Canongate_Tolbooth,_Edinburgh.jpg |
| 312 | intake-uk-shrewsbury-prison.jpg | Nabokov | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Shrewsbury_Prison1.JPG |
| 315 | intake-uk-crumlin-courthouse.jpg | Keresaspa | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Crumlin_Road_courthouse.png |
| 317 | intake-fr-bastille.jpg | Guillaume Flament | CC BY-SA 4.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Place_de_la_Bastille,_avril_2021.jpg |
| 318 | intake-fr-henri-galli.jpg | Mbzt | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:P1220204_Paris_IV_square_Henri-Galli_rwk.jpg |
| 320 | intake-fr-guingamp-gwinzegal.jpg | GO69 | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Guingamp_(22)_Ancienne_prison_02.JPG |
| 323 | intake-fr-cadillac.jpg | Fabien.lotte | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Château_des_ducs_d'épernons_-_Cadillac.jpg |
| 325 | intake-fr-mont-saint-michel.jpg | Ikmo-ned | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:FranceNormandieLeMontSaintMichelAbbaye.jpg |
| 326 | intake-fr-fontevraud.jpg | Pierre Mairé (PixAile.com) | CC BY 2.5 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Fontevraud3.jpg |
| 329 | intake-it-saluzzo-castiglia.jpg | Geobia | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:2480SaluzzoCastiglia.jpg |
| 335 | intake-us-burlington-prison.jpg | Nathaniel R. Ewan (HABS) | Public domain · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Burlington_County_Prison,_128_High_Street,_Mount_Holly_(Burlington_County,_New_Jersey).jpg |
| 336 | intake-us-nevada-state-prison.jpg | USGS The National Map | Public domain · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Nevada_State_Prison_USGS.jpeg |
| 338 | intake-us-old-montana-prison.jpg | Tanankyo | Public domain · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:OldMTPrisonT7CB1.jpg |
| 339 | intake-us-brushy-mountain.jpg | Michael Hodge | CC BY 2.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Brushy_Mountain_State_Prison.jpg |
| 340 | intake-us-oregon-film-museum.jpg | Another Believer | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Oregon_Film_Museum,_County_Jail,_Astoria.JPG |
| 342 | intake-us-wyoming-territorial-prison.jpg | US HABS（摄影者不详）· Public domain | Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Wyoming_Territorial_Penitentiary_HABS_WY1.jpg |
| 343 | intake-us-fort-smith.jpg | Photolitherland (Chris Litherland) | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Fortsmithhist.jpg |
| 354 | intake-us-minidoka.jpg | Tamanoeconomico | CC BY-SA 4.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Minidoka_National_Historic_Site_(Entrance).jpg |
| 361 | intake-ru-tobolsk-prison.jpg | Evgeny72rus | CC BY-SA 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Turemniy_zamok.JPG |
| 364 | intake-ru-moscow-solovetsky-stone.jpg | Andy House | CC BY-SA 2.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Solovetsky_Stone_-_Moscow.jpg |
| 365 | intake-ru-akhmatova-monument.jpg | Andris Malygin | CC BY 3.0 · Wikimedia Commons | https://commons.wikimedia.org/wiki/File:Tsentralny_District,_St_Petersburg,_Russia_-_panoramio_(252).jpg |

说明：22 张照片均取自 Wikimedia Commons，已逐一核对文件页作者与许可（CC BY / CC BY-SA / 公有领域），经 GitHub Actions 从 Commons 下载后由 Pillow 压缩至最长边 ≤1400 px 的 JPEG（质量 84，渐进式）并存入仓库根目录，页面使用 `assets/places/<id>.webp` 与 `assets/share/place-<id>.jpg` 派生图。CC BY 与 CC BY-SA 署名已写入 `imageCredit` / `imageCreditEn` 并链接回原始文件页；CC BY-SA 衍生图随项目许可同条件共享。57 处新增中 22 处有合规照片，其余 35 处暂无可用合规照片，未虚构照片与署名。

## 六、构建与验证记录

- `python tools/cms_apply.py`（经 `apply_request`）执行 60 个操作（57 create + 3 update），重建：英文 schema、详情页 678 个、住宿页、主题/国家/城市页、首页预渲染、搜索索引、sitemap（838 URL）。
- `python tests/test_cms.py`：全部通过。
- `python tests/test_seo.py`：全部通过（已把旧快照 295/212/270/168 等更新为 364/247/339/185，并更新 sitemap 与搜索索引计数）。
- `python tests/test_pages.py`：全部通过（搜索索引 364 处）。
- `python tests/test_atlas.py`：全部通过（筛选计数 已核 95 / 待核 264 / 暂停开放 5；英文路线 13 条）。
- `python tests/test_architecture.py`、`test_home.py`、`test_route_layout.py`、`test_uk_route.py`、`test_france_route.py`、`test_italy_route.py`、`test_usa_route.py`、`test_russia_route.py`、`test_australia_route.py`：全部通过。
- 顺带修复：`tools/cms_apply.py` 的 `ZH_FIELDS` 增加 `sources`，使新增条目可携带来源引用；`tools/place_registry.py` 为无图条目回退到站点默认分享图，修复无图条目 `og:image` 指向缺失文件的问题（此前影响 ID 151 在内 117 条）。

