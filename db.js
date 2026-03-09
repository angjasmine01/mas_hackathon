/**
 * db.js — Loads portfolio.db via sql.js (in-browser SQLite)
 * and populates the global variables the dashboard expects.
 *
 * Globals set: PORTFOLIO, BENCHMARKS, RETURNS, RISK,
 *              MONTHLY_RETURNS, YEARS, MONTHS, PERIOD_MAP
 */

// These will be populated after loadDatabase() resolves
var PORTFOLIO, BENCHMARKS, RETURNS, RISK, MONTHLY_RETURNS, YEARS, MONTHS, PERIOD_MAP;

async function loadDatabase() {
  // Initialize sql.js with WASM
  const SQL = await initSqlJs({
    locateFile: file => `https://cdnjs.cloudflare.com/ajax/libs/sql.js/1.11.0/${file}`
  });

  // Fetch the .db file
  const response = await fetch('portfolio.db');
  const buffer = await response.arrayBuffer();
  const db = new SQL.Database(new Uint8Array(buffer));

  // ── Query: Portfolio ──
  const pRow = db.exec("SELECT * FROM portfolio")[0].values[0];
  PORTFOLIO = {
    totalValue:    pRow[1],
    initialValue:  pRow[2],
    inceptionDate: pRow[3],
    equity: { weight: pRow[4], targetWeight: pRow[5], ytdReturn: pRow[6], yield: pRow[7] },
    bonds:  { weight: pRow[8], targetWeight: pRow[9], ytdReturn: pRow[10], yield: pRow[11] },
  };

  // ── Query: Benchmarks ──
  BENCHMARKS = {};
  const bRows = db.exec("SELECT key, name, ticker, color FROM benchmarks")[0].values;
  for (const [key, name, ticker, color] of bRows) {
    BENCHMARKS[key] = { name, ticker, color };
  }

  // ── Query: Returns ──
  RETURNS = {};
  const rRows = db.exec("SELECT key, mtd, ytd, y1, y3, y5, si FROM returns")[0].values;
  for (const [key, mtd, ytd, y1, y3, y5, si] of rRows) {
    RETURNS[key] = { mtd, ytd, '1y': y1, '3y': y3, '5y': y5, si };
  }

  // ── Query: Risk Metrics ──
  RISK = {};
  const rkRows = db.exec("SELECT key, vol, sharpe, sortino, max_dd, beta, alpha, track_err, calmar FROM risk_metrics")[0].values;
  for (const [key, vol, sharpe, sortino, maxDD, beta, alpha, trackErr, calmar] of rkRows) {
    RISK[key] = { vol, sharpe, sortino, maxDD, beta, alpha, trackErr, calmar };
  }

  // ── Query: Monthly Returns ──
  const mRows = db.exec("SELECT year, month, return_pct FROM monthly_returns ORDER BY year, month")[0].values;

  // Build YEARS list from distinct years
  const yearSet = new Set();
  for (const [year] of mRows) yearSet.add(year);
  YEARS = [...yearSet].sort();

  // Build 2D array [yearIndex][monthIndex]
  MONTHLY_RETURNS = YEARS.map(yr => {
    const row = new Array(12).fill(0);
    for (const [y, m, ret] of mRows) {
      if (y === yr) row[m - 1] = ret;
    }
    return row;
  });

  // Static constants
  MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  PERIOD_MAP = { '1Y': 12, '3Y': 36, '5Y': 60, 'ALL': 62 };

  db.close();
  return { PORTFOLIO, BENCHMARKS, RETURNS, RISK, MONTHLY_RETURNS, YEARS, MONTHS, PERIOD_MAP };
}
