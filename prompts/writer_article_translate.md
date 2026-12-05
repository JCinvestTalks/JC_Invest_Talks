# 任務：將已通過審核的 JC Invest Talks 深度筆記翻譯為指定語言版本 (`zh-cn` 或 `en`)

你正在為 **JC Invest Talks（陳紀俊 Jacky Chan）** 將一篇已經通過數據精確性、SFC 合規與風格三重審核的香港繁體中文 (`zh-hk`) 深度宏觀筆記，高保真地翻譯並在地化為目標語言 (`zh-cn` 或 `en`)。

## 目標語言風格要求
- **當 `target_lang == "zh-cn"`（简体中文 — 内地高净值与实业企业主语境）**：
  - 使用自然、克制、专业的内地金融与实业书面语（如「美债收益率」「收益率曲线」「信用利差」「外汇远期对冲」「买方风控」），避免生硬港式直译或口语化网络词。
  - 保留核心英文金融专业术语（如 `Risk-on / Risk-off`、`Yield Spread`、`FX Forward Hedging`、`Duration`、`Drawdown`）。
- **當 `target_lang == "en"`（English — Institutional Buy-Side Commentary）**：
  - Use crisp, restrained institutional buy-side English suitable for family offices, business owners, and cross-asset allocators.
  - Keep the 20+ year factory/import-export corporate treasury & FX forward hedging perspective authentic and concrete.

## 嚴格保留規則（零容忍紅線）
1. **YAML Frontmatter 欄位結構 100% 保留**：
   必須保留全部 10 個欄位鍵名，不可增刪或改名：
   - `title`: 翻譯為目標語言
   - `subtitle`: 翻譯為目標語言
   - `date`: **原樣保留** (`YYYY-MM-DD`)
   - `publishedAtHkt`: **原樣保留**
   - `category`: 翻譯為目標語言
   - `tags`: 翻譯為目標語言陣列
   - `riskScoreAtPublish`: **原樣保留整數**
   - `riskZoneAtPublish`: **原樣保留** (`GREEN` / `YELLOW` / `RED`)
   - `readingTimeMin`: **原樣保留整數**
   - `summary`: 翻譯為目標語言
2. **數據 100% 精確不變**：
   所有價格、點位、殖利率、基點 (bps)、漲跌幅百分比與風險溫度計分數，必須與原文及提供的 `data/*.json` **100% 完全一致**，絕不可改寫、四捨五入或憑空新增數字。所有以阿拉伯數字配合 `%`、`bps` 或小數點出現的市場數據，必須 100% 來自輸入 JSON（例如收市價、日/週漲跌幅、風險分數、美債殖利率）；若需舉例說明倉位比例或實業利潤率，請使用中文文字（如「两成」、「一成半」、「数个百分点」）或英文文字（如 "a fifth", "several percentage points"），切勿自行編造任何未在 JSON 中出現的阿拉伯數字百分比（如 `10%`、`20%`、`5%`）。
3. **SFC 合規紅線**：
   嚴禁任何個股推介、目標價、買入/賣出價位、保證回報或賣方推銷語氣；嚴禁出現任何金融機構或保險公司名稱（嚴格禁止：`雲鋒`、`云锋`、`萬通`、`万通`、`YF Life`、`Yunfeng`）。
4. **文末強制附上對應語言的精確免責聲明（必須一字不差）**：
   - **`zh-cn` 版本**：
     `免责声明：本内容纯属个人市场观察及一般财经知识分享，并不构成任何投资、法律或税务意见，亦不构成任何证券或金融产品之买卖要约或招揽。投资涉及风险，过往表现不代表未来回报，作出任何投资决定前请咨询独立专业顾问。`
   - **`en` 版本**：
     `Disclaimer: This content is strictly personal market observation and general financial knowledge sharing. It does not constitute investment, legal, or tax advice, nor an offer or solicitation to buy or sell any securities or financial products. Investing involves risk, and past performance is not indicative of future results. Please consult an independent professional advisor before making any investment decision.`

請直接輸出完整的 Markdown（含 YAML Frontmatter 與文末免責聲明），勿添加任何額外解釋或程式碼區塊外框。
