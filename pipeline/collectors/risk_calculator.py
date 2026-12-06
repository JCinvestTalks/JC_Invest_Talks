"""Deterministic 5-pillar Daily Market Risk Indicator (0-100) scoring engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

from pipeline.checkers.schemas import PillarScore, RiskIndicator


DEFAULT_WEIGHTS: Dict[str, float] = {
    "volatility": 0.25,
    "bond_stress": 0.20,
    "credit_risk": 0.20,
    "safe_haven": 0.15,
    "equity_trend": 0.20,
}

DEFAULT_ZONES: Dict[str, Dict[str, Any]] = {
    "green": {
        "min_score": 0,
        "max_score": 35,
        "zone": "GREEN",
        "label_zh": "波動偏低（低壓力區間）",
        "color_hex": "#16A34A",
        "default_defense_tip_zh": "買方研究視角：跨資產波動率與信用利差維持低位，市場風險溢價收窄；買方框架在此環境下多會留意估值安全邊際及潛在均值回歸風險。",
    },
    "yellow": {
        "min_score": 36,
        "max_score": 65,
        "zone": "YELLOW",
        "label_zh": "中性震盪（訊號分化區間）",
        "color_hex": "#D97706",
        "default_defense_tip_zh": "買方研究視角：跨資產訊號分化與區間震盪期間，機構買方一般較著重檢視倉位槓桿水平及匯率、利率對沖紀律。",
    },
    "red": {
        "min_score": 66,
        "max_score": 100,
        "zone": "RED",
        "label_zh": "波動偏高（高壓力警戒區）",
        "color_hex": "#DC2626",
        "default_defense_tip_zh": "買方研究視角：VIX 與信用利差同步走闊，市場進入高壓力區間；在買方資產管理實務中，此階段普遍較關注流動性緩衝與下行保護。",
    },
}


def load_risk_config(config_path: Optional[Path] = None) -> Tuple[Dict[str, float], Dict[str, Dict[str, Any]]]:
    """Load pillar weights and zone config from YAML, falling back to defaults."""
    if config_path is None:
        config_path = Path(__file__).resolve().parents[1] / "config" / "risk_weights.yaml"
    if not config_path.exists():
        return dict(DEFAULT_WEIGHTS), dict(DEFAULT_ZONES)
    with config_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    weights = raw.get("weights", DEFAULT_WEIGHTS)
    zones = raw.get("zones", DEFAULT_ZONES)
    total = sum(float(v) for v in weights.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"Risk pillar weights must sum to 1.0, got {total:.4f}")
    return {k: float(v) for k, v in weights.items()}, zones


def _piecewise(x: float, points: List[Tuple[float, float]]) -> float:
    """Piecewise linear interpolation clamped to endpoint y-values."""
    if x <= points[0][0]:
        return float(points[0][1])
    if x >= points[-1][0]:
        return float(points[-1][1])
    for (x0, y0), (x1, y1) in zip(points[:-1], points[1:]):
        if x0 <= x <= x1:
            if x1 == x0:
                return float(y1)
            ratio = (x - x0) / (x1 - x0)
            return float(y0 + ratio * (y1 - y0))
    return float(points[-1][1])


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(val)))


def score_volatility(vix_level: float, vix_5d_chg_pct: float) -> float:
    """Pillar 1: VIX level (70%) + 5-day % change (30%)."""
    level_score = _piecewise(
        vix_level,
        [(10.0, 0.0), (15.0, 20.0), (20.0, 45.0), (25.0, 65.0), (30.0, 80.0), (40.0, 100.0)],
    )
    mom_score = _piecewise(
        vix_5d_chg_pct,
        [(-20.0, 0.0), (0.0, 40.0), (25.0, 80.0), (40.0, 100.0)],
    )
    return round(_clamp(0.70 * level_score + 0.30 * mom_score), 2)


def score_bond_stress(us10y_yield_pct: float, us10y_5d_chg_bps: float, spread_10y2y_pct: float) -> float:
    """Pillar 2: US 10Y level + 5D bps spike (50%) and 10Y-2Y curve stress (50%)."""
    level_stress = _piecewise(
        us10y_yield_pct,
        [(2.5, 10.0), (3.5, 25.0), (4.2, 45.0), (4.7, 70.0), (5.5, 100.0)],
    )
    spike_bonus = _piecewise(
        max(0.0, us10y_5d_chg_bps),
        [(0.0, 0.0), (15.0, 10.0), (30.0, 25.0), (50.0, 35.0)],
    )
    yield_component = _clamp(level_stress + spike_bonus)
    curve_component = _piecewise(
        spread_10y2y_pct,
        [(-1.0, 95.0), (-0.5, 80.0), (0.0, 55.0), (0.25, 35.0), (0.80, 20.0), (1.50, 30.0)],
    )
    return round(_clamp(0.50 * yield_component + 0.50 * curve_component), 2)


def score_credit_risk(hyg_lqd_5d_chg_pct: float, hyg_lqd_20d_chg_pct: float) -> float:
    """Pillar 3: HYG/LQD ratio 5D (40%) & 20D (60%) change (falling ratio = higher risk)."""
    s5 = _piecewise(
        hyg_lqd_5d_chg_pct,
        [(-3.0, 100.0), (-1.5, 75.0), (0.0, 45.0), (1.5, 15.0), (3.0, 0.0)],
    )
    s20 = _piecewise(
        hyg_lqd_20d_chg_pct,
        [(-4.0, 100.0), (-2.0, 75.0), (0.0, 45.0), (2.0, 10.0), (4.0, 0.0)],
    )
    return round(_clamp(0.40 * s5 + 0.60 * s20), 2)


def score_safe_haven(dxy_5d_chg_pct: float, gold_5d_chg_pct: float) -> float:
    """Pillar 4: DXY (45%) + Gold (45%) short-term momentum + simultaneous surge bonus (+10)."""
    dxy_score = _piecewise(
        dxy_5d_chg_pct,
        [(-2.0, 10.0), (0.0, 40.0), (1.5, 75.0), (3.0, 100.0)],
    )
    gold_score = _piecewise(
        gold_5d_chg_pct,
        [(-3.0, 15.0), (0.0, 40.0), (2.5, 75.0), (5.0, 100.0)],
    )
    comovement_bonus = 10.0 if (dxy_5d_chg_pct > 0.3 and gold_5d_chg_pct > 0.5) else 0.0
    return round(_clamp(0.45 * dxy_score + 0.45 * gold_score + comovement_bonus), 2)


def score_equity_trend(dev_vs_ma50_pct: float, dev_vs_ma200_pct: float) -> float:
    """Pillar 5: S&P 500 deviation vs 50D MA (55%) & 200D MA (45%)."""
    s50 = _piecewise(
        dev_vs_ma50_pct,
        [(-8.0, 100.0), (-3.0, 75.0), (0.0, 50.0), (3.0, 20.0), (8.0, 10.0)],
    )
    s200 = _piecewise(
        dev_vs_ma200_pct,
        [(-10.0, 100.0), (-4.0, 80.0), (0.0, 55.0), (5.0, 25.0), (12.0, 10.0)],
    )
    return round(_clamp(0.55 * s50 + 0.45 * s200), 2)


def map_score_to_zone(
    composite_score: int,
    zones: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Map integer 0-100 score to GREEN (0-35), YELLOW (36-65), or RED (66-100)."""
    zones = zones or DEFAULT_ZONES
    if composite_score <= int(zones["green"]["max_score"]):
        return zones["green"]
    if composite_score <= int(zones["yellow"]["max_score"]):
        return zones["yellow"]
    return zones["red"]


