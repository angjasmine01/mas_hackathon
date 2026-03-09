"""
60/40 Portfolio Dashboard — Streamlit app
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st

from portfolio_data import (
    ALL_HOLDINGS, EQUITY_HOLDINGS, BOND_HOLDINGS,
    EQUITY_TARGET, BOND_TARGET,
    BENCHMARKS,
    fetch_prices, compute_portfolio_returns,
    compute_benchmark_returns, nav_series,
    compute_all_kpis, current_drift,
    annualised_return, annualised_vol, max_drawdown,
    TRADING_DAYS,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="60/40 Portfolio Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("60/40 Dashboard")
    st.caption("Multi-asset portfolio monitor")
    st.divider()

    period = st.selectbox(
        "Lookback period",
        ["6mo", "1y", "2y", "3y", "5y"],
        index=2,
    )
    rf_rate = st.slider(
        "Risk-free rate (%)", min_value=0.0, max_value=8.0, value=4.5, step=0.25
    ) / 100
    primary_bm = st.selectbox(
        "Primary benchmark (for Beta / Alpha / TE)",
        list(BENCHMARKS.keys()),
        index=0,
    )
    show_bms = st.multiselect(
        "Benchmarks to plot",
        list(BENCHMARKS.keys()),
        default=["60/40 Blended", "S&P 500 (Equity BM)", "US Agg Bonds (Bond BM)"],
    )

    st.divider()
    st.markdown("**Portfolio Weights**")
    st.markdown(f"- Equities: **{EQUITY_TARGET:.0%}**")
    st.markdown(f"- Bonds: **{BOND_TARGET:.0%}**")
    st.markdown("""
---
**Equity Benchmarks**
| Benchmark | Purpose |
|---|---|
| SPY | US large cap (primary) |
| URTH | Global developed mkts |
| IWM | US small cap |
| VTV | Value tilt |

