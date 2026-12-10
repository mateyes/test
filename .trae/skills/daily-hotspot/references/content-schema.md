# content_YYYYMMDD.json · 完整 Schema

所有事实先写入此结构化数据文件，`generate.py` 只读取不生成事实。

```json
{
  // ====== 元数据 ======
  "date": "20261210",                        // string, 必填, 8位日期
  "date_cn": "2026.12.10",                   // string, 必填, 展示用日期

  // ====== PPT 封面 ======
  "title": "体检空腹8小时到底能喝水吗",        // string, 必填, 事件短名
  "deck_title": "体检前必看！空腹8小时到底能喝水吗？",  // string, 必填, PPT封面主标题
  "deck_subtitle": "99%的人都搞错了的体检误区",          // string, 可选, PPT封面副标题

  // ====== 页脚来源 ======
  "sources_note": "资料来源：国家卫健委《静脉血液标本采集指南》、北京/上海/福建/陕西卫健委、深圳卫健委",
  // string, 必填, 用于 PPT 每页页脚和短文页脚, 控制在 80 字以内

  // ====== PPT 幻灯片数组 ======
  // 建议 8 页: 封面 + 3-4 知识页 + 1 故事延伸 + 1 知识梳理 + 结尾
  "slides": [
    {
      "layout": "cover",                     // 必填, cover|content|dual-column|story|timeline|ending
      "kicker": "2026.12.10 · 生活健康科普",  // string, 必填, 页面小标签（短）
      "title": "体检前必看！",               // string, 必填, 页面大标题
      "bullets": ["99% 的人都搞错了的体检误区"],  // string[], 必填, 要点列表（≤6条，每条≤40字）
      "quote": ""                            // string, 仅 story/ending 页使用
    },
    {
      "layout": "content",
      "kicker": "误区一",
      "title": "空腹 = 滴水不沾？错！",
      "bullets": [
        "医学空腹是「禁食」，不是「禁水」",
        "体检前可喝 100ml 以内的少量白开水",
        "完全禁水反而加重血液黏稠",
        "严重时可能引发血管充盈不佳、晕厥"
      ],
      "quote": ""
    },
    {
      "layout": "dual-column",               // ✅❌ 两列对比
      "kicker": "误区三",
      "title": "什么能碰，什么绝对不行？",
      "bullets": [
        "✅ 白开水：100ml 以内安全",
        "✅ 必要药物：遵医嘱照常服用",
        "❌ 果汁 / 奶 / 茶 / 咖啡 / 饮料",
        "❌ 口香糖 / 烟 / 含糖饮料"
      ]
    },
    {
      "layout": "story",                     // 故事页 + 深色引用语卡
      "kicker": "延伸阅读",
      "title": "空腹吃山楂，胃里长出 8cm 结石",
      "bullets": ["深圳七旬老人空腹吃十几颗山楂",
                  "三天后胃疼呕吐，CT 查出 8cm 巨结石",
                  "老人本身胃动力弱，是高危人群",
                  "冬季高发：柿子、山楂、黑枣别空腹吃"],
      "quote": "山楂、柿子味美，但空腹大量食用，胃酸充足又没有食物稀释，鞣酸和胃酸容易形成胃结石。——浙江大学医学院附属第一医院"
    },
    {
      "layout": "timeline",                  // 时间线（节点颜色按位置自动分配）
      "kicker": "小知识",
      "title": "身体的「空腹应激反应」",
      "bullets": ["空腹 0～8h：正常消化吸收",
                  "空腹 8～14h：代谢基线平稳，采血最佳",
                  "空腹 14～16h：开始接近代偿临界",
                  "空腹 16h+：机体启动糖原消耗代偿",
                  "→ 白蛋白、葡萄糖降低，胆红素升高"]
    },
    {
      "layout": "ending",
      "kicker": "记住这三句话",
      "title": "体检不踩坑",
      "bullets": ["① 可喝少量白开水（≤100ml）",
                  "② 空腹控制在 12～14 小时",
                  "③ 药物该吃就吃，遵医嘱不自行停"],
      "quote": "体检是了解自己身体的窗口，科学对待，才能获得准确结果。"
    }
  ],

  // ====== 短文 ======
  "article": {
    "title": "体检空腹8小时，到底能不能喝水？",
    // string, 必填, 8-18 字，有吸引力但不标题党

    "body": "你有没有过这样的经历：...正文 450-550 字..."
    // string, 必填, UTF-8 明文，\n\n 分段，扣除空行后字符数 450-550
  },

  // ====== 来源（交叉核对）======
  // array, 必填, 至少 4 个权威来源，至少 2 个独立来源交叉核对过每条事实
  "sources": [
    {"name": "国家卫健委《静脉血液标本采集指南》", "url": "http://www.nhc.gov.cn"},
    {"name": "北京市卫生健康委员会", "url": "https://wjw.beijing.gov.cn"},
    {"name": "深圳卫健委", "url": "https://m.weibo.cn"},
    {"name": "光明网健康频道", "url": "http://health.gmw.cn"}
  ]
}
```

## 字段速查

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| date | string (8) | ✅ | 执行日期 YYYYMMDD |
| date_cn | string | ✅ | 展示用日期 |
| title | string | ✅ | 事件短名 |
| deck_title | string | ✅ | PPT 封面主标题 |
| deck_subtitle | string | ⭕ | 封面副标题 |
| sources_note | string | ✅ | 页脚来源（≤80 字） |
| slides | array (5-10) | ✅ | PPT 页数组 |
| slides[].layout | enum | ✅ | cover / content / dual-column / story / timeline / ending |
| slides[].kicker | string | ✅ | 页面小标签 |
| slides[].title | string | ✅ | 页面大标题 |
| slides[].bullets | string[] (≤6) | ✅ | 要点，每条 ≤40 字 |
| slides[].quote | string | ⭕ | 引用语（story / ending 页用） |
| article.title | string (8-18) | ✅ | 短文标题 |
| article.body | string (450-550) | ✅ | 短文正文 |
| sources | array (≥4) | ✅ | 权威来源 |

## 禁止项（不得写入 JSON）

- 任何 AI 水印相关词汇（见 SKILL.md 第 3 节 Step 6 清单）
- 未经权威来源交叉核对的事实
- 涉及具体个人隐私信息（姓名、住址、电话、身份证、未成年人信息）
- 编造数据或引言
