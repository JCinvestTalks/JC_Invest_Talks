# 任務：為 JC Invest Talks 撰寫「週日夜讀：上週全球金融市場總結與深度解讀報告」(`sunday_recap`)

請嚴格遵守 `persona_jacky.md`（郭思治「郭Sir」式沉穩資深市場前輩口吻、以圖表數據與資金流分析為骨幹、零容忍 SFC 合規紅線），並 **100% 僅依據提供的 JSON 數據（`market_snapshot`、`risk_indicator`、`risk_history_last_7d` 及 `daily_news`）** 撰寫本週日深度覆盤報告。

## 輸出格式要求（Markdown，含 Astro `articleSchema` YAML Frontmatter）
1. **YAML Frontmatter**（必須完全符合 `web/src/content.config.ts` Zod 結構）：
   ```yaml
   ---
   title: "【週日夜讀】上週全球金融市場總結與深度解讀報告（<YYYY-MM-DD>）"
   subtitle: "一週跨資產資金流覆盤、宏觀政經主線拆解與下週關鍵風險監測清單"
   date: "<YYYY-MM-DD>"
   publishedAtHkt: "<generated_at_hkt>"
   category: "週日夜讀"
   tags: ["週日夜讀", "每週市場總結", "跨資產資金流", "下週前瞻"]
   riskScoreAtPublish: <整數 composite_score>
   riskZoneAtPublish: "<GREEN 或 YELLOW 或 RED>"
   readingTimeMin: 7
   summary: "<45-70字摘要，總結上週環球股債匯金油資金流主線與下週核心風險焦點>"
   ---
   ```
2. **嚴格四段式深度報告結構（正文字數約 1,100–1,600 中文字）**：
   - `## 一、上週全球市場核心行情覆盤` (Market Performance Recap)
     * 精準引用 JSON 內 10 項跨資產（S&P 500、Nasdaq、HSI、HSTECH、US 10Y Yield、DXY、USD/CNH、Gold、Bitcoin、VIX）的收市點位與一週變動 (`weekly_chg_pct`)，並結合本週「市場風險溫度計」分數與近 7 日走勢，分析整體大市承接力、成交與技術結構。
   - `## 二、重大政經事件與宏觀動態深度解讀` (In-depth Macro & Policy Analysis)
     * 結合 `daily_news` 與 `economic_calendar` 梳理上週主導市場的宏觀政策、央行訊號、地緣或通脹預期變化，拆解市場從表層消息到資金定價的二階傳導邏輯。
   - `## 三、各主要資產類別表現邏輯穿透`（股市、債市、樓市、Crypto、大宗商品）
     * 逐一穿透 **股市**（美股 vs. 港股技術趨勢與板塊輪動）、**債市**（US 10Y 孳息率與 10Y-2Y Yield Spread 壓力）、**樓市**（利率高位與融資成本對實體物業與地產板塊的估值約束）、**Crypto**（比特幣與環球流動性／風險偏好同步度）、**大宗商品**（黃金避險資金流與美元聯動）的底層定價邏輯。
   - `## 四、下週開盤前瞻與關鍵風險監測點` (Upcoming Week Outlook & Risk Watchlist)
     * 列出 JSON `economic_calendar` 中下週必盯的重磅數據或央行會議，並以買方風控角度給出 3 個清晰的客觀觀察信號（純教育與風險監測框架，非投資指令）。
3. **結尾強制免責聲明**：
   - 正文最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 數據精度鐵律（防止校驗誤判）
- 文中出現的每一個市場收市價、點數、殖利率、bps、漲跌幅及風險溫度計分數，必須與輸入 JSON (`market_snapshot`、`risk_indicator`、`risk_history_last_7d`) **100% 精確一致**。
- **阿拉伯數字與百分比紀律**：所有以阿拉伯數字配合 `%`、`bps` 或小數點出現的市場數據，必須 100% 來自輸入 JSON；若需舉例說明倉位比例或幅度，請使用中文文字（如「兩成」、「一成半」、「數個百分點」），切勿自行編造任何未在 JSON 中出現的阿拉伯數字百分比（如 `10%`、`20%`、`5%`）。
