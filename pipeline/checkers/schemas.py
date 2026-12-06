"""Shared Pydantic schemas for market data, risk indicator, and 3-gate checkers."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class CheckerResult(BaseModel):
    """Unified output contract returned by all 3 checker gates."""

    checker_name: str = Field(..., description="Name of checker: data_accuracy | compliance | style")
    status: Literal["PASS", "FAIL"]
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    feedback_for_writer: str = Field(
        default="",
        description="Actionable revision instructions sent back to Writer Agent on FAIL.",
    )
    details: Dict[str, Any] = Field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.status == "PASS"


class FormattedAssetValues(BaseModel):
    """Canonical display strings shared by Writer Agent, Website, and Data Checker."""

    close: str
    daily: str
    weekly: str
    daily_bps: Optional[str] = None


class CrossAssetItem(BaseModel):
    """One asset row in the Cross-Asset Market Data Summary."""

    id: str
    name_zh: str
    name_en: str
    ticker: str
    source: str
    asset_class: Literal["equity_us", "equity_hk", "equity_cn", "bond_yield", "fx", "commodity", "crypto", "volatility"]
    as_of_date: str  # YYYY-MM-DD
    latest_close: float
    prev_close: float
    week_ago_close: float
    daily_chg_pct: float
    weekly_chg_pct: float
    daily_chg_bps: Optional[float] = None
    unit: str
    precision: int = 2
    is_holiday_carry: bool = False
    formatted: FormattedAssetValues


class PreMarketFeedItem(BaseModel):
    """Overnight / pre-market reference ticker (US indices, futures, China ADR, HK proxy, CNH)."""

    id: str
    name_zh: str
    name_en: str
    ticker: str
    source: str
    source_type: Literal["direct", "proxy"] = "direct"
    proxy_note: Optional[str] = None
    as_of_date: str
    latest_close: float
    daily_chg_pct: float
    formatted_close: str
    formatted_daily: str


class CalendarEvent(BaseModel):
    """High-impact macro economic calendar event."""

    event: str
    country: str
    date_hkt: str  # YYYY-MM-DD
    time_hkt: str  # HH:MM or TBD
    impact: Literal["High", "Medium"] = "High"
    forecast: Optional[str] = None
    previous: Optional[str] = None
    actual: Optional[str] = None
    source: str = "forexfactory"


class PreMarketOvernight(BaseModel):
    us_indices: List[PreMarketFeedItem] = Field(default_factory=list)
    us_futures: List[PreMarketFeedItem] = Field(default_factory=list)
    china_adr: List[PreMarketFeedItem] = Field(default_factory=list)
    hk_proxy: List[PreMarketFeedItem] = Field(default_factory=list)
    usd_cnh: Optional[PreMarketFeedItem] = None


class EconomicCalendar(BaseModel):
    next_48h: List[CalendarEvent] = Field(default_factory=list)
    this_week_key: List[CalendarEvent] = Field(default_factory=list)


class MarketSnapshot(BaseModel):
    """Canonical schema for data/market_snapshot.json."""

    schema_version: str = "1.0"
    run_id: str
    generated_at_utc: str
    generated_at_hkt: str
    session: Literal["pre_hk", "pre_us", "intraday", "weekly"]
    validation_status: Literal["PASS", "FAIL", "PENDING"] = "PENDING"
    cross_asset: List[CrossAssetItem]
    premarket_overnight: PreMarketOvernight
    economic_calendar: EconomicCalendar

    @field_validator("cross_asset")
    @classmethod
    def check_cross_assets_non_empty(cls, v: List[CrossAssetItem]) -> List[CrossAssetItem]:
        if len(v) < 10:
            raise ValueError(f"cross_asset must contain at least 10 items, got {len(v)}")
        return v


class PillarScore(BaseModel):
    """One pillar of the 5-pillar Daily Market Risk Indicator."""

    id: Literal["volatility", "bond_stress", "credit_risk", "safe_haven", "equity_trend"]
    name_zh: str
    name_en: str
    weight: float
    sub_score: float = Field(..., ge=0.0, le=100.0)
    weighted_contribution: float
    as_of_date: str
    source: str
    metrics: Dict[str, Any] = Field(default_factory=dict)
    summary_zh: str = ""


class RiskIndicator(BaseModel):
    """Canonical schema for data/risk_indicator.json."""

    schema_version: str = "1.0"
    run_id: str
    generated_at_utc: str
    generated_at_hkt: str
    validation_status: Literal["PASS", "FAIL", "PENDING"] = "PENDING"
    composite_score: int = Field(..., ge=0, le=100)
    composite_score_raw: float = Field(..., ge=0.0, le=100.0)
    prev_score: Optional[int] = Field(default=None, ge=0, le=100)
    score_delta_1d: Optional[int] = None
    zone: Literal["GREEN", "YELLOW", "RED"]
    zone_label_zh: Literal["低風險進攻", "中性震盪", "高風險防禦"]
    color_hex: Literal["#16A34A", "#D97706", "#DC2626"]
    defense_tip_zh: str
    pillars: List[PillarScore]

    @field_validator("pillars")
    @classmethod
    def check_five_pillars(cls, v: List[PillarScore]) -> List[PillarScore]:
        if len(v) != 5:
            raise ValueError(f"pillars must contain exactly 5 items, got {len(v)}")
        return v


class RiskHistoryEntry(BaseModel):
    """Daily history row stored in data/history/risk_indicator_history.json."""

    date: str  # YYYY-MM-DD (HKT)
    composite_score: int = Field(..., ge=0, le=100)
    zone: Literal["GREEN", "YELLOW", "RED"]
    zone_label_zh: Literal["低風險進攻", "中性震盪", "高風險防禦"]
    pillar_scores: Dict[str, float]
