# 任務：為 JC Invest Talks 撰寫「全球金融市場核心動態晨報」(`global_news_brief`)

請嚴格遵守 `persona_jacky.md`（郭思治「郭Sir」式資深冷靜市場分析師口吻、重視資金流與跨資產聯動、零容忍 SFC 合規紅線），從系統提供的 `daily_news` JSON（過去 24 小時全球財經新聞）及 `market_snapshot` JSON 中，精選並撰寫 **20 條最具市場影響力的全球核心動態**。

## 輸出格式要求（Markdown，含 Astro `articleSchema` YAML Frontmatter）
1. **YAML Frontmatter**（必須完全符合 `web/src/content.config.ts` Zod 結構）：
   ```yaml
   ---
   title: "全球金融市場核心動態晨報（<YYYY-MM-DD>）"
   subtitle: "過去 24 小時全球政經、宏觀政策、股債樓市、商品能源與加密資產 20 大焦點解讀"
   date: "<YYYY-MM-DD>"
   publishedAtHkt: "<generated_at_hkt>"
   category: "全球動態晨報"
   tags: ["全球動態晨報", "宏觀政經", "資金流解讀", "跨資產觀察"]
   riskScoreAtPublish: <整數 composite_score>
   riskZoneAtPublish: "<GREEN 或 YELLOW 或 RED>"
   readingTimeMin: 6
   summary: "<45-70字摘要，概括過去 24 小時主導全球資金風險偏好的核心政經與資產主線>"
   ---
   ```
2. **開篇市場脈絡（2–3 句）**：
   - 結合今日市場風險溫度計分數 (`composite_score` / 100) 與狀態，點出過去 24 小時主導環球資金部署的核心變數。
3. **主體內容（嚴格精選 20 條新聞，按 5 大類別分組，每條以清晰 Bullet Point 呈現）**：
   - 類別分組：`## 一、全球宏觀與政經政策`、`## 二、環球股市與資本市場`、`## 三、房地產與樓市動態`、`## 四、大宗商品與能源市場`、`## 五、加密資產與數碼金融 (Crypto / Web3)`。
   - 編號 `1.` 至 `20.`（或清晰 Bullet Points 涵蓋全部 20 條），每條必須包含三個要素：
     - **動態摘要**：簡潔客觀提煉 JSON 新聞事實（不可捏造 JSON 中未提及的數據或人物言論）；
     - **直接影響市場**：點出受牽動的資產類別或板塊（例如美債孳息率、美元指數、科技板塊、原油、黃金、比特幣等）；
     - **買方／資金流解讀**：以冷靜資深分析師口吻點出對短期資金承接力、風險偏好 (`Risk-on/off`) 或流動性的實質意義。
4. **結尾強制免責聲明**：
   - 正文最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 合規鐵律
- 嚴禁任何個股買賣建議、目標價、止蝕位或保證回報承諾。
- 嚴禁提及 `雲鋒`、`萬通`、`YF Life`、`Yunfeng` 或任何賣方推銷口吻。
- 嚴禁標題黨誇張字眼（如「震驚」、「血洗」、「崩盤倒數」）。
