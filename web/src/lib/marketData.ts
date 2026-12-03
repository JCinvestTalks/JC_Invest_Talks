import fs from 'node:fs';
import path from 'node:path';

export interface FormattedMetrics {
  close: string;
  daily: string;
  weekly: string;
}

export interface CrossAssetItem {
  id: string;
  name_zh: string;
  name_en: string;
  ticker: string;
  source?: string;
  as_of_date: string;
  latest_close: number;
  prev_close?: number;
  week_ago_close?: number;
  daily_chg_pct: number;
  weekly_chg_pct: number;
  daily_chg_bps?: number | null;
  is_holiday_carry?: boolean;
  formatted?: FormattedMetrics;
}

export interface CalendarEvent {
  event: string;
  country: string;
  time_hkt: string;
  impact: string;
  forecast?: string | null;
  previous?: string | null;
  actual?: string | null;
}

export interface MarketSnapshot {
  schema_version: string;
  run_id: string;
  generated_at_utc: string;
  generated_at_hkt: string;
  validation_status: string;
  session: string;
  cross_asset: CrossAssetItem[] | Record<string, CrossAssetItem>;
  premarket_overnight?: Record<string, unknown>;
  economic_calendar?: {
    next_48h?: CalendarEvent[];
    this_week_key?: CalendarEvent[];
  };
}

export interface RiskPillar {
  id?: string;
  name_zh?: string;
  name_en?: string;
  weight: number;
  sub_score: number;
  weighted_contribution: number;
  metrics?: Record<string, unknown>;
  as_of_date?: string;
  source?: string;
  summary_zh?: string;
}

export interface RiskIndicator {
  schema_version: string;
  run_id: string;
  generated_at_utc: string;
  generated_at_hkt: string;
  validation_status: string;
  composite_score: number;
  composite_score_raw?: number;
  prev_score?: number | null;
  score_delta_1d?: number | null;
  zone: 'GREEN' | 'YELLOW' | 'RED';
  zone_label_zh: string;
  color_hex: string;
  defense_tip_zh: string;
  pillars: RiskPillar[] | Record<string, RiskPillar>;
}

const PILLAR_LABELS_ZH: Record<string, string> = {
  volatility: '波動率 (VIX)',
  bond_stress: '債市壓力 (美債息與息差)',
  credit_risk: '信用風險 (HYG/LQD)',
  safe_haven: '避險資金流 (美元與黃金)',
  equity_trend: '股市廣度與趨勢 (標普500)',
};

function resolveDataPath(filename: string): string {
  const candidates = [
    path.resolve(process.cwd(), '../data', filename),
    path.resolve(process.cwd(), 'data', filename),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error(`Data file not found: ${filename} (searched: ${candidates.join(', ')})`);
}

export function loadMarketSnapshot(): MarketSnapshot {
  const raw = fs.readFileSync(resolveDataPath('market_snapshot.json'), 'utf-8');
  return JSON.parse(raw) as MarketSnapshot;
}

export function loadRiskIndicator(): RiskIndicator {
  const raw = fs.readFileSync(resolveDataPath('risk_indicator.json'), 'utf-8');
  return JSON.parse(raw) as RiskIndicator;
}

export function normalizeCrossAssets(snapshot: MarketSnapshot): CrossAssetItem[] {
  if (Array.isArray(snapshot.cross_asset)) {
    return snapshot.cross_asset;
  }
  return Object.entries(snapshot.cross_asset).map(([id, item]) => ({
    ...item,
    id: item.id || id,
  }));
}

export function normalizePillars(risk: RiskIndicator): Array<RiskPillar & { key: string; labelZh: string }> {
  if (Array.isArray(risk.pillars)) {
    return risk.pillars.map((p, idx) => {
      const key = p.id || `pillar_${idx}`;
      return {
        ...p,
        key,
        labelZh: p.name_zh || PILLAR_LABELS_ZH[key] || key,
      };
    });
  }
  return Object.entries(risk.pillars).map(([key, p]) => ({
    ...p,
    key,
    labelZh: p.name_zh || PILLAR_LABELS_ZH[key] || key,
  }));
}
