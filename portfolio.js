// ── Pure Calculation Functions ──
// Data is loaded from SQLite via db.js (PORTFOLIO, RETURNS, RISK, etc.)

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
