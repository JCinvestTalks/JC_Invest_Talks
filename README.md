# 陳紀俊 (Jacky Chan) 個人投資知識 IP 自動化系統

本專案為陳紀俊（20 年進出口廠家與外匯對沖 + 20 年買方多資產投資背景）打造的全雲端個人宏觀投資知識 IP 系統。採用 **純教育與買方風控視角**，嚴格遵守香港證監會 (SFC) 合規紅線，並透過 **多智能體 (Multi-Agent) + 三重審核 (3-Gate Checkers) + 人工審批草稿區 (Human-in-the-Loop)** 確保零數據幻覺與零違規發佈。

---

## 系統架構概覽

1. **數據採集與市場風險溫度計 (`pipeline/collectors/` + `data/`)**
   - 使用 100% 免費公開來源（Yahoo Finance `yfinance` + FRED + ForexFactory 財經日曆）。
   - 計算 0–100 分 **每日市場風險溫度計**（波動率 25%、債市壓力 20%、信用風險 20%、避險資金流 15%、股市廣度/趨勢 20%），分為 `0–35 低風險進攻` / `36–65 中性震盪` / `66–100 高風險防禦`。
   - 匯出標準化 `data/market_snapshot.json`、`data/risk_indicator.json` 與 `data/history/`。
2. **多智能體內容管線與三重審核 (`pipeline/agents/` + `pipeline/checkers/`)**
   - **統一 LLM 介面 (`pipeline/agents/llm_client.py`)**：預設使用 **GitHub Models (`openai/gpt-4o-mini`)**，免費內建於 GitHub Actions（自動透過 `GITHUB_TOKEN` 認證，免額外申請 API Key、無香港地區限制）；亦支援透過 `LLM_PROVIDER=openai` 或 `LLM_PROVIDER=gemini` 切換其他供應商。
   - **Writer Agent**：嚴格只讀取已校驗的 JSON 數據，以香港繁體中文（融合阿豬、施傅、RainIsHere 風格）產出盤前速覽、每日 FB 貼文與每週 500–800 字深度文章（深度文章自動產出繁中 / 简中 / EN 三語版本）。
   - **Gate 1 — 數據精確性審核 (`data_checker.py`)**：純 Python + Regex 驗證草稿內所有價格、漲跌幅及風險分數與 JSON 100% 一致。
   - **Gate 2 — SFC 合規審核 (`compliance_checker.py`)**：硬性黑名單（攔截雲鋒/萬通/YF Life、目標價、買入價、止蝕、必賺等）+ 免責聲明逐字校驗 + 獨立 Gemini 合規審計。
   - **Gate 3 — 語氣與風格審核 (`style_checker.py`)**：檢查三家風格平衡、香港繁體書面語、拒絕標題黨與賣方 RM 口吻。
   - **自動重試與攔截**：任一關卡 `FAIL` 會將具體意見退回 Writer 重寫（最多 3 次）；3 次未過則自動移入 `drafts/rejected/` 並發送 Telegram 警告，絕不發佈。
3. **待審批草稿區與通知 (`drafts/` + `pipeline/notifiers/`)**
   - 全數通過三重審核的草稿會自動開啟 **GitHub Pull Request**（存放於 `drafts/pending/`）並發送 **Telegram Bot 通知**（附一鍵審批連結及可直接複製的 FB 貼文）。
   - **絕不自動直發 Facebook**。在手機 GitHub App 點擊 **Merge PR** 後，`publish-approved.yml` 會自動把核准文章搬移至 `content/` 並觸發 Vercel 重建網站。
4. **靜態網站 (`web/` — Astro + Tailwind CSS → Vercel)**
   - 零 JS 高速靜態輸出，包含首頁「市場風險溫度計」、盤前速覽橫幅、10 項跨資產數據表、深度文章專欄與關於頁。

---

## 快速部署指南（100% 雲端運行，電腦關機照常執行）

