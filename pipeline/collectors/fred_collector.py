"""FRED public data collector (FRED JSON API with keyless CSV fallback)."""

from __future__ import annotations

import csv
import io
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import requests


FRED_API_URL = "https://api.stlouisfed.org/fred/series/observations"
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


@dataclass
class FredObservation:
    series_id: str
    as_of_date: str
    value: float
    prev_value: Optional[float]
    source: str


def _parse_valid_rows(rows: List[Tuple[str, str]]) -> List[Tuple[str, float]]:
    parsed: List[Tuple[str, float]] = []
    for dt_str, val_str in rows:
        if not val_str or val_str.strip() in {".", "NaN", "nan", ""}:
            continue
        try:
            parsed.append((dt_str.strip(), float(val_str.strip())))
        except ValueError:
            continue
    return parsed


def fetch_fred_series(
    series_id: str,
    api_key: Optional[str] = None,
    timeout: int = 15,
) -> FredObservation:
    """Fetch latest valid observation from FRED API (if key set) or keyless CSV."""
    key = api_key or os.getenv("FRED_API_KEY", "").strip()

    if key:
        try:
            resp = requests.get(
                FRED_API_URL,
                params={
                    "series_id": series_id,
                    "api_key": key,
                    "file_type": "json",
                    "sort_order": "desc",
                    "limit": 15,
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            obs = resp.json().get("observations", [])
            rows = [(o["date"], o["value"]) for o in obs]
            valid = _parse_valid_rows(rows)
            if valid:
                latest_dt, latest_val = valid[0]
                prev_val = valid[1][1] if len(valid) > 1 else None
                return FredObservation(
                    series_id=series_id,
                    as_of_date=latest_dt,
                    value=latest_val,
                    prev_value=prev_val,
                    source=f"FRED_API:{series_id}",
                )
        except Exception:
            pass  # Fall through cleanly to keyless CSV endpoint

    resp = requests.get(
        FRED_CSV_URL,
        params={"id": series_id},
        timeout=timeout,
        headers={"User-Agent": "jacky-macro-ip/1.0"},
    )
    resp.raise_for_status()
    reader = csv.reader(io.StringIO(resp.text))
    next(reader, None)  # skip header
    rows = [(r[0], r[1]) for r in reader if len(r) >= 2]
    valid = _parse_valid_rows(rows)
    if not valid:
        raise ValueError(f"No valid observations returned for FRED series {series_id}")
    latest_dt, latest_val = valid[-1]
    prev_val = valid[-2][1] if len(valid) > 1 else None
    return FredObservation(
        series_id=series_id,
        as_of_date=latest_dt,
        value=latest_val,
        prev_value=prev_val,
        source=f"FRED_CSV:{series_id}",
    )


def fetch_bond_and_macro_fred(api_key: Optional[str] = None) -> Dict[str, FredObservation]:
    """Fetch key FRED macro series used for bond stress and fallback cross-checks."""
    series_ids = ["DGS10", "DGS2", "T10Y2Y", "VIXCLS", "BAMLH0A0HYM2"]
    results: Dict[str, FredObservation] = {}
    for sid in series_ids:
        try:
            results[sid] = fetch_fred_series(sid, api_key=api_key)
        except Exception:
            continue
    return results