**Bond Benchmarks**
| Benchmark | Purpose |
|---|---|
| AGG | US Aggregate (primary) |
| IEF | Duration / rate risk |
| LQD | IG credit spread |
| TIP | Inflation breakeven |
""")

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

ALL_TICKERS = list(ALL_HOLDINGS.keys())
BM_TICKERS  = list({t for bm in BENCHMARKS.values() for t in bm["tickers"]})
FETCH_LIST  = list(set(ALL_TICKERS + BM_TICKERS))


@st.cache_data(ttl=3600, show_spinner="Fetching market data…")
def load_data(tickers, period):
    return fetch_prices(tickers, period=period)


prices = load_data(FETCH_LIST, period)

port_ret  = compute_portfolio_returns(prices)
port_nav  = nav_series(port_ret)

# Build benchmark return series
bm_returns = {}
for name, meta in BENCHMARKS.items():
    bm_returns[name] = compute_benchmark_returns(prices, meta["tickers"])

primary_bm_ret = bm_returns[primary_bm]
kpis = compute_all_kpis(port_ret, primary_bm_ret, rf=rf_rate)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.title("60 / 40 Portfolio Dashboard")
st.caption(
    f"Equities 60% · Bonds 40% · Lookback: {period} · "
    f"Risk-free rate: {rf_rate:.2%} · Benchmark: {primary_bm}"
)
st.divider()

# ---------------------------------------------------------------------------
# Row 1 — KPI cards
# ---------------------------------------------------------------------------

def fmt_pct(v, decimals=1):
    return f"{v*100:+.{decimals}f}%" if not np.isnan(v) else "N/A"

def fmt_val(v, decimals=2):
    return f"{v:.{decimals}f}" if not np.isnan(v) else "N/A"


kpi_labels = [
    ("Total Return",      fmt_pct(kpis["Total Return"]),     "Cumulative portfolio return"),
    ("Ann. Return",       fmt_pct(kpis["Ann. Return"]),      "Annualised geometric return"),
    ("Ann. Volatility",   fmt_pct(kpis["Ann. Volatility"]),  "Annualised standard deviation"),
    ("Max Drawdown",      fmt_pct(kpis["Max Drawdown"]),     "Peak-to-trough decline"),
    ("Sharpe Ratio",      fmt_val(kpis["Sharpe Ratio"]),     f"Return / risk (rf={rf_rate:.2%})"),
    ("Sortino Ratio",     fmt_val(kpis["Sortino Ratio"]),    "Return / downside risk"),
    ("Calmar Ratio",      fmt_val(kpis["Calmar Ratio"]),     "Ann. Return / |Max Drawdown|"),
    ("Beta",              fmt_val(kpis["Beta"]),             f"vs {primary_bm}"),
    ("Alpha (Ann.)",      fmt_pct(kpis["Alpha (Ann.)"]),     f"vs {primary_bm}"),
    ("Tracking Error",    fmt_pct(kpis["Tracking Error"]),   f"vs {primary_bm}"),
    ("Info. Ratio",       fmt_val(kpis["Information Ratio"]),"Active return / TE"),
    ("VaR 95% (1-day)",   fmt_pct(kpis["VaR 95% (1-day)"]), "Historical 1-day 95% VaR"),
]

cols = st.columns(4)
for i, (label, value, tip) in enumerate(kpi_labels):
    with cols[i % 4]:
        st.metric(label=label, value=value, help=tip)

st.divider()

# ---------------------------------------------------------------------------
# Row 2 — NAV chart + Allocation donut
# ---------------------------------------------------------------------------

col_nav, col_alloc = st.columns([3, 1])

with col_nav:
    st.subheader("Cumulative Performance vs Benchmarks")

    fig_nav = go.Figure()
    fig_nav.add_trace(go.Scatter(
        x=port_nav.index, y=port_nav.values,
        name="Portfolio (60/40)",
        line=dict(color="#1f77b4", width=2.5),
        hovertemplate="%{x|%b %d %Y}<br>NAV: %{y:.2f}<extra></extra>",
    ))

    for bm_name in show_bms:
        bm_ret  = bm_returns[bm_name]
        bm_nav  = nav_series(bm_ret)
        fig_nav.add_trace(go.Scatter(
            x=bm_nav.index, y=bm_nav.values,
            name=bm_name,
            line=dict(color=BENCHMARKS[bm_name]["color"], width=1.5, dash="dash"),
            hovertemplate="%{x|%b %d %Y}<br>NAV: %{y:.2f}<extra></extra>",
        ))

    fig_nav.update_layout(
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        yaxis_title="NAV (base = 100)",
        margin=dict(l=0, r=0, t=30, b=0),
        hovermode="x unified",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig_nav.update_xaxes(showgrid=False)
    fig_nav.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig_nav, use_container_width=True)

with col_alloc:
    st.subheader("Allocation")

    # Top-level donut: Equity vs Bond
    eq_labels = [f"{t}\n({v['weight']:.0%})" for t, v in EQUITY_HOLDINGS.items()]
    eq_values = [v["weight"] for v in EQUITY_HOLDINGS.values()]
    bd_labels = [f"{t}\n({v['weight']:.0%})" for t, v in BOND_HOLDINGS.items()]
    bd_values = [v["weight"] for v in BOND_HOLDINGS.values()]

    fig_donut = go.Figure(data=[
        go.Pie(
            labels=["Equities (60%)", "Bonds (40%)"],
            values=[EQUITY_TARGET, BOND_TARGET],
            hole=0.55,
            marker_colors=["#1f77b4", "#ff7f0e"],
            textinfo="label+percent",
            domain={"x": [0, 1], "y": [0, 1]},
            showlegend=False,
        ),
    ])
    fig_donut.update_layout(
        height=320,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_donut, use_container_width=True)

    # Holding breakdown table
    rows = []
    for t, m in ALL_HOLDINGS.items():
        rows.append({"Ticker": t, "Target": f"{m['weight']:.0%}", "Class": m["asset_class"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Row 3 — Rolling metrics
# ---------------------------------------------------------------------------

st.subheader("Rolling Risk Metrics")

roll_col1, roll_col2 = st.columns(2)

WINDOWS = [21, 63, 126]  # ~1, 3, 6 months

with roll_col1:
    fig_vol = go.Figure()
    for w in WINDOWS:
        roll_vol = port_ret.rolling(w).std() * np.sqrt(TRADING_DAYS)
        fig_vol.add_trace(go.Scatter(
            x=roll_vol.index, y=roll_vol * 100,
            name=f"{w}d", mode="lines",
            hovertemplate="%{x|%b %Y}<br>Vol: %{y:.1f}%<extra></extra>",
        ))
    fig_vol.update_layout(
        title="Rolling Volatility (%)",
        height=280,
        yaxis_title="Annualised Vol (%)",
        legend=dict(orientation="h"),
        margin=dict(l=0, r=0, t=40, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig_vol.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig_vol, use_container_width=True)

with roll_col2:
    fig_sr = go.Figure()
    for w in WINDOWS:
        daily_rf   = rf_rate / TRADING_DAYS
        roll_exc   = (port_ret - daily_rf).rolling(w)
        roll_sharpe = roll_exc.mean() / roll_exc.std() * np.sqrt(TRADING_DAYS)
        fig_sr.add_trace(go.Scatter(
            x=roll_sharpe.index, y=roll_sharpe,
            name=f"{w}d", mode="lines",
            hovertemplate="%{x|%b %Y}<br>Sharpe: %{y:.2f}<extra></extra>",
        ))
    fig_sr.add_hline(y=0, line_dash="dash", line_color="red", opacity=0.5)
    fig_sr.update_layout(
        title="Rolling Sharpe Ratio",
        height=280,
        yaxis_title="Sharpe",
        legend=dict(orientation="h"),
        margin=dict(l=0, r=0, t=40, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig_sr.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig_sr, use_container_width=True)

# ---------------------------------------------------------------------------
# Row 4 — Drawdown + Monthly returns heatmap
# ---------------------------------------------------------------------------

st.subheader("Drawdown & Monthly Returns")

dd_col, hm_col = st.columns([2, 1])

with dd_col:
    cum      = (1 + port_ret).cumprod()
    peak     = cum.cummax()
    drawdown = (cum - peak) / peak * 100

    fig_dd = go.Figure()
    fig_dd.add_trace(go.Scatter(
        x=drawdown.index, y=drawdown.values,
        fill="tozeroy", fillcolor="rgba(239,85,59,0.2)",
        line=dict(color="#EF553B", width=1),
        name="Drawdown",
        hovertemplate="%{x|%b %d %Y}<br>DD: %{y:.2f}%<extra></extra>",
    ))
    fig_dd.update_layout(
        title="Portfolio Drawdown (%)",
        height=280,
        yaxis_title="Drawdown (%)",
        margin=dict(l=0, r=0, t=40, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    fig_dd.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig_dd, use_container_width=True)

with hm_col:
    # Monthly returns heatmap
    monthly = (
        port_ret
        .resample("ME")
        .apply(lambda r: (1 + r).prod() - 1)
        .rename("ret")
    )
    monthly_df              = monthly.reset_index()
    monthly_df.columns      = ["date", "ret"]
    monthly_df["Year"]      = monthly_df["date"].dt.year
    monthly_df["Month"]     = monthly_df["date"].dt.strftime("%b")
    pivot = monthly_df.pivot_table(index="Year", columns="Month", values="ret")
    month_order = ["Jan","Feb","Mar","Apr","May","Jun",
                   "Jul","Aug","Sep","Oct","Nov","Dec"]
    pivot = pivot.reindex(columns=[m for m in month_order if m in pivot.columns])

    fig_hm = go.Figure(data=go.Heatmap(
        z=pivot.values * 100,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        colorscale="RdYlGn",
        zmid=0,
        text=[[f"{v:.1f}%" if not np.isnan(v) else "" for v in row]
              for row in pivot.values * 100],
        texttemplate="%{text}",
        textfont={"size": 9},
        hovertemplate="Year: %{y}<br>Month: %{x}<br>Return: %{z:.2f}%<extra></extra>",
        showscale=False,
    ))
    fig_hm.update_layout(
        title="Monthly Returns (%)",
        height=280,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_hm, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Row 5 — Benchmark comparison table
# ---------------------------------------------------------------------------

st.subheader("Benchmark Scorecard")

bm_rows = []
for bm_name, bm_meta in BENCHMARKS.items():
    bm_ret = bm_returns[bm_name]
    bm_rows.append({
        "Benchmark":      bm_name,
        "Description":    bm_meta["description"],
        "Total Return":   fmt_pct((1 + bm_ret).prod() - 1),
        "Ann. Return":    fmt_pct(annualised_return(bm_ret)),
        "Volatility":     fmt_pct(annualised_vol(bm_ret)),
        "Max Drawdown":   fmt_pct(max_drawdown(bm_ret)),
    })

port_row = {
    "Benchmark":    "★ Portfolio (60/40)",
    "Description":  "Active 60/40 allocation",
    "Total Return": fmt_pct(kpis["Total Return"]),
    "Ann. Return":  fmt_pct(kpis["Ann. Return"]),
    "Volatility":   fmt_pct(kpis["Ann. Volatility"]),
    "Max Drawdown": fmt_pct(kpis["Max Drawdown"]),
}

scorecard_df = pd.DataFrame([port_row] + bm_rows)
st.dataframe(scorecard_df, hide_index=True, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Row 6 — Correlation matrix + Return distribution
# ---------------------------------------------------------------------------

st.subheader("Correlations & Return Distribution")

corr_col, dist_col = st.columns([1, 1])

with corr_col:
    all_ret = pd.DataFrame({"Portfolio": port_ret})
    for bm_name in BENCHMARKS:
        all_ret[bm_name] = bm_returns[bm_name]
    corr = all_ret.corr()

    fig_corr = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.index.tolist(),
        colorscale="RdBu",
        zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in row] for row in corr.values],
        texttemplate="%{text}",
        textfont={"size": 9},
        showscale=True,
    ))
    fig_corr.update_layout(
        title="Return Correlations",
        height=320,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickangle=-30),
    )
    st.plotly_chart(fig_corr, use_container_width=True)

with dist_col:
    fig_dist = go.Figure()
    fig_dist.add_trace(go.Histogram(
        x=port_ret * 100,
        nbinsx=60,
        name="Portfolio",
        marker_color="#1f77b4",
        opacity=0.75,
        hovertemplate="Return: %{x:.2f}%<br>Count: %{y}<extra></extra>",
    ))
    var_95 = kpis["VaR 95% (1-day)"] * 100
    fig_dist.add_vline(x=var_95, line_dash="dash", line_color="red",
                       annotation_text=f"VaR 95%: {var_95:.2f}%",
                       annotation_position="top right")
    fig_dist.update_layout(
        title="Daily Return Distribution",
        xaxis_title="Daily Return (%)",
        yaxis_title="Frequency",
        height=320,
        margin=dict(l=0, r=0, t=40, b=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    fig_dist.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig_dist, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Row 7 — KPI reference guide
# ---------------------------------------------------------------------------

with st.expander("KPI Reference Guide", expanded=False):
    st.markdown("""
