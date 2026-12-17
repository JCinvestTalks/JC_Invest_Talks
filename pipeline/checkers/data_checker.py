"""Two-stage deterministic Data Accuracy Checker (no LLM).

Stage A: Validates JSON market data freshness, holiday handling, NaN/Inf/bounds,
         anomaly spikes, and Risk Indicator mathematical consistency.
Stage B: Regex-extracts every price, index, percentage, bps, and Risk Indicator
         score/zone from Markdown/FB drafts and enforces 100% exact-match
         against data/market_snapshot.json and data/risk_indicator.json.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
import yaml

from pipeline.checkers.schemas import CheckerResult, MarketSnapshot, RiskIndicator
from pipeline.collectors.risk_calculator import map_score_to_zone


# ---------------------------------------------------------------------------
# Stage A: Pre-Writer Data Quality & Integrity Gate
# ---------------------------------------------------------------------------

def _load_ticker_guardrails(config_path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    if config_path is None:
        config_path = Path(__file__).resolve().parents[1] / "config" / "tickers.yaml"
    if not config_path.exists():
        return {}
    with config_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return {item["id"]: item for item in raw.get("cross_asset", [])}


def _business_days_between(start_dt: date, end_dt: date) -> int:
    if start_dt >= end_dt:
        return 0
    days = 0
    cur = start_dt
    while cur < end_dt:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            days += 1
    return days


def validate_stage_a(
    snapshot: MarketSnapshot,
    risk: RiskIndicator,
    *,
    reference_date: Optional[date] = None,
    max_stale_business_days: int = 3,
    config_path: Optional[Path] = None,
) -> CheckerResult:
    """Validate market_snapshot.json & risk_indicator.json before Writer runs."""
    errors: List[str] = []
    warnings: List[str] = []
    guardrails = _load_ticker_guardrails(config_path)

    if reference_date is None:
        try:
            reference_date = datetime.fromisoformat(snapshot.generated_at_hkt).date()
        except ValueError:
            reference_date = date.today()

    # 1. Cross-asset checks (10 assets)
    seen_ids: Set[str] = set()
    for item in snapshot.cross_asset:
        seen_ids.add(item.id)
        numeric_fields = [
            ("latest_close", item.latest_close),
            ("prev_close", item.prev_close),
            ("week_ago_close", item.week_ago_close),
            ("daily_chg_pct", item.daily_chg_pct),
            ("weekly_chg_pct", item.weekly_chg_pct),
        ]
        if item.daily_chg_bps is not None:
            numeric_fields.append(("daily_chg_bps", item.daily_chg_bps))

        for fname, val in numeric_fields:
            if val is None or not math.isfinite(float(val)):
                errors.append(f"[{item.id}] non-finite or null value for {fname}: {val}")

        if item.latest_close <= 0:
            errors.append(f"[{item.id}] latest_close must be > 0, got {item.latest_close}")

        # Freshness & holiday handling
        try:
            as_of = date.fromisoformat(item.as_of_date)
            if as_of > reference_date + timedelta(days=1):
                errors.append(f"[{item.id}] as_of_date {item.as_of_date} is in the future vs {reference_date}")
            else:
                lag_bdays = _business_days_between(as_of, reference_date)
                allowed_lag = max_stale_business_days + (1 if item.is_holiday_carry else 0)
                if lag_bdays > allowed_lag:
                    errors.append(
                        f"[{item.id}] stale data: as_of_date={item.as_of_date} "
                        f"({lag_bdays} business days behind {reference_date})"
                    )
        except ValueError:
            errors.append(f"[{item.id}] invalid as_of_date format: {item.as_of_date}")

        # Guardrails / anomaly spike detection
        rule = guardrails.get(item.id, {})
        if "min_value" in rule and item.latest_close < float(rule["min_value"]):
            errors.append(
                f"[{item.id}] latest_close {item.latest_close} below min bound {rule['min_value']}"
            )
        if "max_value" in rule and item.latest_close > float(rule["max_value"]):
            errors.append(
                f"[{item.id}] latest_close {item.latest_close} above max bound {rule['max_value']}"
            )
        if "max_abs_daily_chg_pct" in rule and abs(item.daily_chg_pct) > float(rule["max_abs_daily_chg_pct"]):
            errors.append(
                f"[{item.id}] anomaly spike: daily_chg_pct={item.daily_chg_pct}% "
                f"exceeds ±{rule['max_abs_daily_chg_pct']}%"
            )
        if (
            item.daily_chg_bps is not None
            and "max_abs_daily_chg_bps" in rule
            and abs(item.daily_chg_bps) > float(rule["max_abs_daily_chg_bps"])
        ):
            errors.append(
                f"[{item.id}] anomaly spike: daily_chg_bps={item.daily_chg_bps} bps "
                f"exceeds ±{rule['max_abs_daily_chg_bps']} bps"
            )

    expected_ids = (
        set(guardrails.keys())
        if guardrails
        else {
            "sp500", "dow", "nasdaq", "hsi", "hstech", "shanghai", "shenzhen",
            "us10y", "dxy", "usdcnh", "gold", "wti_oil", "btc", "vix",
        }
    )
    missing = expected_ids - seen_ids
    if missing:
        errors.append(f"Missing required cross_asset IDs: {sorted(missing)}")

    # 2. Risk Indicator mathematical re-computation audit
    weight_sum = sum(p.weight for p in risk.pillars)
    if abs(weight_sum - 1.0) > 1e-4:
        errors.append(f"Risk pillar weights sum to {weight_sum:.4f}, expected 1.0")

    recomputed_raw = round(sum(p.sub_score * p.weight for p in risk.pillars), 2)
    if abs(recomputed_raw - risk.composite_score_raw) > 0.05:
        errors.append(
            f"Risk composite_score_raw mismatch: JSON={risk.composite_score_raw}, "
            f"recomputed={recomputed_raw}"
        )
    recomputed_int = int(round(recomputed_raw))
    if recomputed_int != risk.composite_score:
        errors.append(
            f"Risk composite_score mismatch: JSON={risk.composite_score}, recomputed={recomputed_int}"
        )

    expected_zone = map_score_to_zone(risk.composite_score)
    if risk.zone != expected_zone["zone"] or risk.zone_label_zh != expected_zone["label_zh"]:
        errors.append(
            f"Risk zone mismatch for score {risk.composite_score}: "
            f"got {risk.zone}/{risk.zone_label_zh}, expected {expected_zone['zone']}/{expected_zone['label_zh']}"
        )

    for p in risk.pillars:
        if not math.isfinite(p.sub_score) or not (0.0 <= p.sub_score <= 100.0):
            errors.append(f"Pillar [{p.id}] invalid sub_score: {p.sub_score}")

    status = "PASS" if not errors else "FAIL"
    feedback = "" if not errors else "Stage A data validation failed: " + "; ".join(errors)
    return CheckerResult(
        checker_name="data_accuracy_stage_a",
        status=status,
        errors=errors,
        warnings=warnings,
        feedback_for_writer=feedback,
        details={"checked_assets": len(snapshot.cross_asset), "recomputed_score": recomputed_int},
    )


# ---------------------------------------------------------------------------
# Stage B: Post-Writer Draft Regex Exact-Match Verification
# ---------------------------------------------------------------------------

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_URL_RE = re.compile(r"https?://\S+")
_HASHTAG_RE = re.compile(r"(?<!\S)#[^\s#]+")
_MD_LINK_TARGET_RE = re.compile(r"\]\([^)]+\)")
_DATE_OR_TIME_RE = re.compile(
    r"\b\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?\b|\b\d{1,2}月\d{1,2}日\b|\b\d{1,2}:\d{2}\b"
)
_ZONE_RANGE_RE = re.compile(r"\b(?:0\s*[-–—~]\s*35|36\s*[-–—~]\s*65|66\s*[-–—~]\s*100)\b")

_PCT_RE = re.compile(r"(?P<sign>[+-]?)(?P<num>\d+(?:\.\d+)?)%")
_BPS_RE = re.compile(r"(?P<sign>[+-]?)(?P<num>\d+(?:\.\d+)?)\s*(?:bps|基點|點子)", re.IGNORECASE)
_RISK_SCORE_RE = re.compile(
    r"(?:風險(?:指數|溫度計|指標|評分)|Risk\s*(?:Indicator|Score))[^。\n]{0,20}?(?<![.\d])(?P<score>\d{1,3})\s*(?:分|/\s*100)",
    re.IGNORECASE,
)
_PRICE_OR_DECIMAL_RE = re.compile(
    r"(?<![A-Za-z0-9_./+-])(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+)(?![%A-Za-z0-9_])"
)

_NEG_CUES_CJK = (
    "跌", "下跌", "跌幅", "累跌", "收跌", "回落", "挫", "下挫", "下滑",
    "收窄", "低於", "偏弱", "走低", "倒掛", "降", "貶", "負", "減", "調整",
)
_NEG_CUES_EN = (
    "down", "fell", "drop", "dropped", "decline", "declined",
    "slip", "slipped", "lower", "below", "negative", "loss", "lost",
)
_POS_CUES_CJK = ("升", "上升", "漲", "上漲", "反彈", "走高", "高於", "擴闊", "走強")
_POS_CUES_EN = ("up", "rose", "gain", "gained", "rally", "higher", "above", "positive")
_PREV_CUES = ("昨日", "前值", "上日", "前一日", "較前", "過去", "早前", "週初", "上週", "從", "自", "由", "曾")


def _infer_directional_sign(near_text: str) -> Optional[int]:
    """Return -1 or +1 based on the closest CJK/English directional cue in the same clause."""
    clause = re.split(r"[，,。；;！!？?\n|]", near_text)[-1]
    clause_lower = clause.lower()
    best_neg = -1
    best_pos = -1

    for cue in _NEG_CUES_CJK:
        idx = clause.rfind(cue)
        if idx > best_neg:
            best_neg = idx
    for cue in _NEG_CUES_EN:
        for m in re.finditer(rf"\b{re.escape(cue)}\b", clause_lower):
            if m.start() > best_neg:
                best_neg = m.start()

    for cue in _POS_CUES_CJK:
        idx = clause.rfind(cue)
        if idx > best_pos:
            best_pos = idx
    for cue in _POS_CUES_EN:
        for m in re.finditer(rf"\b{re.escape(cue)}\b", clause_lower):
            if m.start() > best_pos:
                best_pos = m.start()

    if best_neg == -1 and best_pos == -1:
        return None
    return -1 if best_neg >= best_pos else 1

_PILLAR_ASSET_BINDINGS: Dict[str, Tuple[str, ...]] = {
    "volatility": ("vix",),
    "bond_stress": ("us10y",),
    "safe_haven": ("dxy", "gold"),
    "equity_trend": ("sp500",),
}

_FUTURES_PARENT_BINDINGS: Dict[str, str] = {
    "es_f": "sp500",
    "es_fut": "sp500",
    "ES=F": "sp500",
    "nq_f": "nasdaq",
    "nq_fut": "nasdaq",
    "NQ=F": "nasdaq",
    "ym_f": "dow",
    "ym_fut": "dow",
    "YM=F": "dow",
}

_LOCALIZED_ZONE_LABELS: Dict[str, Set[str]] = {
    "GREEN": {"波動偏低（低壓力區間）", "波动偏低（低压力区间）", "Low Volatility (Low-Stress Regime)", "低風險進攻"},
    "YELLOW": {"中性震盪（訊號分化區間）", "中性震荡（信号分化区间）", "Neutral (Divergent Signals)", "中性震盪"},
    "RED": {"波動偏高（高壓力警戒區）", "波动偏高（高压力警戒区）", "Elevated Volatility (High-Stress Zone)", "高風險防禦"},
}


def _load_risk_history(
    history_path: Optional[Path] = None,
    max_entries: int = 14,
) -> List[Dict[str, Any]]:
    """Load the latest N entries from data/history/risk_indicator_history.json if present."""
    if history_path is None:
        history_path = Path(__file__).resolve().parents[2] / "data" / "history" / "risk_indicator_history.json"
    if not history_path.exists():
        return []
    try:
        raw = json.loads(history_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [entry for entry in raw[-max_entries:] if isinstance(entry, dict)]
    except Exception:
        return []
    return []


def _load_focus_stocks(focus_stocks_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load stock records from data/focus_stocks.json if present."""
    if focus_stocks_path is None:
        focus_stocks_path = Path(__file__).resolve().parents[2] / "data" / "focus_stocks.json"
    if not focus_stocks_path.exists():
        return []
    try:
        raw = json.loads(focus_stocks_path.read_text(encoding="utf-8"))
        stocks = raw.get("stocks", []) if isinstance(raw, dict) else []
        if isinstance(stocks, list):
            return [s for s in stocks if isinstance(s, dict)]
    except Exception:
        return []
    return []

