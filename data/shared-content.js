/* PRISON ART · 共享内容数据（单一数据源，多处引用）
 * places / articles 的 sections 决定首页栏目归属（可多标签）；placeTags 是二级分类标签；
 * featured 是首页「监狱可以这么玩」精选体验卡；filters 定义各栏目二级分类。
 * 首页（home-sections.js）、预渲染（tools/prerender_home.py）读取同一份数据。
 */
window.PRISON_SHARED = {
 "sections": {
  "discover": "监狱可以这么玩",
  "museums": "博物馆与文化空间",
  "stay": "住在监狱",
  "eat": "吃在监狱",
  "routes": "跟着监狱去旅行",
  "heritage": "消失的监狱",
  "stories": "高墙内外的故事",
  "map": "世界监狱博物馆地图",
  "merch": "监狱文创&纪念品"
 },
 "places": {
  "28": {
   "sections": [
    "stay"
   ]
  },
  "296": {
   "sections": [
    "eat"
   ]
  },
  "55": {
   "sections": [
    "heritage",
    "eat"
   ]
  },
  "219": {
   "sections": [
    "stay",
    "eat"
   ]
  },
  "173": {
   "sections": [
    "stay",
    "eat"
   ]
  },
  "185": {
   "sections": [
    "stay",
    "eat"
   ]
  },
  "192": {
   "sections": [
    "stay",
    "eat"
   ]
  },
  "140": {
   "sections": [
    "stay",
    "eat",
    "museums"
   ]
  },
  "106": {
   "sections": [
    "stay",
    "eat"
   ]
  },
  "118": {
   "sections": [
    "stay",
    "discover"
   ]
  },
  "273": {
   "sections": [
    "stay",
    "discover"
   ]
  },
  "45": {
   "sections": [
    "discover",
    "museums"
   ]
  },
  "263": {
   "sections": [
    "discover",
    "museums"
   ]
  },
  "25": {
   "sections": [
    "merch"
   ]
  },
  "27": {
   "sections": [
    "museums"
   ]
  },
  "57": {
   "sections": [
    "museums"
   ]
  },
  "4": {
   "sections": [
    "museums"
   ]
  },
  "233": {
   "sections": [
    "museums"
   ]
  },
  "24": {
   "sections": [
    "museums"
   ]
  },
  "241": {
   "sections": [
    "museums"
   ]
  },
  "56": {
   "sections": [
    "museums"
   ]
  },
  "274": {
   "sections": [
    "discover"
   ]
  },
  "176": {
   "sections": [
    "museums"
   ]
  },
  "177": {
   "sections": [
    "museums"
   ]
  },
  "166": {
   "sections": [
    "museums"
   ]
  },
  "264": {
   "sections": [
    "museums"
   ]
  },
  "60": {
   "sections": [
    "discover"
   ]
  },
  "178": {
   "sections": [
    "heritage"
   ]
  },
  "297": {
   "sections": [
    "museums"
   ]
  },
  "298": {
   "sections": [
    "museums"
   ]
  },
  "299": {
   "sections": [
    "museums"
   ]
  },
  "300": {
   "sections": [
    "museums"
   ]
  },
  "301": {
   "sections": [
    "museums"
   ]
  },
  "302": {
   "sections": [
    "museums"
   ]
  },
  "303": {
   "sections": [
    "museums"
   ]
  },
  "304": {
   "sections": [
    "museums"
   ]
  },
  "305": {
   "sections": [
    "museums"
   ]
  },
  "306": {
   "sections": [
    "museums"
   ]
  },
  "307": {
   "sections": [
    "museums"
   ]
  },
  "308": {
   "sections": [
    "museums"
   ]
  },
  "310": {
   "sections": [
    "eat"
   ]
  },
  "312": {
   "sections": [
    "museums"
   ]
  },
  "313": {
   "sections": [
    "eat"
   ]
  },
  "316": {
   "sections": [
    "museums"
   ]
  },
  "320": {
   "sections": [
    "museums"
   ]
  },
  "321": {
   "sections": [
    "museums"
   ]
  },
  "322": {
   "sections": [
    "museums"
   ]
  },
  "323": {
   "sections": [
    "museums"
   ]
  },
  "324": {
   "sections": [
    "museums"
   ]
  },
  "325": {
   "sections": [
    "museums"
   ]
  },
  "326": {
   "sections": [
    "museums"
   ]
  },
  "327": {
   "sections": [
    "museums"
   ]
  },
  "328": {
   "sections": [
    "museums"
   ]
  },
  "329": {
   "sections": [
    "museums"
   ]
  },
  "330": {
   "sections": [
    "museums"
   ]
  },
  "331": {
   "sections": [
    "merch"
   ]
  },
  "332": {
   "sections": [
    "museums"
   ]
  },
  "333": {
   "sections": [
    "museums"
   ]
  },
  "334": {
   "sections": [
    "eat"
   ]
  },
  "335": {
   "sections": [
    "museums"
   ]
  },
  "336": {
   "sections": [
    "museums"
   ]
  },
  "337": {
   "sections": [
    "museums"
   ]
  },
  "338": {
   "sections": [
    "museums"
   ]
  },
  "339": {
   "sections": [
    "museums",
    "eat"
   ]
  },
  "340": {
   "sections": [
    "museums"
   ]
  },
  "342": {
   "sections": [
    "museums"
   ]
  },
  "343": {
   "sections": [
    "museums"
   ]
  },
  "344": {
   "sections": [
    "museums"
   ]
  },
  "345": {
   "sections": [
    "museums"
   ]
  },
  "346": {
   "sections": [
    "museums"
   ]
  },
  "347": {
   "sections": [
    "museums"
   ]
  },
  "348": {
   "sections": [
    "museums"
   ]
  },
  "349": {
   "sections": [
    "museums"
   ]
  },
  "350": {
   "sections": [
    "museums"
   ]
  },
  "351": {
   "sections": [
    "museums"
   ]
  },
  "352": {
   "sections": [
    "museums"
   ]
  },
  "353": {
   "sections": [
    "museums"
   ]
  },
  "354": {
   "sections": [
    "museums"
   ]
  },
  "355": {
   "sections": [
    "museums"
   ]
  },
  "356": {
   "sections": [
    "museums"
   ]
  },
  "357": {
   "sections": [
    "museums"
   ]
  },
  "358": {
   "sections": [
    "museums"
   ]
  },
  "359": {
   "sections": [
    "museums"
   ]
  },
  "360": {
   "sections": [
    "museums"
   ]
  },
  "361": {
   "sections": [
    "museums"
   ]
  },
  "362": {
   "sections": [
    "museums"
   ]
  },
  "363": {
   "sections": [
    "museums"
   ]
  },
  "364": {
   "sections": [
    "museums"
   ]
  },
  "365": {
   "sections": [
    "museums"
   ]
  }
 },
 "articles": {
  "12": {
   "sections": [
    "eat"
   ]
  },
  "29": {
   "sections": [
    "heritage",
    "eat"
   ]
  },
  "27": {
   "sections": [
    "heritage"
   ]
  },
  "31": {
   "sections": [
    "heritage",
    "museums"
   ]
  },
  "36": {
   "sections": [
    "stories",
    "heritage"
   ]
  },
  "10": {
   "sections": [
    "stories",
    "routes"
   ]
  },
  "25": {
   "sections": [
    "stories"
   ]
  },
  "5": {
   "sections": [
    "routes",
    "museums"
   ]
  },
  "6": {
   "sections": [
    "routes",
    "museums",
    "eat"
   ]
  },
  "1": {
   "sections": [
    "routes",
    "heritage"
   ]
  },
  "3": {
   "sections": [
    "routes",
    "heritage"
   ]
  },
  "4": {
   "sections": [
    "routes",
    "heritage"
   ]
  },
  "8": {
   "sections": [
    "routes"
   ]
  },
  "35": {
   "sections": [
    "discover",
    "heritage"
   ]
  },
  "13": {
   "sections": [
    "discover"
   ]
  }
 },
 "cards": {
  "eat": [
   {
    "articleId": 12,
    "place": "监狱精酿",
    "title": "监狱私酿，走一个？",
    "text": "从《肖申克的救赎》里的一箱冰啤酒，到英语中的 Pruno「马桶酒」、意大利戈尔格纳监狱葡萄园、日本网走监狱啤酒——酿得好，可能就是自由的味道。",
    "links": [
     {
      "label": "全文 ↗",
      "href": "essays/prison-pruno.html"
     }
    ]
   },
   {
    "placeId": 55,
    "place": "监狱餐厅 · 马来西亚 · 吉隆坡",
    "title": "半山芭旧大门与 CHEF KECIK",
    "text": "原监狱大门合围出一间面包坊与咖啡馆，铁网窗旁卖牛角包。同一座监狱的残门，也是城市里「消失的监狱」的见证；另一篇《舌尖上的监狱之伦敦篇》记录本顿维尔监狱的狱中饮食。",
    "links": [
     {
      "label": "牛角包与监狱大门 ↗",
      "href": "stories.html#pudu"
     },
     {
      "label": "舌尖上的监狱 ↗",
      "href": "https://prison-art.cn/8.48",
      "external": true
     }
    ]
   },
   {
    "placeId": 219,
    "place": "旧监狱里的餐厅 · 欧美",
    "title": "在铁栅与牢房之间吃饭",
    "text": "波士顿自由酒店（原查尔斯街监狱）的餐厅以铁栅装饰；荷兰法伦酒店设 D’arrêt 餐厅，赫塔利耶监狱酒店设 Damianz 餐厅。",
    "links": [
     {
      "mapId": 219,
      "href": "atlas.html?museum=219"
     },
     {
      "mapId": 185,
      "href": "atlas.html?museum=185"
     },
     {
      "mapId": 192,
      "href": "atlas.html?museum=192"
     }
    ]
   }
  ],
  "stay": [
   {
    "placeId": 219,
    "image": "1. 自由酒店（The Liberty Hotel）.jpg",
    "place": "美国 · 波士顿",
    "title": "自由酒店 The Liberty Hotel",
    "text": "1851 年查尔斯街监狱改建，中央圆形大厅、瞭望塔与牢房铁栅被完整保留；周三历史导览仅限住客预约。",
    "links": [
     {
      "mapId": 219,
      "href": "atlas.html?museum=219"
     }
    ]
   },
   {
    "placeId": 173,
    "image": "4. 牛津马尔梅森监狱（Malmaison Oxford）.webp",
    "place": "英国 · 牛津",
    "title": "马尔梅森监狱酒店",
    "text": "牛津城堡内的 A 翼提供原牢房改造的客房，另有非牢房房型；酒店设餐厅与酒吧。",
    "links": [
     {
      "mapId": 173,
      "href": "atlas.html?museum=173"
     }
    ]
   },
   {
    "placeId": 183,
    "image": "7.英国波德明监狱（Bodmin Jail Hotel）.jpg",
    "place": "英国 · 波德明",
    "title": "波德明监狱酒店",
    "text": "由三间原牢房合并而成的客房，保留石墙与铁门，旁边另有监狱历史展览。",
    "links": [
     {
      "mapId": 183,
      "href": "atlas.html?museum=183"
     }
    ]
   },
   {
    "placeId": 148,
    "image": "14.卡塔亚诺卡监狱主题酒店（Katajanokka Hotel）2_.jpg",
    "place": "芬兰 · 赫尔辛基",
    "title": "卡塔亚诺卡监狱主题酒店",
    "text": "原赫尔辛基县监狱红砖建筑，106 间客房与餐厅；原牢房房型需另行确认。",
    "links": [
     {
      "mapId": 148,
      "href": "atlas.html?museum=148"
     }
    ]
   },
   {
    "placeId": 185,
    "image": "16.法伦酒店（The Fallon Hotel）.png",
    "place": "荷兰 · 阿尔克马尔",
    "title": "法伦酒店 The Fallon Hotel",
    "text": "2020 年由旧监狱改建的四星酒店，设 D’arrêt 餐厅，保留监狱建筑元素。",
    "links": [
     {
      "mapId": 185,
      "href": "atlas.html?museum=185"
     }
    ]
   },
   {
    "placeId": 273,
    "image": "25. 弗里曼特尔监狱青年旅舍（Fremantle Prison YHA）.jpg",
    "place": "澳大利亚 · 弗里曼特尔",
    "title": "弗里曼特尔监狱青年旅舍",
    "text": "原女子监区，提供真实牢房房型及新建客房；白天看监狱建筑、预约晚间火把导览，夜里住进旧监狱。",
    "links": [
     {
      "mapId": 273,
      "href": "atlas.html?museum=273"
     }
    ]
   }
  ],
  "museums": [
   {
    "placeId": 4,
    "place": "中国 · 大连旅顺",
    "title": "旅顺日俄监狱旧址博物馆",
    "text": "前身为俄日殖民时期中国东北最大的监狱，旧址保存完整，免费开放。",
    "links": [
     {
      "mapId": 4,
      "href": "atlas.html?museum=4"
     }
    ]
   },
   {
    "placeId": 233,
    "place": "美国 · 费城",
    "title": "东州监狱",
    "text": "19 世纪「单独监禁」改革理念的代表建筑，现作为历史遗址开放，含音频导览。",
    "links": [
     {
      "mapId": 233,
      "href": "atlas.html?museum=233"
     }
    ]
   }
  ]
 },
 "galleries": {
  "stay": [
   {
    "placeId": 219,
    "image": "1. 自由酒店（The Liberty Hotel）.jpg",
    "name": "自由酒店（The Liberty Hotel）",
    "country": "美国",
    "hint": "原查尔斯街监狱 · 中央大厅与牢房餐厅"
   },
   {
    "placeId": 173,
    "image": "4. 牛津马尔梅森监狱（Malmaison Oxford）.webp",
    "name": "牛津马尔梅森监狱酒店（Malmaison Oxford）",
    "country": "英国",
    "hint": "牛津城堡 A 翼 · 原牢房客房"
   },
   {
    "placeId": 183,
    "image": "7.英国波德明监狱（Bodmin Jail Hotel）.jpg",
    "name": "波德明监狱酒店（Bodmin Jail Hotel）",
    "country": "英国",
    "hint": "三间原牢房合并为客房"
   },
   {
    "placeId": 148,
    "image": "14.卡塔亚诺卡监狱主题酒店（Katajanokka Hotel）2_.jpg",
    "name": "卡塔亚诺卡监狱主题酒店（Katajanokka Hotel）",
    "country": "芬兰",
    "hint": "原赫尔辛基县监狱 · 106 间客房"
   },
   {
    "placeId": 185,
    "image": "16.法伦酒店（The Fallon Hotel）.png",
    "name": "法伦酒店（The Fallon Hotel）",
    "country": "荷兰",
    "hint": "原 Schutterswei 监狱 · D’arrêt 餐厅"
   },
   {
    "placeId": 192,
    "image": "17.赫塔利耶监狱酒店（Hotel Het Arresthuis）.jpg",
    "name": "赫塔利耶监狱酒店（Hotel Het Arresthuis）",
    "country": "荷兰",
    "hint": "原牢房合并客房 · Damianz 餐厅"
   },
   {
    "placeId": 140,
    "image": "12. 兰霍尔曼酒店（Långholmen Hotell & Vandrarhem）.jpg",
    "name": "兰霍尔曼酒店（Långholmen Hotell）",
    "country": "瑞典",
    "hint": "原监狱 · 酒店、旅舍与博物馆"
   },
   {
    "placeId": 143,
    "image": "11.巴拉巴斯酒店（Barabas Hotel Luzern）.png",
    "name": "巴拉巴斯酒店（Barabas Hotel Luzern）",
    "country": "瑞士",
    "hint": "60 间牢房房型 · 27 号牢房壁画"
   },
   {
    "placeId": 106,
    "image": "9.威尔米娜酒店.png",
    "name": "威尔米娜酒店（Wilmina Hotel）",
    "country": "德国",
    "hint": "前女子监狱 · 艺术文化空间"
   },
   {
    "placeId": 118,
    "image": "22.卡罗斯塔酒店（Karosta Prison Hotel）.jpg",
    "name": "卡罗斯塔酒店（Karosta Prison Hotel）",
    "country": "拉脱维亚",
    "hint": "预约制牢房住宿 · Behind Bars"
   },
   {
    "placeId": 120,
    "image": "21.塞丽卡酒店（Hostel Celica）.jpg",
    "name": "塞丽卡酒店（Hostel Celica）",
    "country": "斯洛文尼亚",
    "hint": "艺术家改造的军事监狱牢房"
   },
   {
    "placeId": 273,
    "image": "25. 弗里曼特尔监狱青年旅舍（Fremantle Prison YHA）.jpg",
    "name": "弗里曼特尔监狱青年旅舍（Fremantle Prison YHA）",
    "country": "澳大利亚",
    "hint": "原女子监区 · 真实牢房房型"
   },
   {
    "placeId": 204,
    "image": "3.渥太华监狱酒店（HI Ottawa Jail Hostel）.jpg",
    "name": "渥太华监狱酒店（HI Ottawa Jail Hostel）",
    "country": "加拿大",
    "hint": "1862 年石砌监狱 · 单人及双人牢房"
   },
   {
    "placeId": 226,
    "image": "2.新港监狱酒店（Jailhouse Inn）.jpg",
    "name": "新港监狱酒店（Jailhouse Inn）",
    "country": "美国",
    "hint": "1772 年旧监狱 · 23 间现代客房"
   },
   {
    "placeId": 280,
    "image": "24.艾迪娜公寓酒店（Adina Apartment Hotel Pentridge Melbourne）.jpg",
    "name": "艾迪娜公寓酒店（Adina Apartment Hotel Pentridge）",
    "country": "澳大利亚",
    "hint": "Pentridge 旧监狱园区公寓酒店"
   },
   {
    "placeId": 282,
    "image": "26.老甘比亚山监狱酒店.jpg",
    "name": "老甘比亚山监狱酒店",
    "country": "澳大利亚",
    "hint": "原牢房双人房、家庭房与宿舍"
   },
   {
    "placeId": 267,
    "image": "27. 新西兰青旅（Jailhouse Accommodation）.jpg",
    "name": "新西兰监狱青旅（Jailhouse Accommodation）",
    "country": "新西兰",
    "hint": "原阿丁顿监狱 · 步行可达火车站"
   },
   {
    "placeId": 174,
    "image": "6.Clink 78旅馆.jpg",
    "name": "Clink 78旅馆",
    "country": "英国",
    "hint": "伦敦 Clink 78 · 翻修中"
   },
   {
    "placeId": 175,
    "image": "5.法院大楼酒店（Courthouse Hotel London）.jpg",
    "name": "法院大楼酒店（Courthouse Hotel London）",
    "country": "英国",
    "hint": "原法院改建 · 酒吧保留拘留室"
   },
   {
    "placeId": 160,
    "image": "8.布赖德韦尔卡罗短租公寓（Caro Short Stay Main Bridewell）.jpg",
    "name": "布赖德韦尔卡罗短租公寓",
    "country": "英国",
    "hint": "Bridewell 旧监狱短租公寓"
   },
   {
    "placeId": 112,
    "image": "10.Alcatraz Hotel.jpg",
    "name": "恶魔岛酒店（Alcatraz Hotel）",
    "country": "德国",
    "hint": "牢房、舒适客房及套房"
   },
   {
    "placeId": 78,
    "image": "13.霍尔森斯监狱酒店.jpg",
    "name": "霍尔森斯监狱酒店",
    "country": "丹麦",
    "hint": "原医务区 22 间客房 · 毗邻博物馆"
   },
   {
    "placeId": 74,
    "image": "20.土耳其四季酒店.jpg",
    "name": "土耳其四季酒店",
    "country": "土耳其",
    "hint": "1918 年建筑 · 西南翼保留历史元素"
   },
   {
    "placeId": 121,
    "image": "23.阿尔卡特兹监狱青旅（Alcatraz Jail Hostel）.jpg",
    "name": "阿尔卡特兹监狱青旅（Alcatraz Jail Hostel）",
    "country": "格鲁吉亚",
    "hint": "第比利斯旧监狱改造青旅"
   },
   {
    "placeId": 184,
    "image": "19.阿里比青年旅舍（Alibi Hostel）.jpg",
    "name": "阿里比青年旅舍（Alibi Hostel）",
    "country": "荷兰",
    "hint": "1875 年监区 · 牢房旅舍与图书馆"
   },
   {
    "placeId": 186,
    "image": "15.劳埃德酒店（Lloyd Hotel ）.jpg",
    "name": "劳埃德酒店（Lloyd Hotel）",
    "country": "荷兰",
    "hint": "最初为航运公司兴建 · 监禁历史待核查"
   },
   {
    "placeId": 187,
    "image": "18.看守所酒店（Huis van Bewaring Hotel ）.jpg",
    "name": "看守所酒店（Huis van Bewaring Hotel）",
    "country": "荷兰",
    "hint": "32 间客房 · 监区主题房型"
   },
   {
    "placeId": 28,
    "image": "奈良少年刑务所.jpg",
    "name": "虹夕诺雅 奈良监狱（HOSHINOYA Nara Prison）",
    "country": "日本",
    "hint": "旧奈良监狱 · 48 间套房由独居牢房改造"
   }
  ],
  "museums": [
   {
    "placeId": 55,
    "image": "吉隆坡半山芭监狱遗址.jpg",
    "name": "吉隆坡半山芭监狱遗址",
    "country": "马来西亚",
    "hint": "仅存旧门 · 今 CHEF KECIK 面包坊"
   },
   {
    "placeId": 57,
    "image": "kota Jail.jpg",
    "name": "哥打监狱博物馆",
    "country": "马来西亚",
    "hint": "殖民时期监狱博物馆"
   },
   {
    "placeId": 26,
    "image": "江户传马町牢屋敷.jpg",
    "name": "江户传马町牢屋敷",
    "country": "日本",
    "hint": "江户时代牢屋敷遗址"
   },
   {
    "placeId": 34,
    "image": "巨济岛战俘营.jpg",
    "name": "韩国巨济岛战俘营",
    "country": "韩国",
    "hint": "战俘营历史纪念馆"
   },
   {
    "placeId": 49,
    "image": "圣迭戈古堡.jpg",
    "name": "圣迭戈古堡",
    "country": "菲律宾",
    "hint": "西班牙殖民时期古堡监狱"
   },
   {
    "placeId": 54,
    "image": "富国岛监狱.jpg",
    "name": "富国岛监狱",
    "country": "越南",
    "hint": "法属殖民时期监狱遗址"
   },
   {
    "placeId": 75,
    "image": "土耳其·乌鲁贾拉尔监狱博物馆.jpg",
    "name": "土耳其·乌鲁贾拉尔监狱博物馆",
    "country": "土耳其",
    "hint": "奥斯曼时期监狱博物馆"
   },
   {
    "placeId": 90,
    "image": "十字监狱（kresty）.jpg",
    "name": "十字监狱（Kresty）",
    "country": "俄罗斯",
    "hint": "圣彼得堡「十字」监狱"
   },
   {
    "placeId": 119,
    "image": "斯塔里·皮斯卡监狱博物馆.jpg",
    "name": "斯洛文尼亚·斯塔里- 皮斯卡监狱博物馆",
    "country": "斯洛文尼亚",
    "hint": "混凝土政治监狱博物馆"
   },
   {
    "placeId": 194,
    "image": "西班牙莫雷利亚监狱.jpg",
    "name": "西班牙·莫雷利亚监狱",
    "country": "西班牙",
    "hint": "山城中的旧监狱"
   },
   {
    "placeId": 263,
    "image": "瓦尔帕莱索文化公园.jpg",
    "name": "瓦尔帕莱索文化公园",
    "country": "智利",
    "hint": "旧监狱变成公共文化公园"
   },
   {
    "placeId": 275,
    "image": "老达博监狱.jpg",
    "name": "老达博监狱",
    "country": "澳大利亚",
    "hint": "19 世纪流放监狱遗址"
   },
   {
    "placeId": 284,
    "image": "澳大利亚里士满监狱.jpg",
    "name": "澳大利亚里士满监狱",
    "country": "澳大利亚",
    "hint": "殖民时期监狱建筑"
   },
   {
    "placeId": 19,
    "image": "福州梅园监狱.jpg",
    "name": "福州梅园监狱",
    "country": "中国",
    "hint": "福州梅园监狱"
   },
   {
    "placeId": 41,
    "image": "日惹Wirogunan监狱.jpg",
    "name": "日惹Wirogunan监狱",
    "country": "印度尼西亚",
    "hint": "殖民时期监狱改博物馆"
   },
   {
    "placeId": 37,
    "image": "布鲁岛.jpg",
    "name": "布鲁岛",
    "country": "印度尼西亚",
    "hint": "流放岛监狱遗址"
   },
   {
    "placeId": 39,
    "image": "泗水penjara废弃监狱.jpg",
    "name": "泗水古城penjara监狱",
    "country": "印度尼西亚",
    "hint": "废弃监狱建筑"
   },
   {
    "placeId": 70,
    "image": "伊拉克·阿姆纳·索拉卡博物馆.jpg",
    "name": "伊拉克·阿姆纳·索拉卡博物馆",
    "country": "伊拉克",
    "hint": "改建为博物馆的旧监狱"
   },
   {
    "placeId": 102,
    "image": "奥地利·毛特豪森纪念馆.jpg",
    "name": "奥地利·毛特豪森纪念馆",
    "country": "奥地利",
    "hint": "纳粹集中营纪念地"
   },
   {
    "placeId": 257,
    "image": "圣奥古斯丁旧监狱博物馆.jpg",
    "name": "圣奥古斯丁旧监狱博物馆",
    "country": "美国",
    "hint": "旧监狱历史博物馆"
   },
   {
    "placeId": 210,
    "image": "尼加拉瓜 传统与传说博物馆.jpg",
    "name": "尼加拉瓜·传统与传说博物馆",
    "country": "尼加拉瓜",
    "hint": "旧监狱与传说博物馆"
   },
   {
    "placeId": 207,
    "image": "布兰普顿监狱.jpg",
    "name": "布兰普顿监狱",
    "country": "加拿大",
    "hint": "19 世纪监狱建筑"
   },
   {
    "placeId": 283,
    "image": "罗斯女子工厂.jpg",
    "name": "罗斯女子工厂",
    "country": "澳大利亚",
    "hint": "流放女犯工厂旧址"
   },
   {
    "placeId": 277,
    "image": "澳大利亚司法与警察博物馆.jpg",
    "name": "澳大利亚司法与警察博物馆",
    "country": "澳大利亚",
    "hint": "司法与警察历史博物馆"
   },
   {
    "placeId": 27,
    "image": "明治博物馆村.jpg",
    "name": "明治博物馆村",
    "country": "日本",
    "hint": "明治村迁移保存的监狱建筑"
   },
   {
    "placeId": 29,
    "image": "广岛拘置役外墙壁画.jpg",
    "name": "广岛拘置役外墙壁画",
    "country": "日本",
    "hint": "监狱外墙壁画"
   },
   {
    "placeId": 30,
    "image": "福冈旧三池集治监外墙.jpg",
    "name": "福冈旧三池集治监外墙",
    "country": "日本",
    "hint": "旧三池集治监外墙"
   },
   {
    "placeId": 31,
    "image": "长崎监狱浦上分局.jpg",
    "name": "浦上分局遗址",
    "country": "日本",
    "hint": "长崎监狱浦上分局遗址"
   },
   {
    "placeId": 33,
    "image": "益山监狱拍摄基地.jpg",
    "name": "益山监狱拍摄基地",
    "country": "韩国",
    "hint": "监狱题材拍摄基地"
   },
   {
    "placeId": 36,
    "image": "法塔希拉博物馆.jpg",
    "name": "雅加达历史博物馆",
    "country": "印尼",
    "hint": "监狱改建的博物馆"
   },
   {
    "placeId": 38,
    "image": "万隆班丘伊监狱遗址.jpg",
    "name": "万隆班丘伊监狱遗址",
    "country": "印度尼西亚",
    "hint": "班丘伊监狱遗址"
   },
   {
    "placeId": 50,
    "image": "索尔索贡省博物馆.jpg",
    "name": "索尔索贡省博物馆",
    "country": "菲律宾",
    "hint": "省博物馆与监狱历史"
   },
   {
    "placeId": 35,
    "image": "5.18自由公园.jpg",
    "name": "5・18 自由公园",
    "country": "韩国",
    "hint": "纪念馆与自由公园"
   },
   {
    "placeId": 201,
    "image": "assets/places/201.webp",
    "name": "丹吉尔卡斯巴当代艺术博物馆",
    "country": "摩洛哥",
    "hint": "17 世纪监狱改建的当代艺术馆"
   },
   {
    "placeId": 113,
    "image": "assets/places/113.webp",
    "name": "罗马圣天使堡",
    "country": "意大利",
    "hint": "哈德良陵墓 · 教宗堡垒与监狱"
   },
   {
    "placeId": 176,
    "image": "assets/places/176.webp",
    "name": "伦敦塔",
    "country": "英国",
    "hint": "皇家堡垒 · 曾关押王公囚徒"
   },
   {
    "placeId": 128,
    "image": "assets/places/128.webp",
    "name": "伊夫堡",
    "country": "法国",
    "hint": "马赛外海的岛屿要塞与监狱"
   },
   {
    "placeId": 157,
    "image": "assets/places/157.webp",
    "name": "兰开斯特城堡",
    "country": "英国",
    "hint": "城堡内的旧法庭与郡监狱"
   },
   {
    "placeId": 144,
    "image": "assets/places/144.webp",
    "name": "考纳斯第九堡",
    "country": "立陶宛",
    "hint": "沙俄要塞 · 二战纪念地"
   }
  ],
  "eat": [
   {
    "placeId": 55,
    "image": "assets/places/55.webp",
    "name": "在旧监狱大门旁吃牛角包",
    "country": "马来西亚 · 吉隆坡",
    "hint": "CHEF KECIK 面包坊 · 半山芭监狱残门",
    "tags": [
     "heritage-eatery"
    ],
    "hookZh": "在旧监狱大门旁吃牛角包",
    "hookEn": "Croissant by the old prison gate"
   },
   {
    "placeId": 219,
    "image": "assets/places/219.webp",
    "name": "在铁栅装饰的餐厅吃晚餐",
    "country": "美国 · 波士顿",
    "hint": "自由酒店（原查尔斯街监狱）· 对非住客开放",
    "tags": [
     "prison-restaurant"
    ],
    "hookZh": "在铁栅装饰的餐厅吃晚餐",
    "hookEn": "Dinner behind decorative cell bars"
   },
   {
    "placeId": 185,
    "image": "assets/places/185.webp",
    "name": "在旧监狱里吃 D’arrêt 餐厅",
    "country": "荷兰 · 阿尔克马尔",
    "hint": "法伦酒店（原 Schutterswei 监狱）",
    "tags": [
     "prison-restaurant"
    ],
    "hookZh": "在旧监狱里吃 D’arrêt 餐厅",
    "hookEn": "Eat at D’arrêt inside an old prison"
   },
   {
    "placeId": 192,
    "image": "assets/places/192.webp",
    "name": "在牢房门旁吃 Damianz 餐厅",
    "country": "荷兰 · 鲁尔蒙德",
    "hint": "赫塔利耶监狱酒店（原监狱）",
    "tags": [
     "prison-restaurant"
    ],
    "hookZh": "在牢房门旁吃 Damianz 餐厅",
    "hookEn": "Dine beside original cell doors"
   },
   {
    "placeId": 173,
    "image": "assets/places/173.webp",
    "name": "在牛津城堡里吃一顿酒店晚餐",
    "country": "英国 · 牛津",
    "hint": "马尔梅森监狱酒店（原牛津监狱）",
    "tags": [
     "prison-restaurant"
    ],
    "hookZh": "在牛津城堡里吃一顿酒店晚餐",
    "hookEn": "A castle dinner in Oxford"
   },
   {
    "placeId": 296,
    "image": "assets/places/296.webp",
    "name": "在康提博甘巴拉监狱旁吃一顿",
    "country": "斯里兰卡 · 康提",
    "hint": "Prison Park Bogambara · Laksam 经营，不在监区内",
    "tags": [
     "heritage-eatery"
    ],
    "hookZh": "在康提博甘巴拉监狱旁吃一顿",
    "hookEn": "Lunch beside Bogambara Prison, Kandy"
   }
  ]
 },
 "sectionsEn": {
  "discover": "Ways to play",
  "museums": "Museums & cultural spaces",
  "stay": "Staying in prison",
  "eat": "Eating in prison",
  "routes": "Journeys",
  "heritage": "Vanished prisons",
  "stories": "Stories behind the walls",
  "map": "World prison museums map",
  "merch": "Creative goods & souvenirs"
 },
 "filters": {
  "museums": [
   {
    "id": "all",
    "zh": "全部",
    "en": "All"
   },
   {
    "id": "prison-museum",
    "zh": "监狱博物馆",
    "en": "Prison museums"
   },
   {
    "id": "art-space",
    "zh": "美术馆",
    "en": "Art galleries"
   },
   {
    "id": "cultural-space",
    "zh": "文化与公共空间",
    "en": "Cultural & public spaces"
   },
   {
    "id": "castle",
    "zh": "古堡与要塞",
    "en": "Castles & fortresses"
   },
   {
    "id": "memorial",
    "zh": "纪念馆",
    "en": "Memorials"
   }
  ],
  "stay": [
   {
    "id": "all",
    "zh": "全部",
    "en": "All"
   },
   {
    "id": "luxury-hotel",
    "zh": "豪华监狱酒店",
    "en": "Prison hotels"
   },
   {
    "id": "original-cell",
    "zh": "原牢房住宿",
    "en": "Sleep in an original cell"
   },
   {
    "id": "hostel",
    "zh": "监狱青年旅舍",
    "en": "Prison hostels"
   }
  ],
  "eat": [
   {
    "id": "all",
    "zh": "全部",
    "en": "All"
   },
   {
    "id": "heritage-eatery",
    "zh": "旧监狱遗址餐饮",
    "en": "On a former prison site"
   },
   {
    "id": "prison-restaurant",
    "zh": "监狱改造餐厅",
    "en": "In a converted prison"
   }
  ],
  "merch": [
   {
    "id": "all",
    "zh": "全部",
    "en": "All"
   },
   {
    "id": "inmate-made",
    "zh": "囚犯制作的产品",
    "en": "Made by prisoners"
   },
   {
    "id": "museum-shop",
    "zh": "监狱博物馆纪念品",
    "en": "Museum shop souvenirs"
   },
   {
    "id": "prison-art-original",
    "zh": "狱望原创",
    "en": "Prison Art originals"
   }
  ]
 },
 "placeTags": {
  "57": [
   "prison-museum"
  ],
  "28": [
   "luxury-hotel",
   "original-cell"
  ],
  "75": [
   "prison-museum"
  ],
  "119": [
   "prison-museum"
  ],
  "54": [
   "prison-museum"
  ],
  "275": [
   "prison-museum"
  ],
  "284": [
   "prison-museum"
  ],
  "194": [
   "prison-museum"
  ],
  "210": [
   "prison-museum"
  ],
  "277": [
   "prison-museum"
  ],
  "27": [
   "prison-museum"
  ],
  "36": [
   "prison-museum"
  ],
  "50": [
   "prison-museum"
  ],
  "201": [
   "art-space"
  ],
  "207": [
   "art-space"
  ],
  "55": [
   "cultural-space",
   "heritage-eatery"
  ],
  "296": [
   "heritage-eatery"
  ],
  "26": [
   "cultural-space"
  ],
  "263": [
   "cultural-space"
  ],
  "90": [
   "cultural-space"
  ],
  "39": [
   "cultural-space"
  ],
  "283": [
   "cultural-space"
  ],
  "29": [
   "cultural-space"
  ],
  "30": [
   "cultural-space"
  ],
  "31": [
   "cultural-space"
  ],
  "33": [
   "cultural-space"
  ],
  "37": [
   "cultural-space"
  ],
  "19": [
   "cultural-space"
  ],
  "41": [
   "cultural-space"
  ],
  "49": [
   "castle"
  ],
  "113": [
   "castle"
  ],
  "176": [
   "castle"
  ],
  "128": [
   "castle"
  ],
  "157": [
   "castle"
  ],
  "144": [
   "castle"
  ],
  "34": [
   "memorial"
  ],
  "102": [
   "memorial"
  ],
  "70": [
   "memorial"
  ],
  "35": [
   "memorial"
  ],
  "38": [
   "memorial"
  ],
  "219": [
   "luxury-hotel",
   "original-cell",
   "prison-restaurant"
  ],
  "173": [
   "luxury-hotel",
   "original-cell",
   "prison-restaurant"
  ],
  "183": [
   "luxury-hotel",
   "original-cell"
  ],
  "148": [
   "luxury-hotel"
  ],
  "185": [
   "luxury-hotel",
   "prison-restaurant"
  ],
  "192": [
   "luxury-hotel",
   "prison-restaurant"
  ],
  "143": [
   "luxury-hotel",
   "original-cell"
  ],
  "106": [
   "luxury-hotel",
   "original-cell"
  ],
  "74": [
   "luxury-hotel",
   "original-cell"
  ],
  "175": [
   "luxury-hotel"
  ],
  "280": [
   "luxury-hotel"
  ],
  "140": [
   "original-cell",
   "hostel"
  ],
  "118": [
   "original-cell"
  ],
  "120": [
   "original-cell",
   "hostel"
  ],
  "273": [
   "original-cell",
   "hostel"
  ],
  "204": [
   "original-cell",
   "hostel"
  ],
  "226": [
   "original-cell"
  ],
  "282": [
   "original-cell"
  ],
  "267": [
   "original-cell",
   "hostel"
  ],
  "174": [
   "original-cell",
   "hostel"
  ],
  "112": [
   "original-cell"
  ],
  "184": [
   "original-cell",
   "hostel"
  ],
  "187": [
   "original-cell"
  ],
  "160": [
   "original-cell"
  ],
  "78": [
   "original-cell"
  ],
  "25": [
   "inmate-made"
  ],
  "292": [
   "castle"
  ],
  "297": [
   "prison-museum"
  ],
  "298": [
   "prison-museum"
  ],
  "299": [
   "memorial"
  ],
  "300": [
   "memorial"
  ],
  "301": [
   "cultural-space"
  ],
  "302": [
   "cultural-space"
  ],
  "303": [
   "prison-museum"
  ],
  "304": [
   "prison-museum"
  ],
  "305": [
   "art-space"
  ],
  "306": [
   "prison-museum"
  ],
  "307": [
   "prison-museum"
  ],
  "308": [
   "prison-museum"
  ],
  "310": [
   "heritage-eatery"
  ],
  "312": [
   "prison-museum"
  ],
  "313": [
   "heritage-eatery"
  ],
  "316": [
   "cultural-space"
  ],
  "320": [
   "art-space"
  ],
  "321": [
   "prison-museum"
  ],
  "322": [
   "prison-museum",
   "castle"
  ],
  "323": [
   "castle"
  ],
  "324": [
   "prison-museum"
  ],
  "325": [
   "prison-museum"
  ],
  "326": [
   "prison-museum"
  ],
  "327": [
   "prison-museum"
  ],
  "328": [
   "prison-museum"
  ],
  "329": [
   "prison-museum",
   "castle"
  ],
  "330": [
   "prison-museum"
  ],
  "331": [
   "inmate-made"
  ],
  "332": [
   "castle"
  ],
  "333": [
   "prison-museum"
  ],
  "334": [
   "prison-restaurant"
  ],
  "335": [
   "prison-museum"
  ],
  "336": [
   "prison-museum"
  ],
  "337": [
   "prison-museum"
  ],
  "338": [
   "prison-museum"
  ],
  "339": [
   "prison-museum",
   "prison-restaurant"
  ],
  "340": [
   "prison-museum"
  ],
  "342": [
   "prison-museum"
  ],
  "343": [
   "prison-museum"
  ],
  "344": [
   "prison-museum"
  ],
  "345": [
   "prison-museum"
  ],
  "346": [
   "prison-museum"
  ],
  "347": [
   "cultural-space"
  ],
  "348": [
   "prison-museum"
  ],
  "349": [
   "prison-museum"
  ],
  "350": [
   "prison-museum"
  ],
  "351": [
   "memorial"
  ],
  "352": [
   "memorial"
  ],
  "353": [
   "memorial"
  ],
  "354": [
   "memorial"
  ],
  "355": [
   "memorial"
  ],
  "356": [
   "memorial"
  ],
  "357": [
   "memorial"
  ],
  "358": [
   "memorial"
  ],
  "359": [
   "memorial"
  ],
  "360": [
   "memorial"
  ],
  "361": [
   "prison-museum"
  ],
  "362": [
   "prison-museum"
  ],
  "363": [
   "prison-museum"
  ],
  "364": [
   "memorial"
  ],
  "365": [
   "memorial"
  ]
 },
 "featured": [
  {
   "placeId": 253,
   "image": "rodeo-hero.webp",
   "zh": "看一场囚犯骑野马的牛仔竞技",
   "en": "Watch inmates ride broncs at a prison rodeo",
   "whereZh": "美国 · 路易斯安那",
   "whereEn": "Louisiana, USA",
   "textZh": "安哥拉监狱每年春秋两季对公众售票的比赛日：囚犯驯野马、骑蛮牛，还有狱中手工艺品拍卖。",
   "textEn": "Twice a year the working Angola prison opens its arena to the public for bronc riding, bull riding and inmate craft auctions.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  },
  {
   "placeId": 45,
   "image": "泰国女子监狱按摩.jpg",
   "zh": "让服刑人员给你做一次按摩",
   "en": "Stop by a massage given by women in training",
   "whereZh": "泰国 · 清迈",
   "whereEn": "Chiang Mai, Thailand",
   "textZh": "清迈女子惩教所的职业培训项目，曾长期接受现场排队；近期是否照常营业请先核实。",
   "textEn": "A vocational programme run with Chiang Mai Women’s Correctional Institution, long listed as walk-in only. Confirm it is still running before you go.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  },
  {
   "placeId": 273,
   "image": "assets/places/273.webp",
   "zh": "睡进真正的女子监区牢房",
   "en": "Sleep in a real women’s cell block",
   "whereZh": "澳大利亚 · 弗里曼特尔",
   "whereEn": "Fremantle, Australia",
   "textZh": "弗里曼特尔监狱旧女子监区改成的青年旅舍，有真实牢房房型；出门就是监狱博物馆和夜间火把导览。",
   "textEn": "A hostel in the former women’s wing of Fremantle Prison, with real cell rooms — the prison museum and torchlight tours are next door.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  },
  {
   "placeId": 263,
   "image": "assets/places/263.webp",
   "zh": "在旧监狱的操场上逛当代艺术展",
   "en": "See contemporary art in a former prison yard",
   "whereZh": "智利 · 瓦尔帕莱索",
   "whereEn": "Valparaíso, Chile",
   "textZh": "1840 年代的公共监狱、独裁时期的政治犯监狱，2012 年改成文化公园：剧场、画廊、排练房，还留着岗楼。",
   "textEn": "A 19th-century jail and later political-prisoner site reopened in 2012 as a cultural park, with theatres, galleries and rehearsal rooms beneath the old watchtower.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  },
  {
   "placeId": 219,
   "image": "assets/places/219.webp",
   "zh": "在铁栅环绕的旧监狱大厅里喝一杯",
   "en": "Have a drink inside the old cell blocks",
   "whereZh": "美国 · 波士顿",
   "whereEn": "Boston, USA",
   "textZh": "1851 年的查尔斯街监狱 1990 年关闭，如今是自由酒店；中庭、瞭望塔与牢房铁栅都还在，餐厅和酒吧对非住客开放。",
   "textEn": "The 1851 Charles Street Jail became a hotel in 2007; the atrium, watchtower and cell bars remain, and the restaurant and bar serve non-guests.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  },
  {
   "placeId": 25,
   "image": "assets/places/25.webp",
   "zh": "把服刑人员做的木工带回家",
   "en": "Take home woodwork made in Japanese prisons",
   "whereZh": "日本 · 东京中野",
   "whereEn": "Nakano, Tokyo",
   "textZh": "CAPIC 商店卖约 1000 种狱中劳动产品：木工、缝纫、日用与食品，价格平实。",
   "textEn": "The CAPIC shop sells around a thousand products made in Japanese prisons — woodwork, sewing, household goods and food.",
   "ctaZh": "查看这处体验",
   "ctaEn": "See this experience"
  }
 ],
 "merchCats": [
  {
   "id": "inmate-made",
   "zh": "囚犯制作的产品",
   "en": "Made by prisoners",
   "place": 25,
   "textZh": "日本 CAPIC 商店：各刑务所服刑人员制作的木工、缝纫、日用与食品，约 1000 个品类。",
   "textEn": "Japan’s CAPIC shop sells woodwork, sewing, household goods and food made in prisons across the country."
  },
  {
   "id": "museum-shop",
   "zh": "监狱博物馆纪念品",
   "en": "Museum shop souvenirs",
   "place": 233,
   "textZh": "许多监狱博物馆在馆内设商店，售卖图录、明信片与复刻品；现场选购，本站不提供代购。",
   "textEn": "Many prison museums run an on-site shop for catalogues, postcards and replicas. Buy on site; no online checkout here."
  },
  {
   "id": "prison-art-original",
   "zh": "狱望原创",
   "en": "Prison Art originals",
   "place": null,
   "textZh": "狱望 PRISON ART 的服装、手机壳、台历与器物设计，共 23 件。",
   "textEn": "Prison Art’s own apparel, phone cases, desk calendars and objects — 23 items."
  }
 ]
};