### Key Performance Indicators

| KPI | Formula | What it tells you |
|-----|---------|-------------------|
| **Total Return** | (End NAV / Start NAV) - 1 | Gross profit/loss over the period |
| **Ann. Return** | (1 + Total Return)^(252/n) - 1 | Standardised yearly return |
| **Ann. Volatility** | Std(daily ret) × √252 | Magnitude of return swings |
| **Sharpe Ratio** | (Ann. Return - Rf) / Ann. Vol | Risk-adjusted return per unit of total risk |
| **Sortino Ratio** | (Ann. Return - Rf) / Downside Vol | Penalises only downside volatility |
| **Calmar Ratio** | Ann. Return / |Max Drawdown| | Return earned per unit of worst loss |
| **Max Drawdown** | max[(Peak - Trough) / Peak] | Worst peak-to-trough decline |
| **Beta** | Cov(port, bm) / Var(bm) | Sensitivity to benchmark moves |
| **Alpha (Ann.)** | Ann. excess return above CAPM expectation | Manager skill / structural edge |
| **Tracking Error** | Std(port - bm) × √252 | How closely the portfolio hugs the benchmark |
| **Information Ratio** | Active Return / Tracking Error | Active return per unit of active risk |
| **VaR 95% (1-day)** | 5th percentile of daily returns | Worst expected 1-day loss on 95% of days |

