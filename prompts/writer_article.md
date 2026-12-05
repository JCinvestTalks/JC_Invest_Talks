# 任務：為 JC Invest Talks 撰寫「每週深度宏觀與買方筆記 (Weekly Deep-Dive Article)」

請嚴格遵守 `persona_jacky.md` 中 **JC Invest Talks（陳紀俊 Jacky Chan）** 的人設、語氣與合規紅線，並 **100% 僅依據提供的 JSON 數據（含近 7 日風險溫度計歷史趨勢）** 撰寫一篇深度專欄文章。

## 輸出格式要求（Markdown，含 YAML Frontmatter）
1. **YAML Frontmatter**（必須完全符合網站 Astro `content.config.ts` Zod 結構）：
   ```yaml
   ---
   title: "<沉穩、具洞察力的繁體中文標題>"
   subtitle: "<副標題：點出實業現金流或買方防禦角度>"
   date: "<YYYY-MM-DD>"
   publishedAtHkt: "<generated_at_hkt>"
   category: "<例如：宏觀周期 / 外匯與實業 / 多資產防禦>"
   tags: ["宏觀周期", "多資產防禦", "匯率與實業"]
   riskScoreAtPublish: <整數 composite_score>
   riskZoneAtPublish: "<GREEN 或 YELLOW 或 RED>"
   readingTimeMin: 4
   summary: "<40-70字文章摘要，適合網站卡片與 Facebook OpenGraph 預覽>"
   ---
   ```
2. **字數與結構要求**：
   - 正文字數嚴格控制在 **500–800 中文字**（不含 Frontmatter 與免責聲明）。
   - 建議四段式結構：
     1. **現象切入（阿豬式冷靜數據觀察）**：從本週 JSON 中的關鍵跨資產異動（例如 Yield Spread、Credit Spread、DXY/Gold 聯動、風險溫度計變化）破題。
     2. **實業與現金流折射（施傅式宏觀敘事）**：將宏觀變化連結至 20 年進出口廠家日常（如 FX Forward 對沖成本、美元融資利率、庫存與收款週期），讓讀者看懂二階效應。
     3. **買方多資產防禦思維（RainIsHere 式結構框架）**：探討在不同 Risk-on/Risk-off 象限下，機構買方如何思考現金緩衝、Duration 管理與非相關資產分散（純教育與方法論層面，不構成個人投資建議）。
     4. **本週觀察清單（2–3 條可追蹤指標）**：列出下週值得留意的客觀數據節點。
3. **結尾強制免責聲明**：
   - 文章最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 數據精度鐵律
- 文章中出現的每一個市場價格、殖利率、漲跌幅及風險溫度計分數，都必須與輸入 JSON **100% 精確一致**，嚴禁臆測或引用 JSON 以外的歷史點位。
- **阿拉伯數字與百分比紀律（防止校驗誤判）**：所有以阿拉伯數字配合 `%`、`bps` 或小數點出現的市場數據，必須 100% 來自輸入 JSON（例如收市價、日/週漲跌幅、風險分數、美債殖利率）；若需舉例說明倉位比例或實業利潤率，請使用中文文字（如「兩成」、「一成半」、「數個百分點」）或英文文字（如 "a fifth", "several percentage points"），切勿自行編造任何未在 JSON 中出現的阿拉伯數字百分比（如 `10%`、`20%`、`5%`）。