### 步驟 1：取得憑證（預設 GitHub Models 零額外 AI Key！）
1. **AI 模型引擎（預設：GitHub Models — 免額外 API Key）**：
   - 本專案預設 `LLM_PROVIDER=github_models`（模型 `openai/gpt-4o-mini`），在 GitHub Actions 內自動使用內建 `GITHUB_TOKEN`（已於 workflow 設定 `permissions: models: read`），**完全免費、免填額外 AI 金鑰、無香港地區封鎖問題**。
   - 如日後想切換其他模型，只需設定 `LLM_PROVIDER=openai`（配 `OPENAI_API_KEY`）或 `LLM_PROVIDER=gemini`（配 `GEMINI_API_KEY`）。
2. **Telegram Bot（接收草稿通知）**：
   - 在 Telegram 搜尋 `@BotFather`，輸入 `/newbot` 建立機械人並取得 `TELEGRAM_BOT_TOKEN`。
   - 將你的 Bot 加入頻道（例如 `@JCinvestTalks`）並設為管理員（允許發佈訊息）。
3. **FRED API Key（選填）**：如未設定，系統會自動切換至免金鑰的 FRED CSV (`fredgraph.csv`) 備援來源。

### 步驟 2：設定 GitHub Secrets & Variables
推送程式碼至你的 GitHub Repository 後，前往 **Settings → Secrets and variables → Actions**：
- **Repository Secrets**：
  - `TELEGRAM_BOT_TOKEN`：Telegram Bot Token
  - `TELEGRAM_CHAT_ID`：接收通知的頻道/Chat ID（例如 `@JCinvestTalks`）
  - `FRED_API_KEY`：（選填）FRED API 金鑰
  - `GEMINI_API_KEY`：（選填，僅在切換 `LLM_PROVIDER=gemini` 時需要）
- **Repository Variables**：
  - `SITE_URL`：你的 Vercel 網站網址（例如 `https://jc-invest-talks.vercel.app`）

### 步驟 3：連接 Vercel 部署靜態網站
1. 登入 [Vercel](https://vercel.com/) → **Add New Project** → 匯入此 GitHub Repo。
2. 專案根目錄已配置 `vercel.json`（自動執行 `cd web && npm run build` 並輸出 `web/dist`），**維持 Root Directory 為空（倉庫根目錄）即可**，點擊 **Deploy**。
3. 之後每次 GitHub Actions 更新 `data/*.json` 或你 Merge 草稿 PR，Vercel 都會在約 30 秒內自動重新部署。

---

## 本機開發與測試

```bash
# 1. 安裝 Python 依賴並執行單元測試
pip install -r pipeline/requirements.txt
pytest -v

# 2. 手動採集最新數據並執行 Stage A 校驗
python -m pipeline.collectors.run_collect --session intraday
python -m pipeline.checkers.data_checker --stage a

# 3. 本機預覽 Astro 靜態網站
cd web
npm install
npm run dev
```

---

## 雲端排程時間表（GitHub Actions）

| Workflow | 香港時間 (HKT) | UTC Cron | 功能 |
| :--- | :--- | :--- | :--- |
| `data-refresh.yml` | 週一至五 08:20 / 12:30 / 16:30 / 20:20 / 22:00；週六 05:30 | 多時段 | 自動更新市場數據與風險溫度計 JSON 並重建網站 |
| `premarket-hk.yml` | 週一至五 08:30 | `30 0 * * 1-5` | 產出港股盤前速覽 + 每日 FB 貼文草稿 → Draft PR + Telegram |
| `premarket-us.yml` | 週一至五 20:30（美夏令 T-60m / 冬令 T-120m） | `30 12 * * 1-5` | 產出美股盤前速覽草稿 → Draft PR + Telegram |
| `weekly-article.yml` | 週二、四、日 09:00 | `0 1 * * 2,4,0` | 產出 500–800 字深度宏觀專欄草稿 → Draft PR + Telegram |
| `publish-approved.yml` | PR Merge 時觸發 | `push` on `main` | 將已核准草稿從 `drafts/pending/` 移至 `content/` 並觸發網站部署 |
