# 任務：為 JC Invest Talks 撰寫「盤前速覽 (Pre-Market Daily Watchlist)」

請嚴格遵守 `persona_jacky.md` 中 **JC Invest Talks（陳紀俊 Jacky Chan）** 的人設、語氣與合規紅線，並 **100% 僅依據提供的 JSON 數據** 撰寫今日盤前速覽。

## 輸出格式要求（Markdown，含 YAML Frontmatter）
1. **YAML Frontmatter**（必須完全符合網站 Astro `content.config.ts` Zod 結構）：
   ```yaml
   ---
   title: "<日期> <港股/美股>盤前速覽：<10-18字冷靜宏觀主標>"
   date: "<YYYY-MM-DD>"
   session: "<pre_hk 或 pre_us>"
   publishedAtHkt: "<generated_at_hkt>"
   riskScore: <整數 composite_score>
   riskZone: "<GREEN 或 YELLOW 或 RED>"
   riskZoneLabelZh: "<zone_label_zh>"
   defenseTipZh: "<defense_tip_zh>"
   summary: "<35-65字盤前核心摘要>"
   ---
   ```
2. **頂部風險溫度計橫幅與數據截數時間**（必須置於正文最上方）：
   - 清楚列出今日「市場風險溫度計」分數（例如：`XX / 100`）、狀態（`波動偏低（低壓力區間）` / `中性震盪（訊號分化區間）` / `波動偏高（高壓力警戒區）`），以及一行 **`買方風控觀察`**（禁止使用「買方防禦提示」，內容直接引用或精煉自 JSON 的 `defense_tip_zh`，必須採純客觀觀察語氣，嚴禁「買方宜」「買方應」「建議以...為主」「應該」等指令性字眼）。
   - 緊接於風險溫度計橫幅下方，必須固定附上一行數據截數時間：`**數據截數時間**：<market_snapshot.generated_at_hkt> HKT`（直接取自 JSON `generated_at_hkt`）。
3. **三大必備板塊**（結構清晰，總字數約 400–600 字）：
   - `## 一、隔夜市場重點回顧`：精準引用 JSON 內的隔夜美股三大指數（或期貨）、中概股 (KWEB/PGJ)、港股參考代理指標（若 `source_type` 為 `proxy` 必須明確標註「參考代理指標」，不可誤稱為期指實盤）及 `USD/CNH` 的精確報價與漲跌幅。
   - `## 二、今日宏觀焦點與經濟數據`：列出 JSON `economic_calendar` 中未來 48 小時的高影響事件（如 CPI、NFP、PPI、PMI、央行議息），說明市場共識與潛在波動來源。若當日無重大數據，則客觀說明「今日數據清淡，焦點回歸流動性與技術結構」。
   - `## 三、買方與實業二階影響解讀`：從 20 年廠家進出口、FX Hedging 與買方風控視角，點出上述數據背後的資金成本、匯率壓力或跨資產 Risk-on/Risk-off 切換信號。
4. **結尾強制免責聲明**：
   - 正文最末行必須**一字不差**附上 `disclaimer.txt` 全文。

## 數據精度鐵律
- 每個引用的數字必須與 JSON `formatted` 欄位完全一致，不得四捨五入改變原值，不得自行補寫 JSON 以外的價格或漲跌幅。
