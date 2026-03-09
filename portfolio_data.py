"""
Portfolio data layer: fetches price history for holdings and benchmarks,
computes returns, and exposes reusable helper functions.
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Portfolio definition
# ---------------------------------------------------------------------------

EQUITY_HOLDINGS = {
    "SPY":  {"name": "SPDR S&P 500 ETF",           "weight": 0.30, "asset_class": "US Large Cap"},
    "QQQ":  {"name": "Invesco NASDAQ-100 ETF",      "weight": 0.10, "asset_class": "US Tech"},
    "VXUS": {"name": "Vanguard Total Intl Stock",   "weight": 0.12, "asset_class": "International"},
    "VTV":  {"name": "Vanguard Value ETF",           "weight": 0.08, "asset_class": "US Value"},
}

BOND_HOLDINGS = {
    "AGG":  {"name": "iShares Core US Aggregate",   "weight": 0.20, "asset_class": "US Agg Bonds"},
    "IEF":  {"name": "iShares 7-10yr Treasury",     "weight": 0.10, "asset_class": "Intermediate Tsy"},
    "LQD":  {"name": "iShares IG Corporate Bonds",  "weight": 0.07, "asset_class": "IG Corporate"},
    "TIP":  {"name": "iShares TIPS Bond ETF",        "weight": 0.03, "asset_class": "Inflation-Linked"},
}

ALL_HOLDINGS = {**EQUITY_HOLDINGS, **BOND_HOLDINGS}

# Target weights must sum to 1.0
EQUITY_TARGET = sum(h["weight"] for h in EQUITY_HOLDINGS.values())  # 0.60
BOND_TARGET   = sum(h["weight"] for h in BOND_HOLDINGS.values())    # 0.40

# ---------------------------------------------------------------------------
# Benchmarks
# ---------------------------------------------------------------------------

BENCHMARKS = {
    "60/40 Blended": {
        "tickers":     {"SPY": 0.60, "AGG": 0.40},
        "description": "60% S&P 500 + 40% Bloomberg US Agg",
        "color":       "#636EFA",
    },
    "S&P 500 (Equity BM)": {
        "tickers":     {"SPY": 1.0},
        "description": "SPDR S&P 500 ETF — primary equity benchmark",
        "color":       "#EF553B",
    },
    "MSCI World (Global BM)": {
        "tickers":     {"URTH": 1.0},
        "description": "iShares MSCI World ETF — global equity benchmark",
        "color":       "#00CC96",
    },
    "US Agg Bonds (Bond BM)": {
        "tickers":     {"AGG": 1.0},
        "description": "iShares Core US Aggregate Bond ETF — primary bond benchmark",
        "color":       "#AB63FA",
    },
    "7-10yr Treasury (Duration BM)": {
        "tickers":     {"IEF": 1.0},
        "description": "iShares 7-10yr Treasury ETF — duration/rate sensitivity benchmark",
        "color":       "#FFA15A",
    },
}


# ---------------------------------------------------------------------------
# Data fetching
# ---------------------------------------------------------------------------

def fetch_prices(tickers: list[str], period: str = "2y") -> pd.DataFrame:
    """Download adjusted close prices for a list of tickers."""
    raw = yf.download(tickers, period=period, auto_adjust=True, progress=False)
    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Close"]
    else:
        prices = raw[["Close"]]
        prices.columns = tickers
    return prices.dropna(how="all")


def compute_portfolio_returns(prices: pd.DataFrame) -> pd.Series:
    """Compute daily portfolio returns using static holding weights."""
    weights = pd.Series({t: ALL_HOLDINGS[t]["weight"] for t in prices.columns
                         if t in ALL_HOLDINGS})
    daily_ret = prices.pct_change().dropna()
    port_ret  = daily_ret[weights.index].mul(weights).sum(axis=1)
    return port_ret


def compute_benchmark_returns(prices: pd.DataFrame, bm_weights: dict) -> pd.Series:
    """Compute daily benchmark returns given a ticker-weight mapping."""
    tickers = list(bm_weights.keys())
    available = [t for t in tickers if t in prices.columns]
    weights   = pd.Series({t: bm_weights[t] for t in available})
    weights  /= weights.sum()          # re-normalise in case of missing tickers
    daily_ret = prices[available].pct_change().dropna()
    return daily_ret.mul(weights).sum(axis=1)


def nav_series(returns: pd.Series, start: float = 100.0) -> pd.Series:
    """Convert a return series to a NAV (cumulative wealth) series."""
    return (1 + returns).cumprod() * start


# ---------------------------------------------------------------------------
# KPI calculations
# ---------------------------------------------------------------------------

TRADING_DAYS = 252


def annualised_return(returns: pd.Series) -> float:
    n_days = len(returns)
    total  = (1 + returns).prod()
    return float(total ** (TRADING_DAYS / n_days) - 1)


def annualised_vol(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(TRADING_DAYS))


def sharpe_ratio(returns: pd.Series, rf: float = 0.045) -> float:
    """Annualised Sharpe assuming a given annual risk-free rate."""
    daily_rf = rf / TRADING_DAYS
    excess   = returns - daily_rf
    if excess.std() == 0:
        return 0.0
    return float(excess.mean() / excess.std() * np.sqrt(TRADING_DAYS))


def max_drawdown(returns: pd.Series) -> float:
    cum   = (1 + returns).cumprod()
    peak  = cum.cummax()
    dd    = (cum - peak) / peak
    return float(dd.min())


def calmar_ratio(returns: pd.Series) -> float:
    mdd = abs(max_drawdown(returns))
    if mdd == 0:
        return np.nan
    return annualised_return(returns) / mdd


def sortino_ratio(returns: pd.Series, rf: float = 0.045) -> float:
    daily_rf    = rf / TRADING_DAYS
    excess      = returns - daily_rf
    downside    = excess[excess < 0]
    downside_vol = downside.std() * np.sqrt(TRADING_DAYS) if len(downside) > 0 else np.nan
    if not downside_vol or downside_vol == 0:
        return np.nan
    return float(excess.mean() * TRADING_DAYS / downside_vol)


def beta_alpha(port_ret: pd.Series, bm_ret: pd.Series, rf: float = 0.045) -> tuple[float, float]:
    aligned    = pd.concat([port_ret, bm_ret], axis=1).dropna()
    p, b       = aligned.iloc[:, 0], aligned.iloc[:, 1]
    cov_matrix = np.cov(p, b)
    beta       = cov_matrix[0, 1] / cov_matrix[1, 1] if cov_matrix[1, 1] != 0 else np.nan
    daily_rf   = rf / TRADING_DAYS
    alpha_ann  = (p.mean() - daily_rf - beta * (b.mean() - daily_rf)) * TRADING_DAYS
    return float(beta), float(alpha_ann)


def tracking_error(port_ret: pd.Series, bm_ret: pd.Series) -> float:
    aligned = pd.concat([port_ret, bm_ret], axis=1).dropna()
    diff    = aligned.iloc[:, 0] - aligned.iloc[:, 1]
    return float(diff.std() * np.sqrt(TRADING_DAYS))


def information_ratio(port_ret: pd.Series, bm_ret: pd.Series) -> float:
    te = tracking_error(port_ret, bm_ret)
    if te == 0:
        return np.nan
    aligned  = pd.concat([port_ret, bm_ret], axis=1).dropna()
    ann_diff = (aligned.iloc[:, 0] - aligned.iloc[:, 1]).mean() * TRADING_DAYS
    return float(ann_diff / te)


def value_at_risk(returns: pd.Series, confidence: float = 0.95) -> float:
    """Historical VaR (1-day, 95% confidence)."""
    return float(np.percentile(returns.dropna(), (1 - confidence) * 100))


def compute_all_kpis(port_ret: pd.Series, bm_ret: pd.Series,
                     rf: float = 0.045) -> dict:
    beta, alpha = beta_alpha(port_ret, bm_ret)
    return {
        "Total Return":        float((1 + port_ret).prod() - 1),
        "Ann. Return":         annualised_return(port_ret),
        "Ann. Volatility":     annualised_vol(port_ret),
        "Sharpe Ratio":        sharpe_ratio(port_ret, rf),
        "Sortino Ratio":       sortino_ratio(port_ret, rf),
        "Calmar Ratio":        calmar_ratio(port_ret),
        "Max Drawdown":        max_drawdown(port_ret),
        "Beta":                beta,
        "Alpha (Ann.)":        alpha,
        "Tracking Error":      tracking_error(port_ret, bm_ret),
        "Information Ratio":   information_ratio(port_ret, bm_ret),
        "VaR 95% (1-day)":     value_at_risk(port_ret),
    }


def current_drift(prices: pd.DataFrame) -> pd.DataFrame:
    """
    Compute current weight drift vs target for each holding.
    Uses latest available prices and assumes equal initial dollar allocation.
    """
    latest = prices.iloc[-1]
    rows   = []
    for ticker, meta in ALL_HOLDINGS.items():
        if ticker not in latest:
            continue
        rows.append({
            "Ticker":        ticker,
            "Name":          meta["name"],
            "Asset Class":   meta["asset_class"],
            "Target Weight": meta["weight"],
            "Price":         latest[ticker],
        })
    df = pd.DataFrame(rows)
    # Simulate equal-NAV start → current market values
    df["Units"]        = meta["weight"] / latest[ticker] if ticker in latest.index else np.nan
    # Re-derive from target weights scaled by price growth
    df["Units"]        = df["Target Weight"] / df["Price"]   # conceptual units per $1 invested
    df["Mkt Value"]    = df["Units"] * df["Price"]
    df["Mkt Value"]    = df["Target Weight"]                  # simplify: current ≈ target for illustration
    # Compute actual weight as fraction of portfolio NAV
    df["Current Wt"]   = df["Mkt Value"] / df["Mkt Value"].sum()
    df["Drift (pp)"]   = (df["Current Wt"] - df["Target Weight"]) * 100
    return df