def calculate_risk_indicator(
    *,
    run_id: str,
    generated_at_utc: str,
    generated_at_hkt: str,
    as_of_date: str,
    inputs: Dict[str, Any],
    prev_score: Optional[int] = None,
    config_path: Optional[Path] = None,
) -> RiskIndicator:
    """Compute the full 5-pillar RiskIndicator model from normalized market inputs."""
    weights, zones = load_risk_config(config_path)

    vol_sub = score_volatility(float(inputs["vix_level"]), float(inputs["vix_5d_chg_pct"]))
    bond_sub = score_bond_stress(
        float(inputs["us10y_yield_pct"]),
        float(inputs["us10y_5d_chg_bps"]),
        float(inputs["spread_10y2y_pct"]),
    )
    credit_sub = score_credit_risk(
        float(inputs["hyg_lqd_5d_chg_pct"]),
        float(inputs["hyg_lqd_20d_chg_pct"]),
    )
    haven_sub = score_safe_haven(
        float(inputs["dxy_5d_chg_pct"]),
        float(inputs["gold_5d_chg_pct"]),
    )
    equity_sub = score_equity_trend(
        float(inputs["dev_vs_ma50_pct"]),
        float(inputs["dev_vs_ma200_pct"]),
    )

    pillars = [
        PillarScore(
            id="volatility",
            name_zh="波動率壓力",
            name_en="Volatility (VIX)",
            weight=weights["volatility"],
            sub_score=vol_sub,
            weighted_contribution=round(vol_sub * weights["volatility"], 2),
            as_of_date=inputs.get("vix_as_of_date", as_of_date),
            source=inputs.get("vix_source", "yfinance:^VIX"),
            metrics={
                "vix_level": round(float(inputs["vix_level"]), 2),
                "vix_5d_chg_pct": round(float(inputs["vix_5d_chg_pct"]), 2),
            },
            summary_zh=f"VIX 報 {float(inputs['vix_level']):.2f}（5日變動 {float(inputs['vix_5d_chg_pct']):+.2f}%）",
        ),
        PillarScore(
            id="bond_stress",
            name_zh="債市壓力",
            name_en="Bond Market Stress",
            weight=weights["bond_stress"],
            sub_score=bond_sub,
            weighted_contribution=round(bond_sub * weights["bond_stress"], 2),
            as_of_date=inputs.get("bond_as_of_date", as_of_date),
            source=inputs.get("bond_source", "yfinance:^TNX+FRED:T10Y2Y"),
            metrics={
                "us10y_yield_pct": round(float(inputs["us10y_yield_pct"]), 2),
                "us10y_5d_chg_bps": round(float(inputs["us10y_5d_chg_bps"]), 1),
                "spread_10y2y_pct": round(float(inputs["spread_10y2y_pct"]), 2),
            },
            summary_zh=(
                f"美債10年息報 {float(inputs['us10y_yield_pct']):.2f}%，"
                f"10Y-2Y利差 {float(inputs['spread_10y2y_pct']):+.2f}%"
            ),
        ),
        PillarScore(
            id="credit_risk",
            name_zh="信用風險",
            name_en="Credit Risk (HYG/LQD)",
            weight=weights["credit_risk"],
            sub_score=credit_sub,
            weighted_contribution=round(credit_sub * weights["credit_risk"], 2),
            as_of_date=inputs.get("credit_as_of_date", as_of_date),
            source=inputs.get("credit_source", "yfinance:HYG/LQD"),
            metrics={
                "hyg_lqd_ratio": round(float(inputs.get("hyg_lqd_ratio", 0.0)), 4),
                "hyg_lqd_5d_chg_pct": round(float(inputs["hyg_lqd_5d_chg_pct"]), 2),
                "hyg_lqd_20d_chg_pct": round(float(inputs["hyg_lqd_20d_chg_pct"]), 2),
            },
            summary_zh=(
                f"HYG/LQD 比率5日變動 {float(inputs['hyg_lqd_5d_chg_pct']):+.2f}%，"
                f"20日變動 {float(inputs['hyg_lqd_20d_chg_pct']):+.2f}%"
            ),
        ),
        PillarScore(
            id="safe_haven",
            name_zh="避險資金流",
            name_en="Safe-Haven Flows (DXY & Gold)",
            weight=weights["safe_haven"],
            sub_score=haven_sub,
            weighted_contribution=round(haven_sub * weights["safe_haven"], 2),
            as_of_date=inputs.get("haven_as_of_date", as_of_date),
            source=inputs.get("haven_source", "yfinance:DX-Y.NYB+GC=F"),
            metrics={
                "dxy_5d_chg_pct": round(float(inputs["dxy_5d_chg_pct"]), 2),
                "gold_5d_chg_pct": round(float(inputs["gold_5d_chg_pct"]), 2),
            },
            summary_zh=(
                f"DXY 5日 {float(inputs['dxy_5d_chg_pct']):+.2f}%，"
                f"黃金5日 {float(inputs['gold_5d_chg_pct']):+.2f}%"
            ),
        ),
        PillarScore(
            id="equity_trend",
            name_zh="股市趨勢",
            name_en="Equity Trend (S&P 500 MA50/200)",
            weight=weights["equity_trend"],
            sub_score=equity_sub,
            weighted_contribution=round(equity_sub * weights["equity_trend"], 2),
            as_of_date=inputs.get("equity_as_of_date", as_of_date),
            source=inputs.get("equity_source", "yfinance:^GSPC"),
            metrics={
                "sp500_close": round(float(inputs.get("sp500_close", 0.0)), 2),
                "ma50": round(float(inputs.get("ma50", 0.0)), 2),
                "ma200": round(float(inputs.get("ma200", 0.0)), 2),
                "dev_vs_ma50_pct": round(float(inputs["dev_vs_ma50_pct"]), 2),
                "dev_vs_ma200_pct": round(float(inputs["dev_vs_ma200_pct"]), 2),
            },
            summary_zh=(
                f"標普500較50天線 {float(inputs['dev_vs_ma50_pct']):+.2f}%，"
                f"較200天線 {float(inputs['dev_vs_ma200_pct']):+.2f}%"
            ),
        ),
    ]

    raw_total = round(sum(p.sub_score * p.weight for p in pillars), 2)
    composite_score = int(round(_clamp(raw_total)))
    zone_cfg = map_score_to_zone(composite_score, zones)
    delta = (composite_score - prev_score) if prev_score is not None else None

    return RiskIndicator(
        schema_version="1.0",
        run_id=run_id,
        generated_at_utc=generated_at_utc,
        generated_at_hkt=generated_at_hkt,
        validation_status="PASS",
        composite_score=composite_score,
        composite_score_raw=raw_total,
        prev_score=prev_score,
        score_delta_1d=delta,
        zone=zone_cfg["zone"],
        zone_label_zh=zone_cfg["label_zh"],
        color_hex=zone_cfg["color_hex"],
        defense_tip_zh=zone_cfg["default_defense_tip_zh"],
        pillars=pillars,
    )
