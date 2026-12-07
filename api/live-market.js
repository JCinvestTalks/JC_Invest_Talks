'use strict';

const YF_HEADERS = {
  'User-Agent':
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
  Accept: 'application/json',
};

const CROSS_ASSET_SPECS = [
  { id: 'sp500', symbol: '^GSPC', range: '1y', precision: 2, isYield: false },
  { id: 'dow', symbol: '^DJI', range: '3mo', precision: 2, isYield: false },
  { id: 'nasdaq', symbol: '^IXIC', range: '3mo', precision: 2, isYield: false },
  { id: 'hsi', symbol: '^HSI', range: '3mo', precision: 2, isYield: false },
  { id: 'hstech', symbol: 'HSTECH.HK', fallback: '3032.HK', range: '3mo', precision: 2, isYield: false },
  { id: 'shanghai', symbol: '000001.SS', range: '3mo', precision: 2, isYield: false },
  { id: 'shenzhen', symbol: '399001.SZ', range: '3mo', precision: 2, isYield: false },
  { id: 'us10y', symbol: '^TNX', range: '3mo', precision: 2, isYield: true },
  { id: 'dxy', symbol: 'DX-Y.NYB', range: '3mo', precision: 2, isYield: false },
  { id: 'usdcnh', symbol: 'CNH=X', range: '3mo', precision: 4, isYield: false },
  { id: 'gold', symbol: 'GC=F', range: '3mo', precision: 2, isYield: false },
  { id: 'wti_oil', symbol: 'CL=F', range: '3mo', precision: 2, isYield: false },
  { id: 'btc', symbol: 'BTC-USD', range: '3mo', precision: 2, isYield: false },
  { id: 'vix', symbol: '^VIX', range: '3mo', precision: 2, isYield: false },
];

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val));
}

function interpPiecewise(x, points) {
  if (x <= points[0][0]) return points[0][1];
  for (let i = 1; i < points.length; i++) {
    const [x0, y0] = points[i - 1];
    const [x1, y1] = points[i];
    if (x <= x1) {
      const t = (x - x0) / (x1 - x0);
      return y0 + t * (y1 - y0);
    }
  }
  return points[points.length - 1][1];
}

function formatHktFromEpoch(epochSec) {
  const ms = epochSec && Number.isFinite(epochSec) && epochSec > 0 ? epochSec * 1000 : Date.now();
  const hkt = new Date(ms + 8 * 60 * 60 * 1000);
  const pad = (n) => String(n).padStart(2, '0');
  return (
    `${hkt.getUTCFullYear()}-${pad(hkt.getUTCMonth() + 1)}-${pad(hkt.getUTCDate())} ` +
    `${pad(hkt.getUTCHours())}:${pad(hkt.getUTCMinutes())}:${pad(hkt.getUTCSeconds())}`
  );
}

function formatHktNow() {
  return formatHktFromEpoch(Math.floor(Date.now() / 1000));
}

function formatDateFromEpoch(sec) {
  if (!sec) return new Date().toISOString().slice(0, 10);
  const d = new Date(sec * 1000);
  return d.toISOString().slice(0, 10);
}

function formatPct(val) {
  const sign = val > 0 ? '+' : '';
  return `${sign}${val.toFixed(2)}%`;
}

function formatClose(val, precision, isYield) {
  if (isYield) return `${val.toFixed(2)}%`;
  if (precision === 4) return val.toFixed(4);
  return val.toLocaleString('en-US', {
    minimumFractionDigits: precision,
    maximumFractionDigits: precision,
  });
}

