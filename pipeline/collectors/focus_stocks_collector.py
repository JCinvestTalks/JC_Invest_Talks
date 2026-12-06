"""Free Yahoo Finance collector for 20 global core focus stocks across 5 sectors.

CLI: python -m pipeline.collectors.focus_stocks_collector [--out data/focus_stocks.json]
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


HKT = timezone(timedelta(hours=8))

FOCUS_STOCK_SPECS: List[Dict[str, str]] = [
    # 1. AI / 半導體 (4)
    {"symbol": "NVDA", "name_zh": "輝達 (NVIDIA)", "name_en": "NVIDIA", "sector_zh": "AI / 半導體", "currency": "USD"},
    {"symbol": "TSM", "name_zh": "台積電 (ADR)", "name_en": "TSMC (ADR)", "sector_zh": "AI / 半導體", "currency": "USD"},
    {"symbol": "AVGO", "name_zh": "博通 (Broadcom)", "name_en": "Broadcom", "sector_zh": "AI / 半導體", "currency": "USD"},
    {"symbol": "AMD", "name_zh": "超微半導體 (AMD)", "name_en": "AMD", "sector_zh": "AI / 半導體", "currency": "USD"},
    # 2. 大型科技 (5)
    {"symbol": "AAPL", "name_zh": "蘋果 (Apple)", "name_en": "Apple", "sector_zh": "大型科技", "currency": "USD"},
    {"symbol": "MSFT", "name_zh": "微軟 (Microsoft)", "name_en": "Microsoft", "sector_zh": "大型科技", "currency": "USD"},
    {"symbol": "GOOGL", "name_zh": "Alphabet (Google)", "name_en": "Alphabet", "sector_zh": "大型科技", "currency": "USD"},
    {"symbol": "AMZN", "name_zh": "亞馬遜 (Amazon)", "name_en": "Amazon", "sector_zh": "大型科技", "currency": "USD"},
    {"symbol": "META", "name_zh": "Meta Platforms", "name_en": "Meta Platforms", "sector_zh": "大型科技", "currency": "USD"},
    # 3. 中概 / 港股核心 (5)
    {"symbol": "0700.HK", "name_zh": "騰訊控股", "name_en": "Tencent Holdings", "sector_zh": "中概 / 港股核心", "currency": "HKD"},
    {"symbol": "9988.HK", "name_zh": "阿里巴巴-W", "name_en": "Alibaba Group", "sector_zh": "中概 / 港股核心", "currency": "HKD"},
    {"symbol": "3690.HK", "name_zh": "美團-W", "name_en": "Meituan", "sector_zh": "中概 / 港股核心", "currency": "HKD"},
    {"symbol": "1810.HK", "name_zh": "小米集團-W", "name_en": "Xiaomi Corp", "sector_zh": "中概 / 港股核心", "currency": "HKD"},
    {"symbol": "1211.HK", "name_zh": "比亞迪股份", "name_en": "BYD Company", "sector_zh": "中概 / 港股核心", "currency": "HKD"},
    # 4. 新能源 / 汽車與能源 (2)
    {"symbol": "TSLA", "name_zh": "特斯拉 (Tesla)", "name_en": "Tesla", "sector_zh": "新能源 / 汽車與能源", "currency": "USD"},
    {"symbol": "XOM", "name_zh": "埃克森美孚 (ExxonMobil)", "name_en": "ExxonMobil", "sector_zh": "新能源 / 汽車與能源", "currency": "USD"},
    # 5. 金融 / 醫療 / 消費龍頭 (4)
    {"symbol": "JPM", "name_zh": "摩根大通 (JPMorgan)", "name_en": "JPMorgan Chase", "sector_zh": "金融 / 醫療 / 消費龍頭", "currency": "USD"},
    {"symbol": "BRK-B", "name_zh": "巴郡 (Berkshire B)", "name_en": "Berkshire Hathaway B", "sector_zh": "金融 / 醫療 / 消費龍頭", "currency": "USD"},
    {"symbol": "LLY", "name_zh": "禮來 (Eli Lilly)", "name_en": "Eli Lilly", "sector_zh": "金融 / 醫療 / 消費龍頭", "currency": "USD"},
    {"symbol": "WMT", "name_zh": "沃爾瑪 (Walmart)", "name_en": "Walmart", "sector_zh": "金融 / 醫療 / 消費龍頭", "currency": "USD"},
]


def _extract_ticker_news(ticker_obj: Any, limit: int = 2) -> List[Dict[str, str]]:
    """Gracefully extract up to `limit` recent news headlines from yfinance Ticker.news."""
    headlines: List[Dict[str, str]] = []
    try:
        raw_news = getattr(ticker_obj, "news", None) or []
        for item in raw_news:
            if not isinstance(item, dict):
                continue
            # Support both yfinance legacy flat dict and v0.2.50+ nested content dict
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = str(content.get("title") or item.get("title") or "").strip()
            if not title:
                continue
            provider = content.get("provider")
            if isinstance(provider, dict):
                publisher = str(provider.get("displayName") or "").strip()
            else:
                publisher = str(item.get("publisher") or content.get("publisher") or "").strip()
            headlines.append({"title": title, "publisher": publisher or "Yahoo Finance"})
            if len(headlines) >= limit:
                break
    except Exception:
        return []
    return headlines


def collect_focus_stocks() -> Dict[str, Any]:
    """Fetch latest close, daily change, volume, and headlines for all 20 focus stocks."""
    import yfinance as yf  # lazy import so tests without yfinance still load module

    now_utc = datetime.now(timezone.utc)
    now_hkt = now_utc.astimezone(HKT)
    stocks_out: List[Dict[str, Any]] = []

    for spec in FOCUS_STOCK_SPECS:
        sym = spec["symbol"]
        try:
            tkr = yf.Ticker(sym)
            hist = tkr.history(period="10d", auto_adjust=False)
            if hist is None or hist.empty or "Close" not in hist.columns:
                continue

            valid_rows: List[tuple[str, float, int]] = []
            for idx, row in hist.iterrows():
                close_val = row.get("Close")
                if close_val is None or not math.isfinite(float(close_val)):
                    continue
                vol_raw = row.get("Volume", 0)
                vol_int = int(vol_raw) if (vol_raw is not None and math.isfinite(float(vol_raw))) else 0
                valid_rows.append((idx.strftime("%Y-%m-%d"), float(close_val), vol_int))

            if len(valid_rows) < 2:
                continue

            as_of_date, latest_close, volume = valid_rows[-1]
            _, prev_close, _ = valid_rows[-2]
            daily_chg_abs = round(latest_close - prev_close, 2)
            daily_chg_pct = round(((latest_close - prev_close) / prev_close) * 100.0, 2) if prev_close else 0.0

            stocks_out.append(
                {
                    "symbol": sym,
                    "name_zh": spec["name_zh"],
                    "name_en": spec["name_en"],
                    "sector_zh": spec["sector_zh"],
                    "currency": spec["currency"],
                    "latest_close": round(latest_close, 2),
                    "prev_close": round(prev_close, 2),
                    "daily_chg_pct": daily_chg_pct,
                    "daily_chg_abs": daily_chg_abs,
                    "volume": volume,
                    "as_of_date": as_of_date,
                    "formatted": {
                        "close": f"{latest_close:,.2f}",
                        "daily_pct": f"{daily_chg_pct:+.2f}%",
                        "daily_abs": f"{daily_chg_abs:+.2f}",
                    },
                    "news": _extract_ticker_news(tkr, limit=2),
                }
            )
        except Exception:
            continue

    overall_as_of = max((s["as_of_date"] for s in stocks_out), default=now_hkt.strftime("%Y-%m-%d"))
    return {
        "schema_version": "1.0",
        "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_at_hkt": now_hkt.isoformat(timespec="seconds"),
        "as_of_date": overall_as_of,
        "stock_count": len(stocks_out),
        "stocks": stocks_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect 20 global focus stocks via yfinance.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "focus_stocks.json",
    )
    args = parser.parse_args()

    payload = collect_focus_stocks()
    if payload["stock_count"] == 0:
        raise RuntimeError("Failed to collect any focus stocks from yfinance.")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Collected {payload['stock_count']} focus stocks -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
