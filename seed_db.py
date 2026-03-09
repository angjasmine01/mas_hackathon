"""
Seed script: creates portfolio.db with all dashboard data.
Run once: python seed_db.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "portfolio.db")

def create_tables(cur):
    cur.executescript("""
        DROP TABLE IF EXISTS portfolio;
        DROP TABLE IF EXISTS benchmarks;
        DROP TABLE IF EXISTS returns;
        DROP TABLE IF EXISTS risk_metrics;
        DROP TABLE IF EXISTS monthly_returns;

        CREATE TABLE portfolio (
            id              INTEGER PRIMARY KEY DEFAULT 1,
            total_value     REAL NOT NULL,
            initial_value   REAL NOT NULL,
            inception_date  TEXT NOT NULL,
            equity_weight   REAL NOT NULL,
            equity_target   REAL NOT NULL,
            equity_ytd_return REAL NOT NULL,
            equity_yield    REAL NOT NULL,
            bonds_weight    REAL NOT NULL,
            bonds_target    REAL NOT NULL,
            bonds_ytd_return REAL NOT NULL,
            bonds_yield     REAL NOT NULL
        );

        CREATE TABLE benchmarks (
            key    TEXT PRIMARY KEY,
            name   TEXT NOT NULL,
            ticker TEXT,
            color  TEXT NOT NULL
        );

        CREATE TABLE returns (
            key  TEXT PRIMARY KEY,
            mtd  REAL NOT NULL,
            ytd  REAL NOT NULL,
            y1   REAL NOT NULL,
            y3   REAL NOT NULL,
            y5   REAL NOT NULL,
            si   REAL NOT NULL
        );

        CREATE TABLE risk_metrics (
            key       TEXT PRIMARY KEY,
            vol       REAL NOT NULL,
            sharpe    REAL NOT NULL,
            sortino   REAL NOT NULL,
            max_dd    REAL NOT NULL,
            beta      REAL NOT NULL,
            alpha     REAL NOT NULL,
            track_err REAL NOT NULL,
            calmar    REAL NOT NULL
        );

        CREATE TABLE monthly_returns (
            year       INTEGER NOT NULL,
            month      INTEGER NOT NULL,
            return_pct REAL NOT NULL,
            PRIMARY KEY (year, month)
        );
    """)


def seed_data(cur):
    # Portfolio
    cur.execute("""
        INSERT INTO portfolio VALUES (
            1, 1247830, 1000000, '2021-01-01',
            0.628, 0.60, 12.4, 1.45,
            0.372, 0.40, 2.1, 4.32
        )
    """)

    # Benchmarks
    benchmarks = [
        ("portfolio", "Portfolio",   None,         "#6366f1"),
        ("spy",       "S&P 500",    "SPY",        "#3b82f6"),
        ("agg",       "US Agg Bond","AGG",        "#06b6d4"),
        ("blended",   "60/40 Blend","60 SPY/40 AGG","#f59e0b"),
    ]
    cur.executemany("INSERT INTO benchmarks VALUES (?, ?, ?, ?)", benchmarks)

    # Returns
    returns = [
        ("portfolio", 1.2, 8.7, 14.2, 8.9, 9.1, 9.4),
        ("spy",       1.5, 10.8, 18.3, 11.2, 12.4, 13.1),
        ("agg",       0.3, 1.8, 4.2, -0.8, 1.2, 1.5),
        ("blended",   1.0, 7.2, 12.6, 6.4, 7.9, 8.4),
    ]
    cur.executemany("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, ?)", returns)

    # Risk metrics
    risk = [
        ("portfolio", 10.2, 0.87, 1.12, -14.8, 0.62, 1.8, 2.1, 0.64),
        ("spy",       16.8, 0.73, 0.95, -23.9, 1.00, 0.0, 0.0, 0.52),
        ("agg",        5.4, 0.22, 0.28, -17.2, 0.05, 0.0, 0.0, 0.09),
        ("blended",   10.8, 0.73, 0.91, -16.2, 0.60, 0.0, 0.0, 0.49),
    ]
    cur.executemany("INSERT INTO risk_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", risk)

    # Monthly returns (year, month 1-12, return_pct)
    monthly_data = [
        (2021, [0.8, -1.2, 2.5, 1.8, 0.3, -0.5, 1.2, 2.1, -1.8, 3.2, -0.4, 1.5]),
        (2022, [-2.3, -1.5, 1.2, -3.1, 0.5, -2.8, 3.5, -1.2, -3.2, 2.8, 1.9, -0.5]),
        (2023, [3.2, -0.8, 1.5, 0.9, -0.3, 2.1, 1.8, -1.5, -2.1, 0.7, 4.2, 2.3]),
        (2024, [0.5, 2.8, 1.2, -1.5, 2.3, 1.8, 0.9, -0.3, 1.5, -0.8, 3.1, 1.2]),
        (2025, [1.8, -0.5, 0.3, 2.5, 1.2, -1.8, 3.2, 0.8, -0.5, 2.1, 1.5, 0.9]),
        (2026, [2.1, 1.8, 1.2, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    ]
    rows = []
    for year, returns_list in monthly_data:
        for month_idx, ret in enumerate(returns_list):
            rows.append((year, month_idx + 1, ret))
    cur.executemany("INSERT INTO monthly_returns VALUES (?, ?, ?)", rows)


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    create_tables(cur)
    seed_data(cur)
    conn.commit()

    # Verify
    tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    print(f"Created {DB_PATH}")
    print(f"Tables: {[t[0] for t in tables]}")
    for t in tables:
        count = cur.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
        print(f"  {t[0]}: {count} rows")

    conn.close()
    print("Done!")


if __name__ == "__main__":
    main()
