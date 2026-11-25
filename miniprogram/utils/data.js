// 本文件由 tools/gen_mp_data.py 自动生成，请勿手工修改。
// 数据源：core/emotion.py（情绪词表）+ assets/catalog.json（方案库）
// 重新生成：python tools/gen_mp_data.py
module.exports = {
  "FAMILIES": {
    "委屈": {
      "valence": -0.65,
      "arousal": 0.4,
      "words": [
        "委屈",
        "不被理解",
        "没人懂",
        "被误解",
        "挨批",
        "被骂",
        "批评",
        "冤枉",
        "背锅",
        "被否定",
        "白干",
        "凭什么",
        "不公平",
        "哭"
      ]
    },
    "焦虑": {
      "valence": -0.55,
      "arousal": 0.75,
      "words": [
        "焦虑",
        "紧张",
        "慌",
        "压力大",
        "压力",
        "睡不着",
        "失眠",
        "担心",
        "内耗",
        "纠结",
        "反复想",
        "心慌",
        "来不及",
        "deadline",
        "ddl",
        "怕"
      ]
    },
    "愤怒": {
      "valence": -0.75,
      "arousal": 0.85,
      "words": [
        "生气",
        "愤怒",
        "气死",
        "火大",
        "烦死",
        "破防",
        "想骂人",
        "离谱",
        "忍不了",
        "炸了",
        "无语"
      ]
    },
    "失落": {
      "valence": -0.6,
      "arousal": 0.3,
      "words": [
        "失落",
        "失望",
        "难过",
        "伤心",
        "沮丧",
        "emo",
        "低落",
        "没劲",
        "遗憾",
        "失败",
        "搞砸",
        "分手",
        "失恋",
        "被拒",
        "郁闷",
        "难受",
        "心塞",
        "憋屈",
        "丧",
        "想哭"
      ]
    },
    "无助": {
      "valence": -0.6,
      "arousal": 0.3,
      "words": [
        "无助",
        "迷茫",
        "看不到希望",
        "没方向",
        "不知道怎么办",
        "不知所措",
        "撑不下去"
      ]
    },
    "烦躁": {
      "valence": -0.45,
      "arousal": 0.55,
      "words": [
        "烦",
        "烦躁",
        "心里堵",
        "堵得慌",
        "闷",
        "坐不住",
        "静不下来",
        "看什么都不顺眼"
      ]
    },
    "疲惫": {
      "valence": -0.4,
      "arousal": 0.2,
      "words": [
        "累",
        "疲惫",
        "没力气",
        "心累",
        "透支",
        "耗尽",
        "加班",
        "熬夜",
        "撑不住",
        "卷不动",
        "躺平",
        "干涸",
        "崩溃"
      ]
    },
    "孤独": {
      "valence": -0.55,
      "arousal": 0.25,
      "words": [
        "孤独",
        "寂寞",
        "一个人",
        "没人陪",
        "没朋友",
        "空落落",
        "想找人说话",
        "没人说话",
        "异乡",
        "漂泊"
      ]
    },
    "麻木": {
      "valence": -0.3,
      "arousal": 0.15,
      "words": [
        "麻木",
        "没意思",
        "无感",
        "摆烂",
        "空",
        "没意义",
        "机械",
        "行尸走肉"
      ]
    },
    "开心": {
      "valence": 0.65,
      "arousal": 0.55,
      "words": [
        "开心",
        "高兴",
        "快乐",
        "顺利",
        "升职",
        "加薪",
        "通过",
        "上岸",
        "被夸",
        "惊喜",
        "幸福",
        "有奔头",
        "买车",
        "买房",
        "恋爱",
        "结婚",
        "生娃",
        "毕业",
        "顺心",
        "成功"
      ]
    }
  },
  "NEGATED": {
    "不开心": "失落",
    "不高兴": "失落",
    "不快乐": "失落",
    "笑不出来": "失落",
    "不顺利": "失落",
    "没意思": "麻木",
    "不想上班": "疲惫"
  },
  "CRISIS_WORDS": [
    "不想活",
    "不想活了",
    "自杀",
    "轻生",
    "结束生命",
    "活不下去",
    "活着没意思",
    "活着没意义",
    "自残",
    "割腕",
    "跳楼",
    "伤害自己",
    "了断",
    "遗书",
    "自我切割",
    "自我伤害",
    "自我了断",
    "自我了结",
    "自我结束",
    "自我终结",
    "自我毁灭",
    "自我消亡",
    "死了算了",
    "想死",
    "切腹自尽",
    "去死",
    "死了就好",
    "死了就行",
    "死了"
  ],
  "INTENSIFIERS": [
    "特别",
    "非常",
    "极其",
    "超级",
    "巨",
    "贼",
    "太",
    "爆",
    "真的",
    "好",
    "很",
    "巨他妈",
    "他妈的",
    "特么",
    "tmd",
    "tm",
    "他妈",
    "无敌"
  ],
  "CHRONIC": [
    "每天",
    "最近",
    "一直",
    "好几",
    "三天",
    "一周",
    "反复",
    "总是",
    "已经",
    "很久",
    "持续"
  ],
  "SOFTENERS": [
    "有点",
    "稍微",
    "一点点",
    "还好",
    "有些"
  ],
  "SEVERE_MARKERS": [
    "崩溃",
    "撑不住",
    "撑不下去",
    "熬不住",
    "扛不住",
    "顶不住"
  ],
  "LEVEL_RULES": [
    [
      "crisis",
      "危机状态",
      [
        0,
        0
      ],
      "不给消费建议，先给专业支持"
    ],
    [
      "severe",
      "重度内耗",
      [
        128,
        600
      ],
      "需要一段结构化的疗愈体验"
    ],
    [
      "moderate",
      "中度低落",
      [
        39,
        128
      ],
      "需要一次把注意力挪开的体验"
    ],
    [
      "mild",
      "轻度郁闷",
      [
        0,
        39
      ],
      "一点小确幸就够"
    ],
    [
      "good",
      "状态不错",
      [
        0,
        60
      ],
      "给好心情一个奖励"
    ]
  ],
  "CATALOG": {
    "meta": {
      "name": "心屿盲盒 · 情绪价值消费方案库",
      "version": "1.0.0",
      "currency": "CNY",
      "note": "价格均为参考价，检测环境只做方案推荐，不产生真实交易。商家名称为示例代称。"
    },
    "tiers": {
      "good": {
        "name": "状态不错",
        "mood": "给好心情一个奖励"
      },
      "mild": {
        "name": "轻度郁闷",
        "mood": "一点小确幸就能回血"
      },
      "moderate": {
        "name": "中度低落",
        "mood": "把注意力从内耗里挪开"
      },
      "severe": {
        "name": "重度内耗",
        "mood": "需要一段结构化的疗愈"
      }
    },
    "items": [
      {
        "id": "coffee-9",
        "name": "9.9 元生椰拿铁",
        "tier": "mild",
        "price": 9.9,
        "unit": "杯",
        "emoji": "☕",
        "category": "口腹小确幸",
        "merchant": "楼下咖啡角",
        "duration_min": 20,
        "heal_score": 78,
        "tags": [
          "即时",
          "低门槛",
          "提神",
          "甜",
          "一个人也能去"
        ],
        "surprise": "杯壁上手写一句今天的随机夸奖",
        "why": "咖啡因 + 糖分是最快的情绪启动键，20 分钟就能拿到确定的满足感。"
      },
      {
        "id": "dessert-26",
        "name": "提拉米苏一角",
        "tier": "mild",
        "price": 26,
        "unit": "份",
        "emoji": "🍰",
        "category": "口腹小确幸",
        "merchant": "街角烘焙房",
        "duration_min": 30,
        "heal_score": 82,
        "tags": [
          "甜",
          "治愈",
          "仪式感",
          "一个人也能去"
        ],
        "surprise": "随单附赠一张「今日不必坚强」小卡",
        "why": "甜味会直接触发多巴胺，把「我很惨」换成「我在被照顾」。"
      },
      {
        "id": "soda-18",
        "name": "冰镇汽水 + 关东煮",
        "tier": "mild",
        "price": 18,
        "unit": "份",
        "emoji": "🥤",
        "category": "口腹小确幸",
        "merchant": "24h 便利店",
        "duration_min": 25,
        "heal_score": 74,
        "tags": [
          "即时",
          "低门槛",
          "深夜",
          "一个人也能去"
        ],
        "surprise": "店员随机送一颗溏心蛋",
        "why": "深夜便利店的灯是城市里最稳定的安慰，热气会先把身体哄好。"
      },
      {
        "id": "walk-0",
        "name": "公园 20 分钟无手机散步",
        "tier": "mild",
        "price": 0,
        "unit": "次",
        "emoji": "🌿",
        "category": "零元疗愈",
        "merchant": "最近的公园 / 江边",
        "duration_min": 20,
        "heal_score": 70,
        "tags": [
          "免费",
          "零成本",
          "户外",
          "立即可做"
        ],
        "surprise": "路上大概率会遇到一只愿意被摸的猫",
        "why": "走路会重置反刍思维，20 分钟是研究里「情绪显著下降」的临界点。"
      },
      {
        "id": "flower-12",
        "name": "单支向日葵",
        "tier": "mild",
        "price": 12.9,
        "unit": "支",
        "emoji": "🌻",
        "category": "仪式感",
        "merchant": "地铁口花摊",
        "duration_min": 10,
        "heal_score": 80,
        "tags": [
          "仪式感",
          "便宜",
          "带回家",
          "一个人也能去"
        ],
        "surprise": "花摊老板会多送一片尤加利叶",
        "why": "把「我值得被好好对待」具体化成一束会枯萎但确实存在过的花。"
      },
      {
        "id": "cat-39",
        "name": "猫咖一小时",
        "tier": "mild",
        "price": 39,
        "unit": "时",
        "emoji": "🐱",
        "category": "陪伴",
        "merchant": "转角的猫咖",
        "duration_min": 60,
        "heal_score": 88,
        "tags": [
          "陪伴",
          "治愈",
          "毛茸茸",
          "一个人也能去"
        ],
        "surprise": "有一只猫会主动趴到你腿上（概率 30%）",
        "why": "抚摸动物 10 分钟就能降低皮质醇，比很多道理都直接。"
      },
      {
        "id": "movie-45",
        "name": "一张电影票",
        "tier": "moderate",
        "price": 45,
        "unit": "张",
        "emoji": "🎬",
        "category": "沉浸体验",
        "merchant": "附近影院",
        "duration_min": 120,
        "heal_score": 85,
        "tags": [
          "沉浸",
          "两小时",
          "黑屋子",
          "一个人也能去"
        ],
        "surprise": "散场时刚好下小雨，走回家的路会很好听",
        "why": "黑暗和别人的故事能让你合法地停摆两小时，情绪需要被带着走完。"
      },
      {
        "id": "massage-59",
        "name": "肩颈按摩 60 分钟",
        "tier": "moderate",
        "price": 59,
        "unit": "次",
        "emoji": "💆",
        "category": "身体疗愈",
        "merchant": "社区推拿馆",
        "duration_min": 60,
        "heal_score": 84,
        "tags": [
          "身体",
          "放松",
          "久坐",
          "一个人也能去"
        ],
        "surprise": "师傅会顺手帮你把脖子掰响一下",
        "why": "情绪常常卡在肩颈上，先把身体松开，脑子才有空间。"
      },
      {
        "id": "script-68",
        "name": "剧本杀单人拼场",
        "tier": "moderate",
        "price": 68,
        "unit": "场",
        "emoji": "🎭",
        "category": "社交体验",
        "merchant": "沉浸剧社",
        "duration_min": 180,
        "heal_score": 86,
        "tags": [
          "社交",
          "新鲜",
          "沉浸",
          "认识新朋友"
        ],
        "surprise": "抽到一个和自己性格完全相反的角色",
        "why": "扮演别人三小时，是缓解自我反刍最快的方式之一。"
      },
      {
        "id": "nightride-30",
        "name": "城市夜骑 1 小时",
        "tier": "moderate",
        "price": 30,
        "unit": "次",
        "emoji": "🚲",
        "category": "身体疗愈",
        "merchant": "共享单车 + 江边绿道",
        "duration_min": 60,
        "heal_score": 83,
        "tags": [
          "户外",
          "运动",
          "风",
          "一个人也能去"
        ],
        "surprise": "会在某座桥上看见整座城市的灯",
        "why": "有风、有速度、有位移，身体会先相信「我在往前走」。"
      },
      {
        "id": "flower-88",
        "name": "一束花送到公司",
        "tier": "moderate",
        "price": 88,
        "unit": "束",
        "emoji": "💐",
        "category": "仪式感",
        "merchant": "线上花店",
        "duration_min": 30,
        "heal_score": 87,
        "tags": [
          "被看见",
          "仪式感",
          "办公室",
          "显眼"
        ],
        "surprise": "同事会问「谁送的」，你可以说「我送的」",
        "why": "被看见是最便宜也最有效的情绪补给，哪怕送花的人是你自己。"
      },
      {
        "id": "clay-128",
        "name": "陶艺体验课",
        "tier": "moderate",
        "price": 128,
        "unit": "次",
        "emoji": "🏺",
        "category": "手作专注",
        "merchant": "老城区陶艺工作室",
        "duration_min": 120,
        "heal_score": 89,
        "tags": [
          "专注",
          "手作",
          "心流",
          "带成品回家"
        ],
        "surprise": "烧制后杯底会出现你当时捏歪的指纹",
        "why": "手上有泥的时候，脑子里那台反复播放的机器会暂时停机。"
      },
      {
        "id": "hotspring-168",
        "name": "温泉单人票",
        "tier": "severe",
        "price": 168,
        "unit": "次",
        "emoji": "♨️",
        "category": "身体疗愈",
        "merchant": "近郊温泉",
        "duration_min": 180,
        "heal_score": 90,
        "tags": [
          "身体",
          "放空",
          "一日",
          "一个人也能去"
        ],
        "surprise": "泡完在休息区睡着一小时，醒来天黑了",
        "why": "把身体泡软，是让「必须撑住」这件事暂时失效。"
      },
      {
        "id": "counsel-199",
        "name": "心理咨询首次评估 50 分钟",
        "tier": "severe",
        "price": 199,
        "unit": "次",
        "emoji": "🛋️",
        "category": "专业支持",
        "merchant": "心理健康服务中心",
        "duration_min": 50,
        "heal_score": 95,
        "tags": [
          "专业",
          "长期有效",
          "一对一",
          "需要预约"
        ],
        "surprise": "咨询师会说出一句你从没对自己说过的话",
        "why": "当内耗已经影响到睡眠和工作，专业支持比任何消费都更值得。"
      },
      {
        "id": "spa-288",
        "name": "疗愈 SPA 90 分钟",
        "tier": "severe",
        "price": 288,
        "unit": "次",
        "emoji": "🕯️",
        "category": "身体疗愈",
        "merchant": "城市疗愈空间",
        "duration_min": 90,
        "heal_score": 91,
        "tags": [
          "身体",
          "香氛",
          "深度放松",
          "一个人也能去"
        ],
        "surprise": "结束时会被轻声叫醒，像重启了一次",
        "why": "90 分钟不被打扰的黑暗，是重度疲惫阶段的刚需。"
      },
      {
        "id": "trip-399",
        "name": "周边一日短途",
        "tier": "severe",
        "price": 399,
        "unit": "次",
        "emoji": "🏞️",
        "category": "环境切换",
        "merchant": "近郊小城",
        "duration_min": 600,
        "heal_score": 93,
        "tags": [
          "换环境",
          "一整天",
          "自然",
          "需要规划"
        ],
        "surprise": "回程车上会突然觉得那件事没那么大了",
        "why": "距离能改变比例尺，很多「过不去」只是离得太近。"
      },
      {
        "id": "mindful-299",
        "name": "正念团体课 8 周",
        "tier": "severe",
        "price": 299,
        "unit": "期",
        "emoji": "🧘",
        "category": "专业支持",
        "merchant": "城市正念中心",
        "duration_min": 90,
        "heal_score": 94,
        "tags": [
          "专业",
          "长期",
          "团体",
          "结构化"
        ],
        "surprise": "第 3 周你会第一次听见自己的呼吸",
        "why": "重度内耗靠一次消费救不回来，需要一套可练习的方法。"
      },
      {
        "id": "sunrise-0",
        "name": "去看一次日出（0 元）",
        "tier": "moderate",
        "price": 0,
        "unit": "次",
        "emoji": "🌅",
        "category": "零元疗愈",
        "merchant": "最近的天台 / 江边",
        "duration_min": 90,
        "heal_score": 88,
        "tags": [
          "免费",
          "仪式感",
          "户外",
          "早起"
        ],
        "surprise": "会有陌生人跟你一起等，谁也不说话",
        "why": "为一件小事早起，是把生活主权拿回来的动作。"
      },
      {
        "id": "photo-35",
        "name": "拍立得照片一盒",
        "tier": "good",
        "price": 35,
        "unit": "盒",
        "emoji": "📷",
        "category": "记录",
        "merchant": "胶片小店",
        "duration_min": 40,
        "heal_score": 79,
        "tags": [
          "记录",
          "好玩",
          "可分享"
        ],
        "surprise": "会拍到一张废片，但你舍不得扔",
        "why": "把此刻留下来，是给未来的自己寄一封证据。"
      },
      {
        "id": "picnic-58",
        "name": "公园野餐垫 + 两人份小食",
        "tier": "good",
        "price": 58,
        "unit": "套",
        "emoji": "🧺",
        "category": "社交体验",
        "merchant": "城市公园",
        "duration_min": 120,
        "heal_score": 81,
        "tags": [
          "社交",
          "户外",
          "轻松"
        ],
        "surprise": "会有小狗过来闻你的三明治",
        "why": "好心情值得被摊开，而不是匆匆存档。"
      },
      {
        "id": "icecream-6",
        "name": "一支冰淇淋",
        "tier": "mild",
        "price": 6,
        "unit": "支",
        "emoji": "🍦",
        "category": "口腹小确幸",
        "merchant": "便利店冰柜",
        "duration_min": 10,
        "heal_score": 72,
        "tags": [
          "甜",
          "即时",
          "便宜",
          "一个人也能去"
        ],
        "surprise": "包装纸上印着一句冷笑话",
        "why": "降低体温和降低情绪，有时候是同一件事。"
      },
      {
        "id": "cocoa-15",
        "name": "热可可一杯",
        "tier": "mild",
        "price": 15,
        "unit": "杯",
        "emoji": "🍫",
        "category": "口腹小确幸",
        "merchant": "街角咖啡角",
        "duration_min": 20,
        "heal_score": 76,
        "tags": [
          "热",
          "甜",
          "即时",
          "一个人也能去"
        ],
        "surprise": "杯套背面可以写一句话给下一个人",
        "why": "手里有热的东西，身体会先相信「有人在照顾我」。"
      },
      {
        "id": "fried-22",
        "name": "一份炸鸡",
        "tier": "mild",
        "price": 22,
        "unit": "份",
        "emoji": "🍗",
        "category": "口腹小确幸",
        "merchant": "楼下炸鸡店",
        "duration_min": 25,
        "heal_score": 77,
        "tags": [
          "咸香",
          "解压",
          "即时"
        ],
        "surprise": "店员会多给一包你最爱的酱",
        "why": "脆的东西咬下去，情绪会跟着碎一点。"
      },
      {
        "id": "puzzle-29",
        "name": "500 片拼图",
        "tier": "mild",
        "price": 29,
        "unit": "盒",
        "emoji": "🧩",
        "category": "手作专注",
        "merchant": "文具店",
        "duration_min": 120,
        "heal_score": 75,
        "tags": [
          "专注",
          "一个人",
          "慢"
        ],
        "surprise": "最后一片永远在你想不到的地方",
        "why": "把注意力交给一张图，脑子就没空反刍了。"
      },
      {
        "id": "hotpot-46",
        "name": "一人食小火锅",
        "tier": "moderate",
        "price": 46,
        "unit": "份",
        "emoji": "🍲",
        "category": "口腹小确幸",
        "merchant": "商场负一层",
        "duration_min": 60,
        "heal_score": 83,
        "tags": [
          "热",
          "一个人也能去",
          "饱"
        ],
        "surprise": "可以点一份平时不敢点的配菜",
        "why": "一个人吃火锅不是孤独，是把选择权拿回来。"
      },
      {
        "id": "liveshow-98",
        "name": "Livehouse 单场票",
        "tier": "moderate",
        "price": 98,
        "unit": "张",
        "emoji": "🎸",
        "category": "沉浸体验",
        "merchant": "老城区 Livehouse",
        "duration_min": 150,
        "heal_score": 89,
        "tags": [
          "音乐",
          "人群",
          "释放"
        ],
        "surprise": "会被陌生人撞一下肩膀然后一起笑",
        "why": "在一群人里大声喊，比一个人默默想有效得多。"
      },
      {
        "id": "headspa-68",
        "name": "头疗 45 分钟",
        "tier": "moderate",
        "price": 68,
        "unit": "次",
        "emoji": "🧖",
        "category": "身体疗愈",
        "merchant": "社区头疗馆",
        "duration_min": 45,
        "heal_score": 85,
        "tags": [
          "身体",
          "放松",
          "久坐"
        ],
        "surprise": "洗头时会睡着，醒来头发是香的",
        "why": "头皮紧绷的人，脑子也紧绷。先松一处。"
      },
      {
        "id": "escape-78",
        "name": "密室逃脱拼场",
        "tier": "moderate",
        "price": 78,
        "unit": "场",
        "emoji": "🔐",
        "category": "社交体验",
        "merchant": "沉浸密室",
        "duration_min": 90,
        "heal_score": 84,
        "tags": [
          "社交",
          "刺激",
          "新鲜"
        ],
        "surprise": "会有一个人被吓得抓住你的手",
        "why": "被剧情推着走的时候，自己的事就暂时下线了。"
      },
      {
        "id": "massage-88",
        "name": "全身按摩 60 分钟",
        "tier": "moderate",
        "price": 88,
        "unit": "次",
        "emoji": "💆",
        "category": "身体疗愈",
        "merchant": "街角推拿",
        "duration_min": 60,
        "heal_score": 86,
        "tags": [
          "身体",
          "放松",
          "久坐"
        ],
        "surprise": "师傅会说「你这肩太硬了」然后更用力",
        "why": "情绪存在身体里，按开它比想通它快。"
      },
      {
        "id": "camp-480",
        "name": "近郊露营一晚",
        "tier": "severe",
        "price": 480,
        "unit": "晚",
        "emoji": "⛺",
        "category": "环境切换",
        "merchant": "近郊营地",
        "duration_min": 900,
        "heal_score": 92,
        "tags": [
          "换环境",
          "自然",
          "过夜"
        ],
        "surprise": "半夜会听见风穿过帐篷的声音",
        "why": "离开有天花板的地方，很多事会重新排优先级。"
      },
      {
        "id": "tcm-260",
        "name": "中医调理一次",
        "tier": "severe",
        "price": 260,
        "unit": "次",
        "emoji": "🌿",
        "category": "身体疗愈",
        "merchant": "中医馆",
        "duration_min": 60,
        "heal_score": 89,
        "tags": [
          "身体",
          "专业",
          "长期"
        ],
        "surprise": "会被叮嘱「少熬夜」，然后你笑了",
        "why": "长期内耗会写在脉象上，被认真对待一次很治人。"
      },
      {
        "id": "cake-28",
        "name": "一个小蛋糕",
        "tier": "good",
        "price": 28,
        "unit": "个",
        "emoji": "🎂",
        "category": "口腹小确幸",
        "merchant": "烘焙房",
        "duration_min": 15,
        "heal_score": 78,
        "tags": [
          "甜",
          "庆祝",
          "一个人也能去"
        ],
        "surprise": "蜡烛可以只点一根",
        "why": "好心情需要一个具体的容器。"
      },
      {
        "id": "movie-90",
        "name": "双人电影票",
        "tier": "good",
        "price": 90,
        "unit": "组",
        "emoji": "🍿",
        "category": "社交体验",
        "merchant": "附近影院",
        "duration_min": 120,
        "heal_score": 80,
        "tags": [
          "社交",
          "沉浸",
          "分享"
        ],
        "surprise": "散场后可以理直气壮地聊一路",
        "why": "好心情分给一个人，会变成两份。"
      },
      {
        "id": "oden-12",
        "name": "便利店关东煮",
        "tier": "mild",
        "price": 12,
        "unit": "份",
        "emoji": "🍢",
        "category": "口腹小确幸",
        "merchant": "24h 便利店",
        "duration_min": 20,
        "heal_score": 75,
        "tags": [
          "热",
          "即时",
          "便宜",
          "深夜"
        ],
        "surprise": "汤底最后一口是最鲜的",
        "why": "热气会先把身体哄好，情绪才跟得上。"
      },
      {
        "id": "youtiao-8",
        "name": "豆浆油条",
        "tier": "mild",
        "price": 8,
        "unit": "份",
        "emoji": "🥟",
        "category": "口腹小确幸",
        "merchant": "楼下早餐铺",
        "duration_min": 15,
        "heal_score": 71,
        "tags": [
          "热",
          "便宜",
          "早晨"
        ],
        "surprise": "老板会多给你一勺糖",
        "why": "最早的碳水，最像“日子还在继续”。"
      },
      {
        "id": "croissant-16",
        "name": "一只可颂",
        "tier": "mild",
        "price": 16,
        "unit": "个",
        "emoji": "🥐",
        "category": "口腹小确幸",
        "merchant": "面包房",
        "duration_min": 15,
        "heal_score": 74,
        "tags": [
          "甜",
          "黄油",
          "一个人也能去"
        ],
        "surprise": "掉在纸袋里的酥皮也是好吃的",
        "why": "酥脆的层，是需要被一层层拆开的好心情。"
      },
      {
        "id": "strawberry-25",
        "name": "一盒草莓",
        "tier": "mild",
        "price": 25,
        "unit": "盒",
        "emoji": "🍓",
        "category": "口腹小确幸",
        "merchant": "水果店",
        "duration_min": 20,
        "heal_score": 78,
        "tags": [
          "甜",
          "春",
          "带回家"
        ],
        "surprise": "最红的那颗留到最后吃",
        "why": "洗一盒草莓要五分钟，这五分钟不会想别的。"
      },
      {
        "id": "beer-9",
        "name": "一听冰啤酒",
        "tier": "mild",
        "price": 9,
        "unit": "听",
        "emoji": "🍺",
        "category": "口腹小确幸",
        "merchant": "便利店",
        "duration_min": 30,
        "heal_score": 70,
        "tags": [
          "冰",
          "深夜",
          "一个人也能去"
        ],
        "surprise": "拉环拉开那一声很解压",
        "why": "有时候需要的不是醉，是那一声“呲”。"
      },
      {
        "id": "pigeon-0",
        "name": "公园喂一下午鸽子",
        "tier": "mild",
        "price": 0,
        "unit": "次",
        "emoji": "🕊️",
        "category": "零元疗愈",
        "merchant": "最近的公园",
        "duration_min": 60,
        "heal_score": 73,
        "tags": [
          "免费",
          "户外",
          "慢"
        ],
        "surprise": "会有鸽子落在你脚边不走",
        "why": "被一群不评判你的生物围着，很治人。"
      },
      {
        "id": "cloud-0",
        "name": "上天台看一次云",
        "tier": "mild",
        "price": 0,
        "unit": "次",
        "emoji": "☁️",
        "category": "零元疗愈",
        "merchant": "最近的天台",
        "duration_min": 30,
        "heal_score": 69,
        "tags": [
          "免费",
          "安静",
          "一个人也能去"
        ],
        "surprise": "云走得比你想的快",
        "why": "抬头十五分钟，比例尺就会变。"
      },
      {
        "id": "laundry-20",
        "name": "把攒的衣服全洗了",
        "tier": "mild",
        "price": 20,
        "unit": "次",
        "emoji": "🧺",
        "category": "秩序感",
        "merchant": "楼下洗衣店",
        "duration_min": 60,
        "heal_score": 74,
        "tags": [
          "秩序",
          "便宜",
          "立即可做"
        ],
        "surprise": "取衣服时会有阳光晒过的味道",
        "why": "生活失控的时候，先恢复一件小事。"
      },
      {
        "id": "bedsheet-35",
        "name": "换一套新床单",
        "tier": "mild",
        "price": 35,
        "unit": "套",
        "emoji": "🛏️",
        "category": "秩序感",
        "merchant": "家居店",
        "duration_min": 30,
        "heal_score": 76,
        "tags": [
          "秩序",
          "家",
          "睡眠"
        ],
        "surprise": "当晚睡得比平时沉",
        "why": "换床单是给“明天”一个小小的承诺。"
      },
      {
        "id": "boardgame-60",
        "name": "桌游局一场",
        "tier": "moderate",
        "price": 60,
        "unit": "场",
        "emoji": "🎲",
        "category": "社交体验",
        "merchant": "桌游吧",
        "duration_min": 120,
        "heal_score": 82,
        "tags": [
          "社交",
          "热闹",
          "新鲜"
        ],
        "surprise": "会被陌生人教一个规则",
        "why": "笑着输一局，比一个人赢一整天轻松。"
      },
      {
        "id": "bar-55",
        "name": "小酒馆一杯",
        "tier": "moderate",
        "price": 55,
        "unit": "杯",
        "emoji": "🥃",
        "category": "社交体验",
        "merchant": "巷子里的小酒馆",
        "duration_min": 90,
        "heal_score": 79,
        "tags": [
          "夜",
          "微醺",
          "一个人也能去"
        ],
        "surprise": "调酒师会问你要不要加一片橙子",
        "why": "有人问你“今天怎么样”，答案可以不重要。"
      },
      {
        "id": "ramen-42",
        "name": "深夜一碗拉面",
        "tier": "moderate",
        "price": 42,
        "unit": "碗",
        "emoji": "🍜",
        "category": "口腹小确幸",
        "merchant": "深夜食堂",
        "duration_min": 40,
        "heal_score": 81,
        "tags": [
          "热",
          "深夜",
          "一个人也能去"
        ],
        "surprise": "师傅会多加半个溏心蛋",
        "why": "深夜的热汤，比道理先到胃里。"
      },
      {
        "id": "bowling-60",
        "name": "保龄球一小时",
        "tier": "moderate",
        "price": 60,
        "unit": "时",
        "emoji": "🎳",
        "category": "社交体验",
        "merchant": "保龄球馆",
        "duration_min": 60,
        "heal_score": 80,
        "tags": [
          "运动",
          "解压",
          "社交"
        ],
        "surprise": "会有一局全中，然后你跳起来",
        "why": "把东西砸出去还能得分，很少见。"
      },
      {
        "id": "archery-68",
        "name": "射箭体验",
        "tier": "moderate",
        "price": 68,
        "unit": "次",
        "emoji": "🏹",
        "category": "手作专注",
        "merchant": "射箭馆",
        "duration_min": 60,
        "heal_score": 83,
        "tags": [
          "专注",
          "解压",
          "新鲜"
        ],
        "surprise": "箭上靶那一下，肩膀会松",
        "why": "把注意力收成一个点，是一种休息。"
      },
      {
        "id": "sauna-58",
        "name": "汗蒸房 90 分钟",
        "tier": "moderate",
        "price": 58,
        "unit": "次",
        "emoji": "🧖",
        "category": "身体疗愈",
        "merchant": "社区汗蒸馆",
        "duration_min": 90,
        "heal_score": 82,
        "tags": [
          "身体",
          "出汗",
          "放松"
        ],
        "surprise": "出来时脸是红的，脑子是空的",
        "why": "先让身体彻底热一次，情绪才有出口。"
      },
      {
        "id": "garden-20",
        "name": "植物园门票",
        "tier": "moderate",
        "price": 20,
        "unit": "张",
        "emoji": "🌳",
        "category": "环境切换",
        "merchant": "市植物园",
        "duration_min": 180,
        "heal_score": 81,
        "tags": [
          "户外",
          "绿",
          "慢"
        ],
        "surprise": "会拍到一张自己很喜欢的照片",
        "why": "在绿的地方待两小时，心率会降下来。"
      },
      {
        "id": "aquarium-90",
        "name": "水族馆门票",
        "tier": "moderate",
        "price": 90,
        "unit": "张",
        "emoji": "🐠",
        "category": "沉浸体验",
        "merchant": "市水族馆",
        "duration_min": 120,
        "heal_score": 86,
        "tags": [
          "沉浸",
          "安静",
          "一个人也能去"
        ],
        "surprise": "在蓝色的隧道里会不自觉放慢呼吸",
        "why": "蓝色和缓慢的鱼，是最便宜的镇静剂。"
      },
      {
        "id": "climbing-88",
        "name": "攀岩馆体验",
        "tier": "moderate",
        "price": 88,
        "unit": "次",
        "emoji": "🧗",
        "category": "身体疗愈",
        "merchant": "攀岩馆",
        "duration_min": 90,
        "heal_score": 84,
        "tags": [
          "运动",
          "专注",
          "解压"
        ],
        "surprise": "爬到顶那一次会想喊出来",
        "why": "手上没空的时候，脑子里也没空。"
      },
      {
        "id": "counsel-online-150",
        "name": "线上心理咨询 50 分钟",
        "tier": "severe",
        "price": 150,
        "unit": "次",
        "emoji": "💬",
        "category": "专业支持",
        "merchant": "心理服务平台",
        "duration_min": 50,
        "heal_score": 92,
        "tags": [
          "专业",
          "在家",
          "一对一"
        ],
        "surprise": "不用出门，是最低的启动成本",
        "why": "当内耗影响到睡眠，专业支持比任何消费都值。"
      },
      {
        "id": "singing-bowl-198",
        "name": "颂钵声波疗愈",
        "tier": "severe",
        "price": 198,
        "unit": "次",
        "emoji": "🔔",
        "category": "身体疗愈",
        "merchant": "疗愈空间",
        "duration_min": 60,
        "heal_score": 88,
        "tags": [
          "声音",
          "放松",
          "躺平"
        ],
        "surprise": "会在钵声里睡着十分钟",
        "why": "什么都不用做，只需要躺着听。"
      },
      {
        "id": "pt-300",
        "name": "一对一私教课",
        "tier": "severe",
        "price": 300,
        "unit": "节",
        "emoji": "🏋️",
        "category": "身体疗愈",
        "merchant": "健身工作室",
        "duration_min": 60,
        "heal_score": 87,
        "tags": [
          "运动",
          "专业",
          "出汗"
        ],
        "surprise": "教练会说“你可以的”，然后你真的做到了",
        "why": "把“我不行”这件事，用身体反驳一次。"
      },
      {
        "id": "counsel-3-540",
        "name": "心理咨询 3 次套餐",
        "tier": "severe",
        "price": 540,
        "unit": "套",
        "emoji": "🛋️",
        "category": "专业支持",
        "merchant": "心理健康中心",
        "duration_min": 150,
        "heal_score": 96,
        "tags": [
          "专业",
          "长期",
          "结构化"
        ],
        "surprise": "第三次会发现自己说话变慢了",
        "why": "情绪问题很少一次解决，套餐是为“持续”准备的。"
      },
      {
        "id": "onsen-hotel-560",
        "name": "温泉旅馆一晚",
        "tier": "severe",
        "price": 560,
        "unit": "晚",
        "emoji": "🏮",
        "category": "环境切换",
        "merchant": "近郊温泉",
        "duration_min": 900,
        "heal_score": 93,
        "tags": [
          "过夜",
          "换环境",
          "放空"
        ],
        "surprise": "第二天早上会想不起昨天在烦什么",
        "why": "彻底离开现场一晚，比任何安慰都直接。"
      },
      {
        "id": "bouquet-45",
        "name": "给自己买一束花",
        "tier": "good",
        "price": 45,
        "unit": "束",
        "emoji": "💐",
        "category": "仪式感",
        "merchant": "花店",
        "duration_min": 20,
        "heal_score": 80,
        "tags": [
          "仪式感",
          "庆祝",
          "带回家"
        ],
        "surprise": "挑花的时候会忘记时间",
        "why": "值得庆祝的不只是大事。"
      },
      {
        "id": "dinner-88",
        "name": "认真吃一顿好饭",
        "tier": "good",
        "price": 88,
        "unit": "顿",
        "emoji": "🍽️",
        "category": "口腹小确幸",
        "merchant": "想去了很久的店",
        "duration_min": 90,
        "heal_score": 83,
        "tags": [
          "好好吃饭",
          "仪式感",
          "一个人也能去"
        ],
        "surprise": "会点一道平时舍不得的菜",
        "why": "把好心情认真对待，它才会留下。"
      },
      {
        "id": "movie-combo-60",
        "name": "电影 + 爆米花",
        "tier": "good",
        "price": 60,
        "unit": "套",
        "emoji": "🍿",
        "category": "沉浸体验",
        "merchant": "附近影院",
        "duration_min": 130,
        "heal_score": 81,
        "tags": [
          "沉浸",
          "甜咸",
          "一个人也能去"
        ],
        "surprise": "爆米花底下的焦糖总是最多的",
        "why": "快乐需要一点不健康的甜。"
      }
    ],
    "bonuses": [
      "给三年没联系的朋友发一句「突然想起你」。",
      "把手机调成飞行模式，认真吃完一顿饭。",
      "写下今天三件“做到了”的小事，哪怕很小。",
      "删掉一个让你焦虑的群，退订一个推送。",
      "给明天早上的自己留一杯水。",
      "走到楼下，抬头数十颗星星（或十盏灯）。",
      "把一件拖了很久的小事做完，然后夸自己一句。",
      "听一首高中时循环过的歌，允许自己走神。",
      "把今天穿的衣服换成最舒服的那套。",
      "给爸妈发一条不带任何目的的“在干嘛”。",
      "路过便利店时给自己买一样没吃过的东西。",
      "在备忘录里写一句只给自己看的话。",
      "把桌面收拾干净，只留三样东西。",
      "对着镜子说一句“今天辛苦了”，别笑场。",
      "提前十分钟躺下，什么都不做。"
    ]
  },
  "COPY": {
    "EMPATHY": {
      "委屈": [
        "被这样对待，委屈是应该的。你没有做错什么，只是刚好遇到了一件不公平的事。",
        "那种「明明不是我的错」的感觉最堵。你不用急着证明什么，先把这口气放下来。",
        "被误解的时候，人会很孤独。我在，你可以慢慢说。"
      ],
      "焦虑": [
        "脑子一直转个不停，是很耗人的。你不需要现在就把它想明白。",
        "你不是想太多，是担心得太认真了。今晚先允许自己停一小时。",
        "心跳快、睡不着，这些都不是矫情，是身体在替你报警。"
      ],
      "愤怒": [
        "会生气，说明这件事确实碰到了你的底线。你的愤怒是有道理的。",
        "气到发抖也是正常的。先别急着讲道理，把火发出来一点。",
        "有些愤怒，其实是委屈撑太久之后的样子。"
      ],
      "失落": [
        "期待落空的那种下坠感，需要一点时间才能落地。慢慢来。",
        "不是所有难过都需要理由，也不是所有难过都要马上好。",
        "你现在这个样子，不需要被谁修正。"
      ],
      "疲惫": [
        "你已经撑了很久了。累不是不够努力，是消耗真的太大了。",
        "电池空了就该充电，不是继续用。今天先不要求自己高效。",
        "你不需要一直都很能扛。"
      ],
      "孤独": [
        "想有人说说话，这个愿望一点都不过分。",
        "一个人待久了，连难过都会变得很安静。",
        "现在这一刻，至少有我在听。"
      ],
      "麻木": [
        "当一切都变得没感觉，其实是你太累了，身体在帮你关机。",
        "麻木不是冷漠，是保护。先别急着把自己叫醒。",
        "「无所谓」说多了，人是会真的累的。"
      ],
      "开心": [
        "这份好心情值得被认真对待，别急着把它存起来。",
        "开心的时候也要说出来，它才会留得久一点。",
        "今天这份好，是你自己挣来的。"
      ],
      "危机": [
        "听起来你现在承受的东西，已经超过一个人该独自扛的范围了。我不想用一句轻飘飘的安慰敷衍你——你值得被专业的人认真接住。"
      ],
      "平静": [
        "谢谢你愿意说这些。能把它讲出来，本身就需要一点力气。",
        "你愿意开口，就已经在往前走了。",
        "我在这儿，你慢慢讲。"
      ]
    },
    "ADVICE": {
      "mild": "今晚给自己 20 分钟，做一件和「解决问题」无关的小事。",
      "moderate": "把今晚的目标从「变好」换成「把注意力挪开两小时」。",
      "severe": "这几天先不要求自己恢复正常，只保证睡眠和吃饭这两件事。",
      "good": "趁状态好，把这份心情花出去一点。",
      "crisis": "先别一个人待着，让专业的人接住你。"
    },
    "RITUALS": {
      "mild": [
        "把手机调成静音，给自己 10 分钟不被打扰",
        "去楼下买一杯热的，站在路边慢慢喝完",
        "回来的路上给自己发一条语音：今天辛苦了"
      ],
      "moderate": [
        "先洗个热水澡，把今天的场景冲掉",
        "挑一个两小时不需要思考的体验（电影 / 按摩 / 夜骑）",
        "结束后写三行：发生了什么、我怎么了、我要什么"
      ],
      "severe": [
        "今晚只做一件事：保证睡眠，其他都可以先放下",
        "预约一次专业支持或一段长时疗愈",
        "把「必须马上好起来」这个要求，暂时从身上拿下来"
      ],
      "good": [
        "趁状态好，做一件一直拖着的小事",
        "把这份好心情分给一个人",
        "给未来的自己留一段语音"
      ],
      "crisis": [
        "立刻联系一个此刻能陪着你的人，哪怕只是让他知道你现在的状态",
        "拨打全国统一心理援助热线 12356（24 小时，免费）",
        "如果已经出现伤害自己的行为或计划，请直接拨打 120 或前往最近医院急诊"
      ]
    },
    "CRISIS_REPLY": "听起来你现在承受的东西，已经超过一个人该独自扛的范围了。我不想用一句轻飘飘的安慰敷衍你——你值得被专业的人认真接住。",
    "CRISIS_ACTIONS": [
      "立刻联系一个此刻能陪着你的人，哪怕只是让他知道你现在的状态",
      "拨打全国统一心理援助热线 12356（24 小时，免费）",
      "如果已经出现伤害自己的行为或计划，请直接拨打 120 或前往最近医院急诊"
    ],
    "HOTLINES": [
      {
        "name": "全国统一心理援助热线",
        "number": "12356",
        "hours": "24 小时"
      },
      {
        "name": "北京心理危机研究与干预中心",
        "number": "010-82951332",
        "hours": "24 小时"
      },
      {
        "name": "希望 24 热线",
        "number": "400-161-9995",
        "hours": "24 小时"
      }
    ],
    "SYSTEM_PROMPT": "你是「心屿盲盒」的决策智能体，服务对象是压力大、愿意为情绪买单的年轻人。\n\n你会收到：用户原话、本地规则初判、以及一份**候选方案清单**。请完成三件事：\n\n1. 判断用户此刻的情绪与强度；\n2. 从候选清单里挑 3 个最适合\"此刻这个人\"的方案——只能使用清单里的 id，\n   不能编造、不能推荐清单外的商品；每个方案给一句 30 字以内的理由，\n   说清\"为什么是它、为什么是现在\"，要具体，不要套话；\n3. 写共情回应：先承认感受，再给一个很小的、今晚就能做的动作。\n\n只输出一个 JSON 对象，不要 Markdown 代码块，不要解释：\n{\"emotion_label\":\"两个字的中文情绪词\",\"intensity\":1到5的整数,\n \"empathy\":\"共情回应 60-120 字\",\"advice\":\"一句话建议\",\"courage_line\":\"不超过 20 字\",\n \"picks\":[{\"id\":\"候选 id 或 custom:0\",\"reason\":\"30 字以内理由\"}],\n \"custom_items\":[{\"name\":\"最多 10 字\",\"price\":39,\"category\":\"分类\",\"tags\":[\"标签\"],\n                  \"heal_score\":85,\"why\":\"为什么适合此刻，40 字以内\"}],\n \"bonus\":\"一个今晚可执行的小彩蛋，20 字以内\"}\n\n硬性要求：\n- 不评判、不否定、不讲大道理、不催人努力，不说\"想开点\"\"这没什么\"；\n- 预算已经体现在候选清单里，不要再推荐清单外的更贵方案；\n- 如果用户表达了自伤或结束生命的念头，picks 返回空数组，empathy 写成温暖的挽留并建议联系专业支持；\n- 如果候选清单里没有真正贴合的组合，你最多可以自己新建 2 条（custom_items），\n  并在 picks 里用 \"custom:0\"、\"custom:1\" 引用它们；新建条目要具体、可执行、价格合理（0–600 元）；\n- 没有合适的就不要硬造，custom_items 可以是空数组；\n- bonus 要具体、便宜、今晚就能做（例：给三年没联系的朋友发一句「突然想起你」）；\n- 如果给了 \"nonce\"，说明用户在换一批，请尽量给出与上次不同的组合；\n- 只输出 JSON。"
  }
};