async function fetchYahooChart(symbol, range) {
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?range=${range}&interval=1d`;
  const resp = await fetch(url, { headers: YF_HEADERS });
  if (!resp.ok) {
    throw new Error(`YF HTTP ${resp.status} for ${symbol}`);
  }
  const json = await resp.json();
  const result = json && json.chart && json.chart.result && json.chart.result[0];
  if (!result || !result.meta) {
    throw new Error(`YF empty result for ${symbol}`);
  }
  const meta = result.meta;
  const timestamps = result.timestamp || [];
  const rawCloses =
    (result.indicators && result.indicators.quote && result.indicators.quote[0] && result.indicators.quote[0].close) ||
    [];

  const closes = [];
  for (let i = 0; i < rawCloses.length; i++) {
    const v = rawCloses[i];
    if (typeof v === 'number' && Number.isFinite(v) && v > 0) {
      closes.push({ ts: timestamps[i] || 0, close: v });
    }
  }
  if (closes.length < 2) {
    throw new Error(`YF insufficient closes for ${symbol}`);
  }

  return { symbol, meta, closes };
}

function parseAsset(spec, chart) {
  const { meta, closes } = chart;
  const normalize = (v) => (spec.isYield && v > 20 ? v / 10 : v);

  const lastEntry = closes[closes.length - 1];
  const prevEntry = closes[closes.length - 2];
  const weekIdx = Math.max(0, closes.length - 6);
  const weekEntry = closes[weekIdx];

  const rawLatest =
    typeof meta.regularMarketPrice === 'number' && Number.isFinite(meta.regularMarketPrice) && meta.regularMarketPrice > 0
      ? meta.regularMarketPrice
      : lastEntry.close;
  const rawPrev =
    typeof meta.previousClose === 'number' && Number.isFinite(meta.previousClose) && meta.previousClose > 0
      ? meta.previousClose
      : prevEntry.close;

  const latest = normalize(rawLatest);
  const prev = normalize(rawPrev);
  const weekAgo = normalize(weekEntry.close);

  const dailyPct = prev > 0 ? ((latest - prev) / prev) * 100 : 0;
  const weeklyPct = weekAgo > 0 ? ((latest - weekAgo) / weekAgo) * 100 : 0;
  const dailyBps = spec.isYield ? Number(((latest - prev) * 100).toFixed(1)) : null;
  const weeklyBps = spec.isYield ? Number(((latest - weekAgo) * 100).toFixed(1)) : null;
  const delayMins = Number(meta.exchangeDataDelayedBy || 0);
  const marketState = String(meta.marketState || '');
  const regularMarketTime = Number(meta.regularMarketTime || lastEntry.ts || 0);

  return {
    id: spec.id,
    ticker: chart.symbol,
    latest_close: Number(latest.toFixed(spec.precision)),
    prev_close: Number(prev.toFixed(spec.precision)),
    week_ago_close: Number(weekAgo.toFixed(spec.precision)),
    daily_chg_pct: Number(dailyPct.toFixed(2)),
    weekly_chg_pct: Number(weeklyPct.toFixed(2)),
    daily_chg_bps: dailyBps,
    weekly_chg_bps: weeklyBps,
    as_of_date: formatDateFromEpoch(regularMarketTime),
    regular_market_time: Number.isFinite(regularMarketTime) ? regularMarketTime : 0,
    quote_time_hkt: formatHktFromEpoch(regularMarketTime),
    delay_mins: Number.isFinite(delayMins) ? delayMins : 0,
    market_state: marketState,
    formatted: {
      close: formatClose(latest, spec.precision, spec.isYield),
      daily: formatPct(dailyPct),
      weekly: formatPct(weeklyPct),
      daily_bps: dailyBps !== null ? `${dailyBps > 0 ? '+' : ''}${dailyBps.toFixed(1)} bps` : null,
    },
    _closes: closes.map((c) => normalize(c.close)),
  };
}

function movingAverage(arr, period) {
  if (!arr || arr.length === 0) return null;
  const slice = arr.slice(-Math.min(period, arr.length));
  const sum = slice.reduce((acc, v) => acc + v, 0);
  return sum / slice.length;
}

function computeRiskIndicator(byId, hygChart, lqdChart) {
  // 1. Volatility (25%)
  const vix = byId.vix;
  let volScore = 45;
  let volSummary = 'VIX';
  if (vix) {
    const levelSub = interpPiecewise(vix.latest_close, [
      [12, 0],
      [20, 45],
      [30, 78],
      [40, 100],
    ]);
    const chgSub = interpPiecewise(vix.weekly_chg_pct, [
      [-15, 10],
      [0, 40],
      [15, 70],
      [35, 100],
    ]);
    volScore = clamp(levelSub * 0.7 + chgSub * 0.3, 0, 100);
    volSummary = `VIX 報 ${vix.latest_close.toFixed(2)}（5日變動 ${formatPct(vix.weekly_chg_pct)}）`;
  }

  // 2. Bond Stress (20%)
  const us10y = byId.us10y;
  let bondScore = 50;
  let bondSummary = 'US 10Y';
  if (us10y) {
    const levelSub = interpPiecewise(us10y.latest_close, [
      [3.0, 15],
      [4.0, 40],
      [4.75, 65],
      [5.5, 92],
      [6.0, 100],
    ]);
    const bps5d = us10y.weekly_chg_bps || 0;
    const spikeSub = interpPiecewise(bps5d, [
      [-15, 15],
      [0, 35],
      [15, 65],
      [35, 95],
    ]);
    bondScore = clamp(levelSub * 0.65 + spikeSub * 0.35, 0, 100);
    bondSummary = `美債10年息報 ${us10y.latest_close.toFixed(2)}%（5日 ${bps5d > 0 ? '+' : ''}${bps5d.toFixed(1)} bps）`;
  }

  // 3. Credit Risk (20%): HYG / LQD ratio
  let creditScore = 50;
  let creditSummary = 'HYG/LQD';
  if (hygChart && lqdChart) {
    const hygArr = hygChart.closes.map((c) => c.close);
    const lqdArr = lqdChart.closes.map((c) => c.close);
    const n = Math.min(hygArr.length, lqdArr.length);
    if (n >= 6) {
      const ratios = [];
      for (let i = 0; i < n; i++) {
        ratios.push(hygArr[hygArr.length - n + i] / lqdArr[lqdArr.length - n + i]);
      }
      const cur = ratios[ratios.length - 1];
      const r5 = ratios[Math.max(0, ratios.length - 6)];
      const r20 = ratios[Math.max(0, ratios.length - 21)];
      const chg5 = ((cur - r5) / r5) * 100;
      const chg20 = ((cur - r20) / r20) * 100;
      const s5 = interpPiecewise(chg5, [
        [-3.0, 100],
        [-1.0, 70],
        [0, 45],
        [1.5, 15],
      ]);
      const s20 = interpPiecewise(chg20, [
        [-5.0, 100],
        [-2.0, 75],
        [0, 45],
        [2.5, 15],
      ]);
      creditScore = clamp(s5 * 0.4 + s20 * 0.6, 0, 100);
      creditSummary = `HYG/LQD 比率5日變動 ${formatPct(chg5)}，20日變動 ${formatPct(chg20)}`;
    }
  }

  // 4. Safe-Haven Flows (15%): DXY + Gold
  const dxy = byId.dxy;
  const gold = byId.gold;
  let havenScore = 50;
  let havenSummary = 'DXY & Gold';
  if (dxy && gold) {
    const dxySub = interpPiecewise(dxy.weekly_chg_pct, [
      [-1.5, 20],
      [0, 40],
      [1.0, 65],
      [2.5, 95],
    ]);
    const goldSub = interpPiecewise(gold.weekly_chg_pct, [
      [-2.0, 20],
      [0, 40],
      [2.0, 68],
      [4.5, 95],
    ]);
    const comoveBonus = dxy.weekly_chg_pct > 0 && gold.weekly_chg_pct > 0 ? 10 : 0;
    havenScore = clamp(dxySub * 0.5 + goldSub * 0.5 + comoveBonus, 0, 100);
    havenSummary = `DXY 5日 ${formatPct(dxy.weekly_chg_pct)}，黃金5日 ${formatPct(gold.weekly_chg_pct)}`;
  }

  // 5. Equity Trend (20%): S&P 500 vs 50D & 200D MAs
  const spx = byId.sp500;
  let eqScore = 40;
  let eqSummary = 'S&P 500';
  if (spx && spx._closes && spx._closes.length >= 20) {
    const ma50 = movingAverage(spx._closes, 50) || spx.latest_close;
    const ma200 = movingAverage(spx._closes, 200) || spx.latest_close;
    const dev50 = ((spx.latest_close - ma50) / ma50) * 100;
    const dev200 = ((spx.latest_close - ma200) / ma200) * 100;
    const s50 = interpPiecewise(dev50, [
      [-8, 95],
      [-3, 72],
      [0, 48],
      [3, 28],
      [6, 15],
    ]);
    const s200 = interpPiecewise(dev200, [
      [-12, 100],
      [-5, 78],
      [0, 52],
      [5, 28],
      [10, 15],
    ]);
    eqScore = clamp(s50 * 0.45 + s200 * 0.55, 0, 100);
    eqSummary = `標普500較50天線 ${formatPct(dev50)}，較200天線 ${formatPct(dev200)}`;
  }

  const pillars = [
    { id: 'volatility', weight: 0.25, sub_score: Number(volScore.toFixed(2)), summary_zh: volSummary },
    { id: 'bond_stress', weight: 0.2, sub_score: Number(bondScore.toFixed(2)), summary_zh: bondSummary },
    { id: 'credit_risk', weight: 0.2, sub_score: Number(creditScore.toFixed(2)), summary_zh: creditSummary },
    { id: 'safe_haven', weight: 0.15, sub_score: Number(havenScore.toFixed(2)), summary_zh: havenSummary },
    { id: 'equity_trend', weight: 0.2, sub_score: Number(eqScore.toFixed(2)), summary_zh: eqSummary },
  ];

  const rawScore = pillars.reduce((acc, p) => acc + p.sub_score * p.weight, 0);
  const composite = clamp(Math.round(rawScore), 0, 100);
  const zone = composite <= 35 ? 'GREEN' : composite <= 65 ? 'YELLOW' : 'RED';
  const ZONE_LABELS = {
    GREEN: '波動偏低（低壓力區間）',
    YELLOW: '中性震盪（訊號分化區間）',
    RED: '波動偏高（高壓力警戒區）',
  };
  const DEFENSE_TIPS = {
    GREEN:
      '買方研究視角：跨資產波動率與信用利差維持低位，市場風險溢價收窄；買方框架在此環境下多會留意估值安全邊際及潛在均值回歸風險。',
    YELLOW:
      '買方研究視角：跨資產訊號分化與區間震盪期間，機構買方一般較著重檢視倉位槓桿水平及匯率、利率對沖紀律。',
    RED:
      '買方研究視角：VIX 與信用利差同步走闊，市場進入高壓力區間；在買方資產管理實務中，此階段普遍較關注流動性緩衝與下行保護。',
  };

  return {
    composite_score: composite,
    composite_score_raw: Number(rawScore.toFixed(2)),
    zone,
    zone_label_zh: ZONE_LABELS[zone],
    defense_tip_zh: DEFENSE_TIPS[zone],
    pillars,
  };
}

module.exports = async function handler(req, res) {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 's-maxage=20, stale-while-revalidate=40');

  try {
    const assetPromises = CROSS_ASSET_SPECS.map(async (spec) => {
      try {
        const chart = await fetchYahooChart(spec.symbol, spec.range);
        return parseAsset(spec, chart);
      } catch (primaryErr) {
        if (spec.fallback) {
          const fallbackChart = await fetchYahooChart(spec.fallback, spec.range);
          return parseAsset(spec, fallbackChart);
        }
        throw primaryErr;
      }
    });

    const [assetResults, hygRes, lqdRes] = await Promise.all([
      Promise.allSettled(assetPromises),
      fetchYahooChart('HYG', '3mo').catch(() => null),
      fetchYahooChart('LQD', '3mo').catch(() => null),
    ]);

    const crossAsset = [];
    const byId = {};
    let maxDelayMins = 0;

    for (const r of assetResults) {
      if (r.status === 'fulfilled' && r.value) {
        const item = r.value;
        byId[item.id] = item;
        if (item.delay_mins > maxDelayMins) {
          maxDelayMins = item.delay_mins;
        }
        const { _closes, ...publicItem } = item;
        crossAsset.push(publicItem);
      }
    }

    if (crossAsset.length === 0) {
      return res.status(502).json({
        status: 'error',
        message: 'Unable to fetch quotes from Yahoo Finance right now.',
      });
    }

    const risk = computeRiskIndicator(byId, hygRes, lqdRes);
    const latestSourceEpoch = Math.max(0, ...crossAsset.map((a) => a.regular_market_time || 0));

    return res.status(200).json({
      status: 'ok',
      source: 'Yahoo Finance',
      generated_at_hkt: latestSourceEpoch > 0 ? formatHktFromEpoch(latestSourceEpoch) : formatHktNow(),
      fetched_at_hkt: formatHktNow(),
      max_delay_mins: maxDelayMins,
      cross_asset: crossAsset,
      risk,
    });
  } catch (err) {
    return res.status(500).json({
      status: 'error',
      message: String(err && err.message ? err.message : err),
    });
  }
};
