// ── Data Constants ──

const PORTFOLIO = {
  totalValue: 1_247_830,
  initialValue: 1_000_000,
  inceptionDate: '2021-01-01',
  equity: { weight: 0.628, targetWeight: 0.60, ytdReturn: 12.4, yield: 1.45 },
  bonds:  { weight: 0.372, targetWeight: 0.40, ytdReturn: 2.1, yield: 4.32 },
};

const BENCHMARKS = {
  portfolio: { name: 'Portfolio', color: '#6366f1' },
  spy:       { name: 'S&P 500', ticker: 'SPY', color: '#3b82f6' },
  agg:       { name: 'US Agg Bond', ticker: 'AGG', color: '#06b6d4' },
  blended:   { name: '60/40 Blend', ticker: '60 SPY/40 AGG', color: '#f59e0b' },
};

const RETURNS = {
  portfolio: { mtd: 1.2, ytd: 8.7, '1y': 14.2, '3y': 8.9, '5y': 9.1, si: 9.4 },
  spy:       { mtd: 1.5, ytd: 10.8, '1y': 18.3, '3y': 11.2, '5y': 12.4, si: 13.1 },
  agg:       { mtd: 0.3, ytd: 1.8, '1y': 4.2, '3y': -0.8, '5y': 1.2, si: 1.5 },
  blended:   { mtd: 1.0, ytd: 7.2, '1y': 12.6, '3y': 6.4, '5y': 7.9, si: 8.4 },
};

const RISK = {
  portfolio: { vol: 10.2, sharpe: 0.87, sortino: 1.12, maxDD: -14.8, beta: 0.62, alpha: 1.8, trackErr: 2.1, calmar: 0.64 },
  spy:       { vol: 16.8, sharpe: 0.73, sortino: 0.95, maxDD: -23.9, beta: 1.00, alpha: 0.0, trackErr: 0.0, calmar: 0.52 },
  agg:       { vol: 5.4, sharpe: 0.22, sortino: 0.28, maxDD: -17.2, beta: 0.05, alpha: 0.0, trackErr: 0.0, calmar: 0.09 },
  blended:   { vol: 10.8, sharpe: 0.73, sortino: 0.91, maxDD: -16.2, beta: 0.60, alpha: 0.0, trackErr: 0.0, calmar: 0.49 },
};

const MONTHLY_RETURNS = [
  [0.8, -1.2, 2.5, 1.8, 0.3, -0.5, 1.2, 2.1, -1.8, 3.2, -0.4, 1.5],  // 2021
  [-2.3, -1.5, 1.2, -3.1, 0.5, -2.8, 3.5, -1.2, -3.2, 2.8, 1.9, -0.5], // 2022
  [3.2, -0.8, 1.5, 0.9, -0.3, 2.1, 1.8, -1.5, -2.1, 0.7, 4.2, 2.3],   // 2023
  [0.5, 2.8, 1.2, -1.5, 2.3, 1.8, 0.9, -0.3, 1.5, -0.8, 3.1, 1.2],    // 2024
  [1.8, -0.5, 0.3, 2.5, 1.2, -1.8, 3.2, 0.8, -0.5, 2.1, 1.5, 0.9],    // 2025
  [2.1, 1.8, 1.2, 0, 0, 0, 0, 0, 0, 0, 0, 0],                          // 2026 (partial)
];

const YEARS = [2021, 2022, 2023, 2024, 2025, 2026];
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const PERIOD_MAP = { '1Y': 12, '3Y': 36, '5Y': 60, 'ALL': 62 };


// ── Pure Calculation Functions ──

function calcTotalReturn(totalValue, initialValue) {
  return (totalValue - initialValue) / initialValue * 100;
}

function calcBlendedYield(portfolio) {
  return portfolio.equity.weight * portfolio.equity.yield
       + portfolio.bonds.weight * portfolio.bonds.yield;
}

function calcAnnualIncome(totalValue, yieldPct) {
  return totalValue * yieldPct / 100;
}

function calcDrift(currentWeight, targetWeight) {
  return (currentWeight - targetWeight) * 100;
}

function getRebalanceStatus(driftPct) {
  const abs = Math.abs(driftPct);
  if (abs > 3) return 'rebalance';
  if (abs > 1.5) return 'monitor';
  return 'ok';
}

function calcExcessReturn(portfolioReturn, benchmarkReturn) {
  return portfolioReturn - benchmarkReturn;
}

function isMetricBetter(key, portfolioVal, benchmarkVal) {
  // For these metrics, lower absolute value is better
  if (key === 'vol' || key === 'maxDD' || key === 'trackErr') {
    return Math.abs(portfolioVal) < Math.abs(benchmarkVal);
  }
  // For all others (sharpe, sortino, alpha, beta, calmar), higher is better
  return portfolioVal > benchmarkVal;
}

function calcDrawdown(cumReturns) {
  const dd = [];
  let peak = -Infinity;
  for (const r of cumReturns) {
    peak = Math.max(peak, r);
    dd.push(+((r - peak).toFixed(2)));
  }
  return dd;
}

function generatePerfSeries(months) {
  const series = { portfolio: [0], spy: [0], agg: [0], blended: [0] };
  const monthlyVol = { portfolio: 0.028, spy: 0.045, agg: 0.014, blended: 0.030 };
  const monthlyMu  = { portfolio: 0.0075, spy: 0.010, agg: 0.002, blended: 0.007 };
  let seed = 42;
  function rand() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
  function randn() { const u1 = rand(), u2 = rand(); return Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2); }

  for (let i = 1; i <= months; i++) {
    const shock = randn();
    for (const key of Object.keys(series)) {
      const prev = series[key][i-1];
      const ret = monthlyMu[key] + monthlyVol[key] * (shock * 0.7 + randn() * 0.3);
      series[key].push(prev + (1 + prev/100) * ret * 100 / (1 + prev/100));
    }
  }
  // Normalize to cumulative %
  for (const key of Object.keys(series)) {
    let cum = 100;
    series[key] = series[key].map((_, i) => {
      if (i === 0) return 0;
      const r = (series[key][i] - series[key][i-1]);
      cum *= (1 + r/100);
      return +((cum - 100).toFixed(2));
    });
  }
  return series;
}

function generateLabels(months) {
  const labels = [];
  const start = new Date(2021, 0, 1);
  for (let i = 0; i <= months; i++) {
    const d = new Date(start);
    d.setMonth(d.getMonth() + i);
    labels.push(d.toLocaleDateString('en-US', { year: '2-digit', month: 'short' }));
  }
  return labels;
}