# Non-market numbers allowed in narrative text (e.g. "20年", "50天線", "200天線", "S&P 500")
_ALLOWLIST_CONTEXT_RE = re.compile(
    r"(?:(?:50|200)\s*(?:天線|日線|日均線|天均線|DMA|MA)|"
    r"(?:10|2)\s*(?:年期|年債|年美債|Y)|"
    r"(?:5|20)\s*(?:日|天|年)|"
    r"20\s*(?:餘?年|多年)|"
    r"(?:標普|S&P)\s*500|"
    r"(?:納指|納斯達克)\s*100|"
    r"(?:48|24)\s*小時|"
    r"\d+\s*(?:大|個|項|篇|次|倍|點建議|個重點|大板塊))",
    re.IGNORECASE,
)


def _norm_num(val: float, max_decimals: int = 4) -> float:
    return round(float(val), max_decimals)


def _build_ground_truth(
    snapshot: MarketSnapshot,
    risk: RiskIndicator,
    config_path: Optional[Path] = None,
    risk_history: Optional[List[Dict[str, Any]]] = None,
    history_path: Optional[Path] = None,
    focus_stocks: Optional[List[Dict[str, Any]]] = None,
    focus_stocks_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build exact-match numeric pools and alias-to-asset bindings from JSON ground truth."""
    allowed_pcts_signed: Set[float] = set()
    allowed_pcts_unsigned: Set[float] = set()  # For yields/rates like 5.09% or calendar %
    allowed_bps_signed: Set[float] = set()
    allowed_prices: Set[float] = set()
    allowed_history_scores: Set[int] = set()
    asset_pools: Dict[str, Dict[str, Set[float]]] = {}

    guardrails = _load_ticker_guardrails(config_path)
    alias_to_asset: List[Tuple[str, str]] = []

    def _add_asset_val(asset_id: str, bucket: str, val: float) -> None:
        asset_pools.setdefault(asset_id, {"pct": set(), "bps": set(), "price": set()})
        asset_pools[asset_id][bucket].add(_norm_num(val))

    for item in snapshot.cross_asset:
        for alias in guardrails.get(item.id, {}).get("aliases", [item.name_zh, item.name_en]):
            alias_to_asset.append((alias, item.id))

        for p in (item.latest_close, item.prev_close, item.week_ago_close):
            allowed_prices.add(_norm_num(p))
            _add_asset_val(item.id, "price", p)
            if item.unit == "%":
                allowed_pcts_unsigned.add(_norm_num(p))
                allowed_pcts_signed.add(_norm_num(p))
                _add_asset_val(item.id, "pct", p)

        for pct in (item.daily_chg_pct, item.weekly_chg_pct):
            allowed_pcts_signed.add(_norm_num(pct))
            _add_asset_val(item.id, "pct", pct)

        if item.daily_chg_bps is not None:
            allowed_bps_signed.add(_norm_num(item.daily_chg_bps))
            _add_asset_val(item.id, "bps", item.daily_chg_bps)

    # Pre-market overnight feeds
    pm = snapshot.premarket_overnight
    pm_items = list(pm.us_indices) + list(pm.us_futures) + list(pm.china_adr) + list(pm.hk_proxy)
    if pm.usd_cnh is not None:
        pm_items.append(pm.usd_cnh)
    for f in pm_items:
        allowed_prices.add(_norm_num(f.latest_close))
        allowed_pcts_signed.add(_norm_num(f.daily_chg_pct))
        _add_asset_val(f.id, "price", f.latest_close)
        _add_asset_val(f.id, "pct", f.daily_chg_pct)
        alias_to_asset.append((f.name_zh, f.id))
        alias_to_asset.append((f.ticker, f.id))
        parent_id = _FUTURES_PARENT_BINDINGS.get(f.id) or _FUTURES_PARENT_BINDINGS.get(f.ticker)
        if parent_id:
            _add_asset_val(parent_id, "price", f.latest_close)
            _add_asset_val(parent_id, "pct", f.daily_chg_pct)

    # Economic calendar percentage/numeric values (forecast/previous/actual)
    for ev in list(snapshot.economic_calendar.next_48h) + list(snapshot.economic_calendar.this_week_key):
        for raw_field in (ev.forecast, ev.previous, ev.actual):
            if not raw_field:
                continue
            for m in _PCT_RE.finditer(raw_field):
                val = float(m.group("sign") + m.group("num"))
                allowed_pcts_unsigned.add(_norm_num(val))
                allowed_pcts_signed.add(_norm_num(val))
            for m in _PRICE_OR_DECIMAL_RE.finditer(raw_field):
                allowed_prices.add(_norm_num(float(m.group("num").replace(",", ""))))

    # Risk indicator scores & pillar metrics
    allowed_prices.add(_norm_num(risk.composite_score))
    allowed_prices.add(_norm_num(risk.composite_score_raw))
    if risk.prev_score is not None:
        allowed_prices.add(_norm_num(risk.prev_score))
    if risk.score_delta_1d is not None:
        allowed_prices.add(_norm_num(abs(risk.score_delta_1d)))

    for p in risk.pillars:
        allowed_prices.add(_norm_num(p.sub_score))
        allowed_prices.add(_norm_num(p.weighted_contribution))
        allowed_pcts_unsigned.add(_norm_num(p.weight * 100.0))
        for bound_asset in _PILLAR_ASSET_BINDINGS.get(p.id, ()):
            _add_asset_val(bound_asset, "price", p.sub_score)
            _add_asset_val(bound_asset, "price", p.weighted_contribution)
        for k, v in p.metrics.items():
            if not isinstance(v, (int, float)):
                continue
            fv = _norm_num(float(v))
            if k.endswith("_pct"):
                allowed_pcts_signed.add(fv)
                if "spread" in k or "yield" in k:
                    allowed_pcts_unsigned.add(fv)
            elif k.endswith("_bps"):
                allowed_bps_signed.add(fv)
            else:
                allowed_prices.add(fv)
            # Bind key pillar metrics back to their parent assets
            if "vix" in k:
                _add_asset_val("vix", "pct" if k.endswith("_pct") else "price", fv)
            elif "us10y" in k or "spread" in k:
                bucket = "bps" if k.endswith("_bps") else "pct"
                _add_asset_val("us10y", bucket, fv)
            elif "sp500" in k or "ma50" in k or "ma200" in k:
                bucket = "pct" if k.endswith("_pct") else "price"
                _add_asset_val("sp500", bucket, fv)
            elif "dxy" in k:
                _add_asset_val("dxy", "pct", fv)
            elif "gold" in k:
                _add_asset_val("gold", "pct", fv)

    # Risk indicator rolling history (last 14 entries from data/history/risk_indicator_history.json)
    history_entries = _load_risk_history(history_path=history_path, max_entries=14) if risk_history is None else risk_history[-14:]
    for entry in history_entries:
        if not isinstance(entry, dict):
            continue
        comp = entry.get("composite_score")
        if isinstance(comp, (int, float)):
            allowed_prices.add(_norm_num(float(comp)))
            allowed_history_scores.add(int(round(float(comp))))
        pillar_scores = entry.get("pillar_scores")
        if isinstance(pillar_scores, dict):
            for pid, pval in pillar_scores.items():
                if isinstance(pval, (int, float)):
                    fv = _norm_num(float(pval))
                    allowed_prices.add(fv)
                    for bound_asset in _PILLAR_ASSET_BINDINGS.get(str(pid), ()):
                        _add_asset_val(bound_asset, "price", fv)

    # Focus 20 stocks ground truth (data/focus_stocks.json) for daily_focus_stocks posts
    stock_entries = _load_focus_stocks(focus_stocks_path=focus_stocks_path) if focus_stocks is None else focus_stocks
    for st in stock_entries:
        if not isinstance(st, dict):
            continue
        for key in ("latest_close", "prev_close", "daily_chg_abs"):
            val = st.get(key)
            if isinstance(val, (int, float)):
                allowed_prices.add(_norm_num(float(val)))
                allowed_prices.add(_norm_num(abs(float(val))))
        pct_val = st.get("daily_chg_pct")
        if isinstance(pct_val, (int, float)):
            allowed_pcts_signed.add(_norm_num(float(pct_val)))

    # Sort aliases longest-first for reliable matching
    alias_to_asset.sort(key=lambda pair: len(pair[0]), reverse=True)

    return {
        "pct_signed": allowed_pcts_signed,
        "pct_unsigned": allowed_pcts_unsigned,
        "bps_signed": allowed_bps_signed,
        "prices": allowed_prices,
        "history_scores": allowed_history_scores,
        "asset_pools": asset_pools,
        "aliases": alias_to_asset,
    }


def _infer_entity(prefix_text: str, aliases: List[Tuple[str, str]]) -> Optional[str]:
    """Find the closest asset entity mentioned in the same clause immediately before a number."""
    # Look only after the last sentence/clause delimiter (preserving dots inside tickers like 0700.HK)
    clause = re.split(
        r"(?:\.(?=\s|$)|[，,。；;：:、！!？?（）()—–\n|]|--|(?:惟|但|而|不過|三大指數|整體)|\b(?:while|whereas|and|as|amid|versus|vs\.?|with)\b)",
        prefix_text,
        flags=re.IGNORECASE,
    )[-1]
    best_pos = -1
    best_asset: Optional[str] = None
    for alias, asset_id in aliases:
        idx = clause.rfind(alias)
        if idx > best_pos:
            best_pos = idx
            best_asset = asset_id
    return best_asset


def validate_stage_b(
    draft_text: str,
    snapshot: MarketSnapshot,
    risk: RiskIndicator,
    *,
    config_path: Optional[Path] = None,
    risk_history: Optional[List[Dict[str, Any]]] = None,
    history_path: Optional[Path] = None,
    focus_stocks: Optional[List[Dict[str, Any]]] = None,
    focus_stocks_path: Optional[Path] = None,
) -> CheckerResult:
    """Regex-verify every market number, %, bps, and Risk Indicator score/zone in draft_text."""
    errors: List[str] = []
    warnings: List[str] = []
    gt = _build_ground_truth(
        snapshot,
        risk,
        config_path=config_path,
        risk_history=risk_history,
        history_path=history_path,
        focus_stocks=focus_stocks,
        focus_stocks_path=focus_stocks_path,
    )

    body = draft_text
    fm_match = _FRONTMATTER_RE.match(draft_text)
    if fm_match:
        fm_raw = fm_match.group(1)
        try:
            fm_data = yaml.safe_load(fm_raw) or {}
            if isinstance(fm_data, dict):
                for score_key in ("risk_score", "riskScore", "riskScoreAtPublish"):
                    if score_key in fm_data and fm_data[score_key] is not None:
                        fm_score = int(fm_data[score_key])
                        if fm_score != risk.composite_score:
                            errors.append(
                                f"[frontmatter] {score_key}={fm_score} does not match JSON composite_score={risk.composite_score}"
                            )
                for zone_key in ("riskZone", "riskZoneAtPublish"):
                    if zone_key in fm_data and fm_data[zone_key] is not None:
                        if str(fm_data[zone_key]).strip() != risk.zone:
                            errors.append(
                                f"[frontmatter] {zone_key}={fm_data[zone_key]} does not match JSON zone={risk.zone}"
                            )
                if "riskZoneLabelZh" in fm_data and fm_data["riskZoneLabelZh"] is not None:
                    label_val = str(fm_data["riskZoneLabelZh"]).strip()
                    valid_labels = _LOCALIZED_ZONE_LABELS.get(risk.zone, set()) | {risk.zone_label_zh}
                    if label_val not in valid_labels:
                        errors.append(
                            f"[frontmatter] riskZoneLabelZh={fm_data['riskZoneLabelZh']} "
                            f"does not match JSON zone={risk.zone} ({risk.zone_label_zh})"
                        )
        except Exception:
            pass
        body = draft_text[fm_match.end():]

    # Sanitize URLs, markdown link targets, dates/times, and zone-range explanations
    lines = body.splitlines()
    checked_tokens = 0

    for line_no, raw_line in enumerate(lines, start=1):
        excerpt = raw_line.strip()[:80]
        line = _URL_RE.sub(" ", raw_line)
        line = _HASHTAG_RE.sub(" ", line)
        line = _MD_LINK_TARGET_RE.sub("]()", line)
        line = _DATE_OR_TIME_RE.sub(" ", line)
        line = _ZONE_RANGE_RE.sub(" ", line)
        line = _ALLOWLIST_CONTEXT_RE.sub(" ", line)

        # 1. Risk Indicator Score check
        for m in _RISK_SCORE_RE.finditer(line):
            checked_tokens += 1
            score_val = int(m.group("score"))
            ctx_before = line[max(0, m.start() - 12):m.start("score")]
            allowed_scores = {risk.composite_score}
            if any(c in ctx_before for c in _PREV_CUES):
                if risk.prev_score is not None:
                    allowed_scores.add(risk.prev_score)
                allowed_scores.update(gt.get("history_scores", set()))
            if score_val not in allowed_scores:
                errors.append(
                    f"Line {line_no}: Risk score '{m.group(0)}' does not match JSON "
                    f"composite_score={risk.composite_score} | excerpt: '{excerpt}'"
                )

        # 2. Percentages check (sign-aware + entity-bound)
        for m in _PCT_RE.finditer(line):
            checked_tokens += 1
            sign = m.group("sign")
            mag = _norm_num(float(m.group("num")))
            prefix = line[max(0, m.start() - 30):m.start()]
            near = line[max(0, m.start() - 18):m.start()]

            if sign == "+":
                val = mag
                valid = val in gt["pct_signed"]
            elif sign == "-":
                val = -mag
                valid = val in gt["pct_signed"]
            else:
                # Infer sign from CJK/English directional cue within 18 chars in the same clause
                dir_sign = _infer_directional_sign(near)
                if dir_sign == -1:
                    val = -mag
                    valid = val in gt["pct_signed"]
                elif dir_sign == 1:
                    val = mag
                    valid = val in gt["pct_signed"]
                else:
                    if (mag in gt["pct_unsigned"]) or (mag in gt["pct_signed"]):
                        val = mag
                        valid = True
                    elif -mag in gt["pct_signed"]:
                        val = -mag
                        valid = True
                    else:
                        val = mag
                        valid = False

            if not valid:
                errors.append(
                    f"Line {line_no}: Percentage '{m.group(0)}' not found in JSON ground truth | excerpt: '{excerpt}'"
                )
                continue

            # Entity binding check if an asset alias is explicitly named in the same clause
            entity = _infer_entity(prefix, gt["aliases"])
            if entity and entity in gt["asset_pools"]:
                pool_pct = gt["asset_pools"][entity]["pct"]
                if pool_pct and (val not in pool_pct) and (sign != "" or (mag not in pool_pct and -mag not in pool_pct)):
                    errors.append(
                        f"Line {line_no}: Percentage '{m.group(0)}' does not match asset '{entity}' "
                        f"expected values {sorted(pool_pct)} | excerpt: '{excerpt}'"
                    )

        # 3. Basis points check
        for m in _BPS_RE.finditer(line):
            checked_tokens += 1
            sign = m.group("sign")
            mag = _norm_num(float(m.group("num")))
            near = line[max(0, m.start() - 18):m.start()]
            if sign == "-":
                val = -mag
            elif sign == "+":
                val = mag
            elif _infer_directional_sign(near) == -1:
                val = -mag
            else:
                val = mag
            if val not in gt["bps_signed"] and mag not in {abs(x) for x in gt["bps_signed"]}:
                errors.append(
                    f"Line {line_no}: Basis points '{m.group(0)}' not found in JSON ground truth "
                    f"(expected {sorted(gt['bps_signed'])}) | excerpt: '{excerpt}'"
                )

        # 4. Prices / Indices / Decimal Levels (mask out already-checked % and bps spans)
        masked_line = _PCT_RE.sub(" ", line)
        masked_line = _BPS_RE.sub(" ", masked_line)
        for m in _PRICE_OR_DECIMAL_RE.finditer(masked_line):
            checked_tokens += 1
            raw_num = m.group("num")
            val = _norm_num(float(raw_num.replace(",", "")))
            if val not in gt["prices"]:
                errors.append(
                    f"Line {line_no}: Numeric value '{raw_num}' not found in JSON ground truth | excerpt: '{excerpt}'"
                )
                continue
            prefix = masked_line[max(0, m.start() - 30):m.start()]
            entity = _infer_entity(prefix, gt["aliases"])
            if entity and entity in gt["asset_pools"]:
                pool_prices = gt["asset_pools"][entity]["price"]
                if pool_prices and val not in pool_prices:
                    errors.append(
                        f"Line {line_no}: Price/level '{raw_num}' does not match asset '{entity}' "
                        f"expected values {sorted(pool_prices)} | excerpt: '{excerpt}'"
                    )

    status = "PASS" if not errors else "FAIL"
    feedback = (
        ""
        if not errors
        else (
            "Data Accuracy Checker FAILED — fix the following numeric mismatches strictly "
            "using data/market_snapshot.json and data/risk_indicator.json:\n- "
            + "\n- ".join(errors)
        )
    )
    return CheckerResult(
        checker_name="data_accuracy",
        status=status,
        errors=errors,
        warnings=warnings,
        feedback_for_writer=feedback,
        details={"checked_tokens": checked_tokens, "error_count": len(errors)},
    )


def _load_models(snapshot_path: Path, risk_path: Path) -> Tuple[MarketSnapshot, RiskIndicator]:
    snapshot = MarketSnapshot.model_validate_json(snapshot_path.read_text(encoding="utf-8"))
    risk = RiskIndicator.model_validate_json(risk_path.read_text(encoding="utf-8"))
    return snapshot, risk


def main() -> int:
    parser = argparse.ArgumentParser(description="Two-stage Data Accuracy Checker (Python + regex).")
    parser.add_argument("--stage", choices=["a", "b"], default=None)
    parser.add_argument("--draft", type=Path, default=None, help="Path to Markdown/FB draft for Stage B check")
    parser.add_argument("--snapshot", type=Path, default=Path("data/market_snapshot.json"))
    parser.add_argument("--risk", type=Path, default=Path("data/risk_indicator.json"))
    parser.add_argument("--history", type=Path, default=None, help="Optional path to risk_indicator_history.json")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to write CheckerResult JSON")
    args = parser.parse_args()

    snapshot, risk = _load_models(args.snapshot, args.risk)
    stage = args.stage or ("b" if args.draft else "a")

    if stage == "a":
        result = validate_stage_a(snapshot, risk)
    else:
        if args.draft is None:
            print("Error: --draft is required for Stage B check", file=sys.stderr)
            return 2
        draft_text = args.draft.read_text(encoding="utf-8")
        hist_path = args.history or (args.risk.parent / "history" / "risk_indicator_history.json")
        result = validate_stage_b(draft_text, snapshot, risk, history_path=hist_path)

    payload = json.dumps(result.model_dump(), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
