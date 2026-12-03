"""Free economic calendar collector (ForexFactory public JSON + central bank fallback)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional
import requests

from pipeline.checkers.schemas import CalendarEvent, EconomicCalendar


HKT = timezone(timedelta(hours=8))
FF_CALENDAR_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"

TARGET_COUNTRIES = {"USD", "CNY", "HKD", "EUR", "JPY"}
KEY_EVENT_KEYWORDS = (
    "CPI",
    "NFP",
    "NON-FARM",
    "NONFARM",
    "PPI",
    "PMI",
    "FOMC",
    "FEDERAL FUNDS",
    "INTEREST RATE",
    "RATE DECISION",
    "MONETARY POLICY",
    "ECB",
    "BOJ",
    "PBOC",
    "LPR",
    "PCE",
    "GDP",
    "UNEMPLOYMENT",
)


def _is_key_macro_event(title: str, impact: str, country: str) -> bool:
    if country.upper() not in TARGET_COUNTRIES:
        return False
    if impact.lower() != "high":
        return False
    upper = title.upper()
    return any(kw in upper for kw in KEY_EVENT_KEYWORDS)


def _load_static_fallback(fallback_path: Path) -> List[CalendarEvent]:
    if not fallback_path.exists():
        return []
    with fallback_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return [CalendarEvent(**ev) for ev in payload.get("events", [])]


def fetch_economic_calendar(
    now_hkt: Optional[datetime] = None,
    fallback_path: Optional[Path] = None,
    timeout: int = 12,
) -> EconomicCalendar:
    """Fetch upcoming High-impact macro events for next 48h and this week."""
    now = now_hkt or datetime.now(HKT)
    if fallback_path is None:
        fallback_path = Path(__file__).resolve().parents[2] / "data" / "calendar_central_banks.json"

    events: List[CalendarEvent] = []
    try:
        resp = requests.get(
            FF_CALENDAR_URL,
            timeout=timeout,
            headers={"User-Agent": "jacky-macro-ip/1.0"},
        )
        resp.raise_for_status()
        raw_items = resp.json()
        for item in raw_items:
            title = str(item.get("title", "")).strip()
            country = str(item.get("country", "")).strip().upper()
            impact = str(item.get("impact", "")).strip()
            if not _is_key_macro_event(title, impact, country):
                continue
            dt_raw = item.get("date")
            if not dt_raw:
                continue
            try:
                dt_hkt = datetime.fromisoformat(str(dt_raw)).astimezone(HKT)
            except ValueError:
                continue
            events.append(
                CalendarEvent(
                    event=title,
                    country=country,
                    date_hkt=dt_hkt.strftime("%Y-%m-%d"),
                    time_hkt=dt_hkt.strftime("%H:%M"),
                    impact="High",
                    forecast=(item.get("forecast") or None),
                    previous=(item.get("previous") or None),
                    actual=(item.get("actual") or None),
                    source="forexfactory",
                )
            )
    except Exception:
        pass

    # Merge quarterly central-bank fallback events without duplicates
    seen = {(e.date_hkt, e.country, e.event.lower()[:24]) for e in events}
    for fb in _load_static_fallback(fallback_path):
        key = (fb.date_hkt, fb.country, fb.event.lower()[:24])
        if key not in seen:
            events.append(fb)
            seen.add(key)

    events.sort(key=lambda e: (e.date_hkt, e.time_hkt))

    today_str = now.strftime("%Y-%m-%d")
    cutoff_48h = (now + timedelta(days=2)).strftime("%Y-%m-%d")
    cutoff_7d = (now + timedelta(days=7)).strftime("%Y-%m-%d")

    next_48h = [e for e in events if today_str <= e.date_hkt <= cutoff_48h]
    this_week = [e for e in events if today_str <= e.date_hkt <= cutoff_7d]

    return EconomicCalendar(next_48h=next_48h, this_week_key=this_week)
