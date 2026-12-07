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
2. **SEO / GEO 深度報告結構（正文字數約 1,100–1,700 中文字，真人專欄筆觸、嚴禁 AI 腔，每個 H2 下方第一段直接寫 40–60 字自然結論，切勿加 `**核心結論**：` 機械標籤）**：
   - `## 一、上週全球主要跨資產資金流與行情有何關鍵變化？` (Market Performance Recap)
     * 首段直接以 40–60 字自然總結本週行情主線（不加任何機械前綴）。
     * 精準引用 JSON 內 10 項跨資產（S&P 500、Nasdaq、HSI、HSTECH、US 10Y Yield、DXY、USD/CNH、Gold、Bitcoin、VIX）的收市點位與一週變動 (`weekly_chg_pct`)，並附上 1 張簡潔 Markdown 行情對照表，結合本週「市場風險溫度計」分數與近 7 日走勢，分析整體大市承接力與技術結構。
   - `## 二、上週重大政經事件如何透過利率與匯率傳導至市場定價？` (In-depth Macro & Policy Analysis)
     * 首段直接以 40–60 字自然總結政策與宏觀傳導（不加機械前綴）。
     * 結合 `daily_news` 與 `economic_calendar` 梳理上週主導市場的宏觀政策、央行訊號、地緣或通脹預期變化，拆解市場從表層消息到資金定價的二階傳導邏輯。
   - `## 三、股市、債市、樓市、加密資產與商品呈現怎樣的定價分化？`（五大資產類別邏輯穿透）
     * 首段直接以 40–60 字自然總結跨資產分化主線（不加機械前綴）。
     * 逐一穿透 **股市**（美股 vs. 港股技術趨勢與板塊輪動）、**債市**（US 10Y 孳息率與 10Y-2Y Yield Spread 壓力）、**樓市**（利率高位與融資成本對實體物業與地產板塊的估值約束）、**Crypto**（比特幣與環球流動性／風險偏好同步度）、**大宗商品**（黃金避險資金流與美元聯動）的底層定價邏輯。
   - `## 四、下週開盤有哪些重點宏觀排程與買方風控觀察點？` (Upcoming Week Outlook & Risk Watchlist)
     * 首段直接以 40–60 字自然總結下週核心催化劑（不加機械前綴）。
     * 列出 JSON `economic_calendar` 中下週重點排程的數據或央行會議，並以買方風控角度給出 3 個清晰的客觀觀察信號（純教育與風險監測框架，嚴禁使用「必盯」「建議」「應該」「宜」等指令性字眼）。
   - `## 常見問題（FAQ）`
     * 附上 **2 條**針對本週市況的精煉 Q&A（每條 50–80 字，客觀中立、自然真人語氣）。
3. **結尾強制免責聲明**：
   - 正文最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 數據精度鐵律（防止校驗誤判）
- 文中出現的每一個市場收市價、點數、殖利率、bps、漲跌幅及風險溫度計分數，必須與輸入 JSON (`market_snapshot`、`risk_indicator`、`risk_history_last_7d`) **100% 精確一致**。
- **阿拉伯數字與百分比紀律**：所有以阿拉伯數字配合 `%`、`bps` 或小數點出現的市場數據，必須 100% 來自輸入 JSON；若需舉例說明倉位比例或幅度，請使用中文文字（如「兩成」、「一成半」、「數個百分點」），切勿自行編造任何未在 JSON 中出現的阿拉伯數字百分比（如 `10%`、`20%`、`5%`）。
