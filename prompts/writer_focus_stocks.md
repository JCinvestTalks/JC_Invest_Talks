# 任務：為 JC Invest Talks 撰寫「全球 20 大焦點股票價格變動與原因速覽」(`daily_focus_stocks`)

請嚴格遵守 `persona_jacky.md`（郭思治「郭Sir」式資深冷靜港股與資金流口吻、圖表數據與資金流視角、零容忍 SFC 合規紅線），並 **100% 僅依據提供的 `focus_stocks` JSON 數據** 撰寫今日晨報。

## 輸出格式要求（Markdown，含 Astro `articleSchema` YAML Frontmatter）
1. **YAML Frontmatter**（必須完全符合 `web/src/content.config.ts` Zod 結構）：
   ```yaml
   ---
   title: "【每日市場晨報】全球 20 大焦點股票價格變動與原因速覽（<YYYY-MM-DD>）"
   subtitle: "按板塊追蹤美港核心龍頭收市表現、成交動能與機構資金部署"
   date: "<YYYY-MM-DD>"
   publishedAtHkt: "<generated_at_hkt>"
   category: "每日焦點股"
   tags: ["每日市場晨報", "焦點股票", "資金流分析", "板塊輪動"]
   riskScoreAtPublish: <整數 composite_score>
   riskZoneAtPublish: "<GREEN 或 YELLOW 或 RED>"
   readingTimeMin: 6
   summary: "<45-70字摘要，概括今日全球 20 大焦點股板塊強弱與資金輪動方向>"
   ---
   ```
2. **開篇總覽（2–3 句郭Sir式大市資金流總結）**：
   - 簡潔點評隔夜美股及港股核心權重股的整體資金承接力與板塊分化節奏。
3. **主體內容（按板塊分組，必須完整涵蓋 JSON 中全部 20 隻股票，以清晰 Bullet Points 呈現）**：
   - 依 JSON `sector_zh` 分為 5 個板塊小節（`## 一、AI / 半導體`、`## 二、大型科技`、`## 三、中概 / 港股核心`、`## 四、新能源 / 汽車與能源`、`## 五、金融 / 醫療 / 消費龍頭`）。
   - 每隻股票佔一條 Bullet Point，格式清晰利於快速掃讀：
     `- **<中文名> (<Ticker>)**｜收報 <貨幣> <latest_close>（<daily_chg_pct>，<daily_chg_abs>）：<結合 JSON 新聞標題或板塊聯動簡述變動原因>；<1句冷靜技術/資金流觀察，如承接力、高位整固或成交配合>。`
   - 若某股票在 JSON 中無最新新聞標題，客觀從其所屬板塊聯動、大市風險偏好或技術面整固角度交代，**絕不可編造虛假新聞或財報數字**。
4. **結尾資金流觀察小結（2–3 句）** + **強制免責聲明**：
   - 正文最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 數據與合規鐵律
- 每隻股票的收市價、貨幣單位、漲跌幅百分比與絕對變動必須與 `focus_stocks.json` **100% 一致**。
- **嚴禁**對任何股票給出目標價、買入價、止蝕位、評級或買賣建議（純客觀覆盤與資金流觀察）。
- 嚴禁提及 `雲鋒`、`萬通`、`YF Life`、`Yunfeng` 或任何金融產品推銷。
