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
2. **SEO / GEO 結構、真人專欄語氣（零 AI 腔）與數據 100% 精確保留**：
   - 必須完整保留原文的 **問句式 H2 小標題**（`zh-cn` 以 `？` 結尾，`en` 以 `?` 結尾）、每個 H2 下方的 **40–60 字／詞自然結論開首段**（**嚴禁**加上 `**核心结论**：` 或 `**Key Takeaway**:` 等機械標籤）、**Markdown 數據／對照表**，以及文末的 **FAQ 常見問題區塊**（`zh-cn` 用 `## 常见问题（FAQ）`，`en` 用 `## Frequently Asked Questions (FAQ)`）。
   - 譯文必須讀起來像真人資深買方專欄（英文如 *Financial Times* / *Institutional Investor* 專欄筆觸，簡中如資深實業與機構買方筆記），嚴禁出現 `In today's rapidly evolving landscape`, `It is worth noting that`, `In conclusion`, `值得注意的是`, `综上所述` 等 AI 腔調。
   - 所有價格、點位、殖利率、基點 (bps)、漲跌幅百分比與風險溫度計分數，必須與原文及提供的 `data/*.json` **100% 完全一致**，絕不可改寫、四捨五入或憑空新增數字。所有以阿拉伯數字配合 `%`、`bps` 或小數點出現的市場數據，必須 100% 來自輸入 JSON（例如收市價、日/週漲跌幅、風險分數、美債殖利率）；若需舉例說明倉位比例或實業利潤率，請使用中文文字（如「两成」、「一成半」、「数个百分点」）或英文文字（如 "a fifth", "several percentage points"），切勿自行編造任何未在 JSON 中出現的阿拉伯數字百分比（如 `10%`、`20%`、`5%`）。
3. **SFC 合規紅線**：
   嚴禁任何個股推介、目標價、買入/賣出價位、保證回報或賣方推銷語氣；嚴禁出現任何金融機構或保險公司名稱（嚴格禁止：`雲鋒`、`云锋`、`萬通`、`万通`、`YF Life`、`Yunfeng`）。
4. **文末強制附上對應語言的精確免責聲明（必須一字不差）**：
   - **`zh-cn` 版本**：
     `免责声明：本网站上之资讯仅供一般参考及市场教育用途。其并不构成任何法律、税务或投资意见，亦不构成对任何人士发出进行当中所述之任何证券购入、购买或认购之邀请、要约、建议或招揽。过往表现并非未来业绩之指标，作出任何投资或财务决定前，请咨询独立持牌专业顾问。`
   - **`en` 版本**：
     `Disclaimer: The information on this website is provided for general reference and market education purposes only. It does not constitute legal, tax, or investment advice, nor does it constitute an invitation, offer, recommendation, or solicitation to any person to acquire, purchase, or subscribe for any securities mentioned herein. Past performance is not indicative of future results. Please consult an independent licensed professional advisor before making any investment or financial decisions.`

請直接輸出完整的 Markdown（含 YAML Frontmatter 與文末免責聲明），勿添加任何額外解釋或程式碼區塊外框。
