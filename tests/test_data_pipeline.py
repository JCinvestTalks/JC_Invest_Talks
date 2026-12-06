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
        prev_score=48,
        inputs={
            "vix_level": 18.38,
            "vix_5d_chg_pct": 4.14,
            "us10y_yield_pct": 5.09,
            "us10y_5d_chg_bps": 11.0,
            "spread_10y2y_pct": 0.22,
            "hyg_lqd_ratio": 0.724,
            "hyg_lqd_5d_chg_pct": -0.55,
            "hyg_lqd_20d_chg_pct": -0.90,
            "dxy_5d_chg_pct": 0.54,
            "gold_5d_chg_pct": 1.41,
            "sp500_close": 7401.26,
            "ma50": 7295.0,
            "ma200": 6950.0,
            "dev_vs_ma50_pct": 1.46,
            "dev_vs_ma200_pct": 6.49,
        },
    )
    assert recomputed.composite_score == 49
    assert recomputed.composite_score_raw == seed_risk.composite_score_raw
    assert recomputed.zone == "YELLOW"
    assert recomputed.zone_label_zh == "中性震盪（訊號分化區間）"
    assert recomputed.score_delta_1d == 1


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
    assert green.zone_label_zh == "波動偏低（低壓力區間）"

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
    assert red.zone_label_zh == "波動偏高（高壓力警戒區）"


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
    assert len(snap.cross_asset) == 14
    assert {a.id for a in snap.cross_asset} >= {"dow", "shanghai", "shenzhen", "wti_oil"}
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
risk_score: 49
---

今日（2026年12月4日 08:30）市場風險溫度計報 49分（中性震盪），較前一日 48分上升。
隔夜標普500收報 7,401.26（-0.04%），納指報 24,689.01（-0.45%），恒指昨日收報 22,536.62（跌0.56%）。
美國10年期國債息率升至 5.09%（+3.0 bps），10Y-2Y利差維持 +0.22%；美元指數報 105.14（+0.21%），
美元兌離岸人民幣報 6.6585（+0.14%），VIX 報 18.38（-4.57%）。
以我20年工廠實業及 FX Hedging 經驗，標普500仍企穩50天線及200天線之上，但在0-35、36-65與66-100三個區間中，目前處於中性震盪。
"""
    res = validate_stage_b(draft, snap, risk)
    assert res.passed, res.errors
    assert res.status == "PASS"


def test_stage_b_rejects_hallucinated_price() -> None:
    snap, risk = _load_seeds()
    draft = "隔夜標普500收報 6,199.99（-0.04%），市場風險溫度計報 49分。"
    res = validate_stage_b(draft, snap, risk)
    assert not res.passed
    assert any("6,199.99" in e for e in res.errors)


def test_stage_b_rejects_inverted_sign_and_entity_mismatch() -> None:
    snap, risk = _load_seeds()
    # HSI is -0.56%, NOT +0.56%; S&P 500 is -0.04%, NOT -4.57% (which belongs to VIX)
    draft = "恒指升0.56%，而標普500大跌 -4.57%，市場風險溫度計報 55分。"
    res = validate_stage_b(draft, snap, risk)
    assert not res.passed
    assert any("0.56%" in e for e in res.errors)
    assert any("-4.57%" in e for e in res.errors)
    assert any("55分" in e for e in res.errors)


def test_stage_b_validates_astro_camelcase_frontmatter() -> None:
    snap, risk = _load_seeds()
    good_brief = """---
title: "港股盤前觀察"
riskScore: 49
riskZone: "YELLOW"
riskZoneLabelZh: "中性震盪（訊號分化區間）"
---
市場風險溫度計報 49分，標普500報 7,401.26（-0.04%）。
"""
    assert validate_stage_b(good_brief, snap, risk).passed

    bad_article = """---
