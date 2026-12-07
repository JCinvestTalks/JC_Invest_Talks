"""Yahoo Finance market data collector for 10 cross-assets, overnight feeds, and risk pillar inputs."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

from pipeline.checkers.schemas import (
    CrossAssetItem,
    FormattedAssetValues,
    PreMarketFeedItem,
    PreMarketOvernight,
)


def load_tickers_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
    if config_path is None:
        config_path = Path(__file__).resolve().parents[1] / "config" / "tickers.yaml"
    with config_path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def format_number(value: float, precision: int = 2, unit: str = "") -> str:
    if precision == 4:
        base = f"{value:,.4f}"
    else:
        base = f"{value:,.{precision}f}"
    if unit == "%":
        return f"{base}%"
    return base


def format_pct(value: float) -> str:
    return f"{value:+.2f}%"


def _fetch_close_series(ticker: str, period: str = "1y") -> Tuple[List[str], List[float]]:
    """Fetch (dates, closes) from yfinance for a ticker, dropping NaNs."""
    import yfinance as yf  # lazy import so tests without yfinance still load helpers

    hist = yf.Ticker(ticker).history(period=period, auto_adjust=False)
    if hist is None or hist.empty or "Close" not in hist.columns:
        raise ValueError(f"Empty history for ticker {ticker}")

    dates: List[str] = []
    closes: List[float] = []
    for idx, val in hist["Close"].items():
        if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
            continue
        dates.append(idx.strftime("%Y-%m-%d"))
        closes.append(float(val))
    if len(closes) < 2:
        raise ValueError(f"Insufficient history ({len(closes)} rows) for {ticker}")
    return dates, closes


def _normalize_tnx(val: float, divide_by_10: bool) -> float:
    if divide_by_10 and val > 20.0:
        return val / 10.0
    return val


def collect_cross_assets(
    cfg: Dict[str, Any],
    fred_data: Optional[Dict[str, Any]] = None,
) -> Tuple[List[CrossAssetItem], Dict[str, Tuple[List[str], List[float]]]]:
    """Collect the 10 Cross-Asset items and return cached price series for risk calculation."""
    fred_data = fred_data or {}
    items: List[CrossAssetItem] = []
    series_cache: Dict[str, Tuple[List[str], List[float]]] = {}

    for spec in cfg["cross_asset"]:
        ticker = spec["ticker"]
        fallback = spec.get("fallback_ticker")
        divide_10 = bool(spec.get("tnx_divide_by_10", False))
        source = "yfinance"

        try:
            dates, closes = _fetch_close_series(ticker, period="1y")
        except Exception:
            if fallback:
                dates, closes = _fetch_close_series(fallback, period="1y")
                source = f"yfinance_fallback:{fallback}"
            else:
                raise

        closes = [_normalize_tnx(c, divide_10) for c in closes]
        series_cache[spec["id"]] = (dates, closes)

        latest = closes[-1]
        prev = closes[-2]
        week_idx = max(0, len(closes) - 6)
        week_ago = closes[week_idx]
        as_of_date = dates[-1]

        daily_chg_pct = round(((latest - prev) / prev) * 100.0, 2)
        weekly_chg_pct = round(((latest - week_ago) / week_ago) * 100.0, 2)

        daily_chg_bps: Optional[float] = None
        formatted_bps: Optional[str] = None
        if spec["asset_class"] == "bond_yield":
            daily_chg_bps = round((latest - prev) * 100.0, 1)
            formatted_bps = f"{daily_chg_bps:+.1f} bps"
            if "DGS10" in fred_data:
                source = "yfinance+FRED:DGS10"

        prec = int(spec.get("precision", 2))
        unit = spec.get("unit", "")
        item_name_zh = spec["name_zh"]
        item_name_en = spec["name_en"]
        if spec["id"] == "hstech" and source.startswith("yfinance_fallback:") and fallback:
            item_name_zh = f"恒生科技ETF代理 ({fallback})"
            item_name_en = f"Hang Seng Tech ETF Proxy ({fallback})"
            unit = "HKD"
        items.append(
            CrossAssetItem(
                id=spec["id"],
                name_zh=item_name_zh,
                name_en=item_name_en,
                ticker=ticker,
                source=source,
                asset_class=spec["asset_class"],
                as_of_date=as_of_date,
                latest_close=round(latest, prec),
                prev_close=round(prev, prec),
                week_ago_close=round(week_ago, prec),
                daily_chg_pct=daily_chg_pct,
                weekly_chg_pct=weekly_chg_pct,
                daily_chg_bps=daily_chg_bps,
                unit=unit,
                precision=prec,
                is_holiday_carry=False,
                formatted=FormattedAssetValues(
                    close=format_number(latest, prec, unit),
                    daily=format_pct(daily_chg_pct),
                    weekly=format_pct(weekly_chg_pct),
                    daily_bps=formatted_bps,
                ),
            )
        )

    return items, series_cache


def _build_premarket_item(spec: Dict[str, Any]) -> PreMarketFeedItem:
    ticker = spec["ticker"]
    fallback = spec.get("fallback_ticker")
    source = "yfinance"
    try:
        dates, closes = _fetch_close_series(ticker, period="1mo")
    except Exception:
        if fallback:
            dates, closes = _fetch_close_series(fallback, period="1mo")
            source = f"yfinance_fallback:{fallback}"
        else:
            raise
    latest, prev = closes[-1], closes[-2]
    daily_chg_pct = round(((latest - prev) / prev) * 100.0, 2)
    prec = int(spec.get("precision", 2))
    return PreMarketFeedItem(
        id=spec["id"],
        name_zh=spec["name_zh"],
        name_en=spec["name_en"],
        ticker=ticker,
        source=source,
        source_type=spec.get("source_type", "direct"),
        proxy_note=spec.get("proxy_note"),
        as_of_date=dates[-1],
        latest_close=round(latest, prec),
        daily_chg_pct=daily_chg_pct,
        formatted_close=format_number(latest, prec),
        formatted_daily=format_pct(daily_chg_pct),
    )


def collect_premarket_overnight(cfg: Dict[str, Any]) -> PreMarketOvernight:
    pm_cfg = cfg["premarket_overnight"]

    def _safe_list(specs: List[Dict[str, Any]]) -> List[PreMarketFeedItem]:
        out: List[PreMarketFeedItem] = []
        for s in specs:
            try:
                out.append(_build_premarket_item(s))
            except Exception:
                continue
        return out

    usd_cnh_item: Optional[PreMarketFeedItem] = None
    try:
        usd_cnh_item = _build_premarket_item(pm_cfg["usd_cnh"])
    except Exception:
        pass

    return PreMarketOvernight(
        us_indices=_safe_list(pm_cfg.get("us_indices", [])),
        us_futures=_safe_list(pm_cfg.get("us_futures", [])),
        china_adr=_safe_list(pm_cfg.get("china_adr", [])),
        hk_proxy=_safe_list(pm_cfg.get("hk_proxy", [])),
        usd_cnh=usd_cnh_item,
    )


def build_risk_pillar_inputs(
    series_cache: Dict[str, Tuple[List[str], List[float]]],
    fred_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Derive the exact normalized inputs required by risk_calculator.calculate_risk_indicator."""
    # 1. VIX
    vix_dates, vix_closes = series_cache["vix"]
    vix_level = vix_closes[-1]
    vix_5d = ((vix_closes[-1] - vix_closes[max(0, len(vix_closes) - 6)]) / vix_closes[max(0, len(vix_closes) - 6)]) * 100.0

    # 2. US 10Y & 10Y-2Y spread
    us10y_dates, us10y_closes = series_cache["us10y"]
    us10y_level = us10y_closes[-1]
    us10y_5d_bps = (us10y_closes[-1] - us10y_closes[max(0, len(us10y_closes) - 6)]) * 100.0
    if "T10Y2Y" in fred_data:
        spread_10y2y = float(fred_data["T10Y2Y"].value)
        bond_source = f"yfinance:^TNX+{fred_data['T10Y2Y'].source}"
    elif "DGS10" in fred_data and "DGS2" in fred_data:
        spread_10y2y = float(fred_data["DGS10"].value) - float(fred_data["DGS2"].value)
        bond_source = "yfinance:^TNX+FRED:DGS10-DGS2"
    else:
        spread_10y2y = 0.0
        bond_source = "yfinance:^TNX(spread_fallback_0)"

    # 3. Credit Risk: HYG / LQD ratio
    _, hyg_closes = _fetch_close_series("HYG", period="3mo")
    lqd_dates, lqd_closes = _fetch_close_series("LQD", period="3mo")
    min_len = min(len(hyg_closes), len(lqd_closes))
    ratios = [hyg_closes[-min_len + i] / lqd_closes[-min_len + i] for i in range(min_len)]
    ratio_now = ratios[-1]
    ratio_5d_ago = ratios[max(0, len(ratios) - 6)]
    ratio_20d_ago = ratios[max(0, len(ratios) - 21)]
    hyg_lqd_5d = ((ratio_now - ratio_5d_ago) / ratio_5d_ago) * 100.0
    hyg_lqd_20d = ((ratio_now - ratio_20d_ago) / ratio_20d_ago) * 100.0

    # 4. Safe-Haven: DXY & Gold 5D %
    _, dxy_closes = series_cache["dxy"]
    gold_dates, gold_closes = series_cache["gold"]
    dxy_5d = ((dxy_closes[-1] - dxy_closes[max(0, len(dxy_closes) - 6)]) / dxy_closes[max(0, len(dxy_closes) - 6)]) * 100.0
    gold_5d = ((gold_closes[-1] - gold_closes[max(0, len(gold_closes) - 6)]) / gold_closes[max(0, len(gold_closes) - 6)]) * 100.0

    # 5. Equity Trend: S&P 500 vs 50D & 200D MAs
    sp_dates, sp_closes = series_cache["sp500"]
    sp_now = sp_closes[-1]
    ma50 = sum(sp_closes[-50:]) / min(50, len(sp_closes))
    ma200 = sum(sp_closes[-200:]) / min(200, len(sp_closes))
    dev_ma50 = ((sp_now - ma50) / ma50) * 100.0
    dev_ma200 = ((sp_now - ma200) / ma200) * 100.0

    return {
        "vix_level": vix_level,
        "vix_5d_chg_pct": vix_5d,
        "vix_as_of_date": vix_dates[-1],
        "vix_source": "yfinance:^VIX",
        "us10y_yield_pct": us10y_level,
        "us10y_5d_chg_bps": us10y_5d_bps,
        "spread_10y2y_pct": spread_10y2y,
        "bond_as_of_date": us10y_dates[-1],
        "bond_source": bond_source,
        "hyg_lqd_ratio": ratio_now,
        "hyg_lqd_5d_chg_pct": hyg_lqd_5d,
        "hyg_lqd_20d_chg_pct": hyg_lqd_20d,
        "credit_as_of_date": lqd_dates[-1],
        "credit_source": "yfinance:HYG/LQD",
        "dxy_5d_chg_pct": dxy_5d,
        "gold_5d_chg_pct": gold_5d,
        "haven_as_of_date": gold_dates[-1],
        "haven_source": "yfinance:DX-Y.NYB+GC=F",
        "sp500_close": sp_now,
        "ma50": ma50,
        "ma200": ma200,
        "dev_vs_ma50_pct": dev_ma50,
        "dev_vs_ma200_pct": dev_ma200,
        "equity_as_of_date": sp_dates[-1],
        "equity_source": "yfinance:^GSPC",
    }
