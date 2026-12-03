"""CLI entrypoint for Data Collector Agent + Stage A Hard Validation Gate."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from pipeline.checkers.data_checker import validate_stage_a
from pipeline.checkers.schemas import MarketSnapshot, RiskHistoryEntry
from pipeline.collectors.calendar_collector import fetch_economic_calendar
from pipeline.collectors.fred_collector import fetch_bond_and_macro_fred
from pipeline.collectors.market_collector import (
    build_risk_pillar_inputs,
    collect_cross_assets,
    collect_premarket_overnight,
    load_tickers_config,
)
from pipeline.collectors.risk_calculator import calculate_risk_indicator


HKT = timezone(timedelta(hours=8))


def _load_prev_score(history_path: Path) -> Optional[int]:
    if not history_path.exists():
        return None
    try:
        items = json.loads(history_path.read_text(encoding="utf-8"))
        if items:
            return int(items[-1]["composite_score"])
    except Exception:
        return None
    return None


def _update_history(history_path: Path, entry: RiskHistoryEntry, max_entries: int = 365) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    rows: List[dict] = []
    if history_path.exists():
        try:
            rows = json.loads(history_path.read_text(encoding="utf-8"))
        except Exception:
            rows = []
    rows = [r for r in rows if r.get("date") != entry.date]
    rows.append(entry.model_dump())
    rows.sort(key=lambda r: r["date"])
    rows = rows[-max_entries:]
    history_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_collection(session: str, data_dir: Path) -> int:
    now_utc = datetime.now(timezone.utc)
    now_hkt = now_utc.astimezone(HKT)
    run_id = now_hkt.strftime("%Y-%m-%dT%H%M_HKT")
    generated_at_utc = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    generated_at_hkt = now_hkt.isoformat(timespec="seconds")

    cfg = load_tickers_config()
    fred_data = fetch_bond_and_macro_fred()
    cross_assets, series_cache = collect_cross_assets(cfg, fred_data=fred_data)
    premarket = collect_premarket_overnight(cfg)
    calendar = fetch_economic_calendar(now_hkt=now_hkt, fallback_path=data_dir / "calendar_central_banks.json")

    snapshot = MarketSnapshot(
        schema_version="1.0",
        run_id=run_id,
        generated_at_utc=generated_at_utc,
        generated_at_hkt=generated_at_hkt,
        session=session,  # type: ignore[arg-type]
        validation_status="PENDING",
        cross_asset=cross_assets,
        premarket_overnight=premarket,
        economic_calendar=calendar,
    )

    history_path = data_dir / "history" / "risk_indicator_history.json"
    prev_score = _load_prev_score(history_path)
    risk_inputs = build_risk_pillar_inputs(series_cache, fred_data)
    latest_date = max(a.as_of_date for a in cross_assets)
    risk = calculate_risk_indicator(
        run_id=run_id,
        generated_at_utc=generated_at_utc,
        generated_at_hkt=generated_at_hkt,
        as_of_date=latest_date,
        inputs=risk_inputs,
        prev_score=prev_score,
    )

    stage_a = validate_stage_a(snapshot, risk, reference_date=now_hkt.date())
    if not stage_a.passed:
        print(json.dumps(stage_a.model_dump(), ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    snapshot.validation_status = "PASS"
    risk.validation_status = "PASS"

    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "market_snapshot.json").write_text(
        json.dumps(snapshot.model_dump(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (data_dir / "risk_indicator.json").write_text(
        json.dumps(risk.model_dump(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    _update_history(
        history_path,
        RiskHistoryEntry(
            date=latest_date,
            composite_score=risk.composite_score,
            zone=risk.zone,
            zone_label_zh=risk.zone_label_zh,
            pillar_scores={p.id: p.sub_score for p in risk.pillars},
        ),
    )

    archive_dir = data_dir / "history" / "snapshots"
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_file = archive_dir / f"{now_hkt.strftime('%Y-%m-%d')}_{session}.json"
    archive_file.write_text(
        json.dumps({"snapshot": snapshot.model_dump(), "risk": risk.model_dump()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"[OK] Collected session={session} run_id={run_id} "
        f"risk_score={risk.composite_score} ({risk.zone_label_zh})"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect free market data and compute Risk Indicator.")
    parser.add_argument(
        "--session",
        choices=["pre_hk", "pre_us", "intraday", "weekly"],
        default="pre_hk",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data",
    )
    args = parser.parse_args()
    return run_collection(session=args.session, data_dir=args.data_dir)


if __name__ == "__main__":
    raise SystemExit(main())