title: "宏觀筆記"
riskScoreAtPublish: 60
riskZoneAtPublish: "RED"
---
市場風險溫度計報 49分。
"""
    res = validate_stage_b(bad_article, snap, risk)
    assert not res.passed
    assert any("riskScoreAtPublish=60" in e for e in res.errors)
    assert any("riskZoneAtPublish=RED" in e for e in res.errors)


def test_stage_b_allows_risk_history_pillar_scores_and_rejects_invented() -> None:
    snap, risk = _load_seeds()
    # Cites real historical pillar_scores from data/history/risk_indicator_history.json (2026-11-30 / 2026-12-02)
    history_draft = (
        "過去一週市場風險溫度計由 45分 升至 49分，"
        "其中債市壓力由 58.4 升至 62.5 再上行至 64.68，避險資金流由 50.5 升至 60.55，"
        "信用風險為 57.5，股市趨勢分項報 29.28。"
    )
    res_pass = validate_stage_b(history_draft, snap, risk)
    assert res_pass.passed, res_pass.errors

    # Invented pillar score not present in risk_indicator.json or risk_indicator_history.json must still FAIL
    invented_draft = "其中債市壓力由 58.4 升至 73.99，市場風險溫度計報 49分。"
    res_fail = validate_stage_b(invented_draft, snap, risk)
    assert not res_fail.passed
    assert any("73.99" in e for e in res_fail.errors)


def test_stage_b_negative_cues_chinese_and_english_and_sign_enforcement() -> None:
    snap, risk = _load_seeds()
    custom_snap = copy.deepcopy(snap)
    for item in custom_snap.cross_asset:
        if item.id == "btc":
            item.weekly_chg_pct = -3.49

    # Natural Chinese & English negative phrasing without explicit '-' should PASS
    good_zh = "比特幣過去5日跌幅達 3.49%，市場風險溫度計報 49分。"
    good_en = "Bitcoin fell by 3.49% over the week, while risk stands at 49/100."
    assert validate_stage_b(good_zh, custom_snap, risk).passed
    assert validate_stage_b(good_en, custom_snap, risk).passed

    # Explicit opposite sign, positive cue on negative metric, or invented percentage must still FAIL
    bad_plus = "比特幣週變動為 +3.49%。"
    bad_pos_cue = "比特幣本週升 3.49%。"
    bad_invented = "比特幣5日跌幅達 8.88%。"
    assert not validate_stage_b(bad_plus, custom_snap, risk).passed
    assert not validate_stage_b(bad_pos_cue, custom_snap, risk).passed
    res_inv = validate_stage_b(bad_invented, custom_snap, risk)
    assert not res_inv.passed
    assert any("8.88%" in e and "excerpt:" in e for e in res_inv.errors)


def test_stage_b_allows_focus_stocks_json_and_rejects_invented_stock_price() -> None:
    snap, risk = _load_seeds()
    good_focus = (
        "AI / 半導體板塊：輝達 (NVDA) 收報 146.80 美元（+1.80%，升 2.60）；"
        "騰訊控股 (0700.HK) 收報 418.60 港元（-0.62%，跌 2.60）。"
    )
    assert validate_stage_b(good_focus, snap, risk).passed

    bad_focus = "輝達 (NVDA) 收報 999.99 美元（+1.80%）。"
    res_bad = validate_stage_b(bad_focus, snap, risk)
    assert not res_bad.passed
    assert any("999.99" in e for e in res_bad.errors)


def test_stage_b_localized_zone_labels_and_us_futures_entity_binding() -> None:
    snap, risk = _load_seeds()
    # Grab live YM=F and NQ=F values from snapshot so test works on live or seed snapshots
    ym = next(f for f in snap.premarket_overnight.us_futures if f.ticker == "YM=F")
    nq = next(f for f in snap.premarket_overnight.us_futures if f.ticker == "NQ=F")

    zh_cn_draft = f"""---
title: "美股盘前观察"
riskScore: {risk.composite_score}
riskZone: "{risk.zone}"
riskZoneLabelZh: "中性震荡（信号分化区间）"
---
道琼斯期货报 {ym.formatted_close}（{ym.formatted_daily}），纳斯达克期货报 {nq.formatted_close}（{nq.formatted_daily}）。
"""
    en_draft = f"""---
title: "US Pre-Market Watchlist"
riskScore: {risk.composite_score}
riskZone: "{risk.zone}"
riskZoneLabelZh: "Neutral (Divergent Signals)"
---
Dow Jones futures trade at {ym.formatted_close} ({ym.formatted_daily}) while Nasdaq futures stand at {nq.formatted_close} ({nq.formatted_daily}).
"""
    assert validate_stage_b(zh_cn_draft, snap, risk).passed
    assert validate_stage_b(en_draft, snap, risk).passed

    # Mismatched zone label (RED label on YELLOW risk) must still FAIL
    bad_label = f"""---
title: "US Pre-Market Watchlist"
riskScore: {risk.composite_score}
riskZone: "{risk.zone}"
riskZoneLabelZh: "Elevated Volatility (High-Stress Zone)"
---
Dow Jones futures trade at {ym.formatted_close}.
"""
    res_bad = validate_stage_b(bad_label, snap, risk)
    assert not res_bad.passed
    assert any("riskZoneLabelZh" in e for e in res_bad.errors)