### Benchmark Guide

#### Equity Benchmarks
| Benchmark | Ticker | Use case |
|-----------|--------|----------|
| S&P 500 | SPY | US large cap core — most common equity yardstick |
| MSCI World | URTH | Global developed markets — for internationally diversified books |
| Russell 2000 | IWM | US small cap exposure |
| MSCI EM | EEM | Emerging markets allocation |

#### Bond Benchmarks
| Benchmark | Ticker | Use case |
|-----------|--------|----------|
| Bloomberg US Agg | AGG | Broad US IG fixed income — primary bond benchmark |
| 7-10yr Treasury | IEF | Duration / interest rate sensitivity |
| IG Corporate | LQD | Credit spread contribution |
| TIPS | TIP | Inflation-adjusted real return baseline |
| US Agg + Global | BND / BNDX | Total bond market incl. global ex-US |

### Rebalancing Signals
- **Drift > ±5 pp** from target weight → trigger rebalance review
- **Correlation** between equity and bond leg → should be negative or near zero for diversification benefit
- **Duration** of bond sleeve → monitor vs rate environment (short dur in rising rate regime)
""")

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------

st.caption(
    "Data sourced from Yahoo Finance via yfinance. Past performance does not guarantee future results. "
    "For informational purposes only — not investment advice."
)
