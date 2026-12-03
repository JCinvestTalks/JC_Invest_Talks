"""Unit tests for Risk Indicator Calculator and Two-Stage Data Accuracy Checker."""

from __future__ import annotations

import copy
from datetime import date
from pathlib import Path

from pipeline.checkers.data_checker import validate_stage_a, validate_stage_b
from pipeline.checkers.schemas import MarketSnapshot, RiskIndicator
from pipeline.collectors.risk_calculator import (
    calculate_risk_indicator,
    score_bond_stress,
    score_credit_risk,
    score_equity_trend,
    score_safe_haven,
    score_volatility,
)


ROOT = Path(__file__).resolve().parents[1]
SEED_SNAPSHOT_PATH = ROOT / "data" / "market_snapshot.json"
SEED_RISK_PATH = ROOT / "data" / "risk_indicator.json"


def _load_seeds() -> tuple[MarketSnapshot, RiskIndicator]:
    snap = MarketSnapshot.model_validate_json(SEED_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    risk = RiskIndicator.model_validate_json(SEED_RISK_PATH.read_text(encoding="utf-8"))
    return snap, risk


# ---------------------------------------------------------------------------
# 1. Risk Calculator Tests (5 Pillars + 3 Zones)
# ---------------------------------------------------------------------------

def test_risk_calculator_reproduces_seed_exactly() -> None:
    _, seed_risk = _load_seeds()
    recomputed = calculate_risk_indicator(
        run_id=seed_risk.run_id,
        generated_at_utc=seed_risk.generated_at_utc,
        generated_at_hkt=seed_risk.generated_at_hkt,
        as_of_date="2026-12-03",
        prev_score=44,
        inputs={
            "vix_level": 17.85,
            "vix_5d_chg_pct": 8.84,
            "us10y_yield_pct": 4.38,
            "us10y_5d_chg_bps": 12.0,
            "spread_10y2y_pct": 0.18,
            "hyg_lqd_ratio": 0.7285,
            "hyg_lqd_5d_chg_pct": -0.45,
            "hyg_lqd_20d_chg_pct": -0.80,
            "dxy_5d_chg_pct": 0.69,
            "gold_5d_chg_pct": 1.46,
            "sp500_close": 6042.85,
            "ma50": 5960.0,
            "ma200": 5680.0,
            "dev_vs_ma50_pct": 1.39,
            "dev_vs_ma200_pct": 6.39,
        },
    )
    assert recomputed.composite_score == 47
    assert recomputed.composite_score_raw == seed_risk.composite_score_raw
    assert recomputed.zone == "YELLOW"
    assert recomputed.zone_label_zh == "中性震盪"
    assert recomputed.score_delta_1d == 3


def test_risk_calculator_green_and_red_zones() -> None:
    green = calculate_risk_indicator(
        run_id="test_green",
        generated_at_utc="2026-12-04T00:30:00Z",
        generated_at_hkt="2026-12-04T08:30:00+08:00",
        as_of_date="2026-12-03",
        inputs={
            "vix_level": 12.0,
            "vix_5d_chg_pct": -10.0,
            "us10y_yield_pct": 3.20,
            "us10y_5d_chg_bps": -5.0,
            "spread_10y2y_pct": 0.75,
            "hyg_lqd_5d_chg_pct": 1.8,
            "hyg_lqd_20d_chg_pct": 2.5,
            "dxy_5d_chg_pct": -1.2,
            "gold_5d_chg_pct": -1.0,
            "dev_vs_ma50_pct": 4.5,
            "dev_vs_ma200_pct": 9.0,
        },
    )
    assert 0 <= green.composite_score <= 35
    assert green.zone == "GREEN"
    assert green.zone_label_zh == "低風險進攻"

    red = calculate_risk_indicator(
        run_id="test_red",
        generated_at_utc="2026-12-04T00:30:00Z",
        generated_at_hkt="2026-12-04T08:30:00+08:00",
        as_of_date="2026-12-03",
        inputs={
            "vix_level": 35.0,
            "vix_5d_chg_pct": 35.0,
            "us10y_yield_pct": 5.10,
            "us10y_5d_chg_bps": 32.0,
            "spread_10y2y_pct": -0.65,
            "hyg_lqd_5d_chg_pct": -2.5,
            "hyg_lqd_20d_chg_pct": -3.5,
            "dxy_5d_chg_pct": 2.2,
            "gold_5d_chg_pct": 3.5,
            "dev_vs_ma50_pct": -6.5,
            "dev_vs_ma200_pct": -8.0,
        },
    )
    assert 66 <= red.composite_score <= 100
    assert red.zone == "RED"
    assert red.zone_label_zh == "高風險防禦"


def test_five_pillar_monotonicity() -> None:
    assert score_volatility(30.0, 20.0) > score_volatility(14.0, -5.0)
    assert score_bond_stress(5.0, 25.0, -0.6) > score_bond_stress(3.5, 0.0, 0.6)
    assert score_credit_risk(-2.0, -3.0) > score_credit_risk(1.0, 2.0)
    assert score_safe_haven(1.5, 2.5) > score_safe_haven(-1.0, -1.0)
    assert score_equity_trend(-5.0, -6.0) > score_equity_trend(4.0, 8.0)


# ---------------------------------------------------------------------------
# 2. Stage A Data Accuracy Checker Tests
# ---------------------------------------------------------------------------

def test_stage_a_passes_on_seed_files() -> None:
    snap, risk = _load_seeds()
    res = validate_stage_a(snap, risk, reference_date=date(2026, 12, 4))
    assert res.passed, res.errors
    assert res.status == "PASS"


def test_stage_a_rejects_stale_data() -> None:
    snap, risk = _load_seeds()
    bad_snap = copy.deepcopy(snap)
    bad_snap.cross_asset[0].as_of_date = "2026-11-20"
    res = validate_stage_a(bad_snap, risk, reference_date=date(2026, 12, 4))
    assert not res.passed
    assert any("stale data" in e for e in res.errors)


def test_stage_a_rejects_tnx_scaling_and_spike_anomalies() -> None:
    snap, risk = _load_seeds()
    bad_snap = copy.deepcopy(snap)
    for item in bad_snap.cross_asset:
        if item.id == "us10y":
            item.latest_close = 43.8  # Forgot divide by 10!
        if item.id == "sp500":
            item.daily_chg_pct = 18.5  # Exceeds ±12% guardrail
    res = validate_stage_a(bad_snap, risk, reference_date=date(2026, 12, 4))
    assert not res.passed
    assert any("us10y" in e for e in res.errors)
    assert any("sp500" in e for e in res.errors)


def test_stage_a_rejects_tampered_risk_score() -> None:
    snap, risk = _load_seeds()
    bad_risk = copy.deepcopy(risk)
    bad_risk.composite_score = 72
    res = validate_stage_a(snap, bad_risk, reference_date=date(2026, 12, 4))
    assert not res.passed
    assert any("composite_score mismatch" in e for e in res.errors)


# ---------------------------------------------------------------------------
# 3. Stage B Draft Regex Cross-Checker Tests
# ---------------------------------------------------------------------------

def test_stage_b_passes_on_accurate_hk_draft() -> None:
    snap, risk = _load_seeds()
    draft = """---
title: "港股盤前觀察"
date: "2026-12-04"
risk_score: 47
---

今日（2026年12月4日 08:30）市場風險溫度計報 47分（中性震盪），較前一日 44分上升。
隔夜標普500收報 6,042.85（+0.31%），納指報 19,412.60（+0.54%），恒指昨日收報 19,742.50（跌0.62%）。
美國10年期國債息率升至 4.38%（+6.0 bps），10Y-2Y利差維持 +0.18%；美元指數報 106.45（+0.35%），
美元兌離岸人民幣報 7.2685（+0.20%），VIX 報 17.85（+4.39%）。
以我20年工廠實業及 FX Hedging 經驗，標普500仍企穩50天線及200天線之上，但在0-35、36-65與66-100三個區間中，目前處於中性震盪。
"""
    res = validate_stage_b(draft, snap, risk)
    assert res.passed, res.errors
    assert res.status == "PASS"


def test_stage_b_rejects_hallucinated_price() -> None:
    snap, risk = _load_seeds()
    draft = "隔夜標普500收報 6,199.99（+0.31%），市場風險溫度計報 47分。"
    res = validate_stage_b(draft, snap, risk)
    assert not res.passed
    assert any("6,199.99" in e for e in res.errors)


def test_stage_b_rejects_inverted_sign_and_entity_mismatch() -> None:
    snap, risk = _load_seeds()
    # HSI is -0.62%, NOT +0.62%; S&P 500 is +0.31%, NOT +4.39% (which belongs to VIX)
    draft = "恒指升0.62%，而標普500大升 +4.39%，市場風險溫度計報 55分。"
    res = validate_stage_b(draft, snap, risk)
    assert not res.passed
    assert any("0.62%" in e for e in res.errors)
    assert any("+4.39%" in e for e in res.errors)
    assert any("55分" in e for e in res.errors)


def test_stage_b_validates_astro_camelcase_frontmatter() -> None:
    snap, risk = _load_seeds()
    good_brief = """---
title: "港股盤前觀察"
riskScore: 47
riskZone: "YELLOW"
riskZoneLabelZh: "中性震盪"
---
市場風險溫度計報 47分，標普500報 6,042.85（+0.31%）。
"""
    assert validate_stage_b(good_brief, snap, risk).passed

    bad_article = """---
title: "宏觀筆記"
riskScoreAtPublish: 60
riskZoneAtPublish: "RED"
---
市場風險溫度計報 47分。
"""
    res = validate_stage_b(bad_article, snap, risk)
    assert not res.passed
    assert any("riskScoreAtPublish=60" in e for e in res.errors)
    assert any("riskZoneAtPublish=RED" in e for e in res.errors)
