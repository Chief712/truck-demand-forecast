## pulling the data back out of SQL, check quality, explore, save a clean CSV.
## Input : truck.db (made by load_to_sql.py)
## Output: truck_clean.csv, charts/full_history.png, charts/since_2000.png
## Run   : py clean_explore.py
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

DB_PATH = Path("truck.db")
OUT_CSV = Path("truck_clean.csv")
CHART_DIR = Path("charts")

# Approximate US recession months (NBER). Used only to shade the charts.
RECESSIONS = [("1973-11", "1975-03"), ("1980-01", "1980-07"), ("1981-07", "1982-11"),
              ("1990-07", "1991-03"), ("2001-03", "2001-11"), ("2007-12", "2009-06"),
              ("2020-02", "2020-04")]


def load_from_sql() -> pd.DataFrame:
    if not DB_PATH.exists():
        sys.exit("truck.db not found. Run load_to_sql.py first.")
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT date, sales_thousands FROM truck_sales ORDER BY date", conn)
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    print("=== DATA QUALITY ===")
    print(f"Rows: {len(df)}  |  {df.index.min():%Y-%m} to {df.index.max():%Y-%m}")

    dupes = df.index.duplicated().sum()
    print(f"Duplicate months: {dupes}")
    df = df[~df.index.duplicated(keep="last")]

    full = pd.date_range(df.index.min(), df.index.max(), freq="MS")
    gaps = full.difference(df.index)
    print(f"Missing months in the calendar: {len(gaps)}")
    df = df.reindex(full)
    df.index.name = "date"

    n_missing = int(df["sales_thousands"].isna().sum())
    print(f"Missing values: {n_missing}")
    if n_missing:
        # Fill short gaps by interpolating between neighbours, and say so.
        df["sales_thousands"] = df["sales_thousands"].interpolate(limit=2)
        print(f"  After interpolating gaps of up to 2 months: {int(df['sales_thousands'].isna().sum())} left")
        df = df.dropna()

    # Any month that moves more than 40% from the one before is worth a look.
    jump = df["sales_thousands"].pct_change().abs()
    big = jump[jump > 0.40]
    print(f"Months that moved >40% vs. the prior month: {len(big)}")
    if len(big):
        print(big.round(2).to_string())
    return df


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    s = df["sales_thousands"]
    df["year"] = df.index.year
    df["month"] = df.index.month
    df["lag_1"] = s.shift(1)
    df["lag_12"] = s.shift(12)
    df["rolling_12m_mean"] = s.rolling(12).mean()
    df["yoy_pct"] = (s / s.shift(12) - 1) * 100
    return df


def basic_stats(df: pd.DataFrame) -> None:
    s = df["sales_thousands"]
    print("\n=== BASIC STATS ===")
    print(s.describe().round(1).to_string())
    print(f"\nAutocorrelation, lag 1 : {s.autocorr(1):.3f}  (high = this month looks like last month)")
    print(f"Autocorrelation, lag 12: {s.autocorr(12):.3f}  (same month last year)")
    # The series is already seasonally adjusted, so month-of-year should matter little.
    by_month = (s / s.rolling(12, center=True).mean()).groupby(df.index.month).mean()
    print(f"Spread of month-of-year effect: {by_month.min():.3f} to {by_month.max():.3f}  (1.000 = no seasonality)")


def shade(ax, start_limit=None):
    for a, b in RECESSIONS:
        if start_limit and pd.Timestamp(b) < pd.Timestamp(start_limit):
            continue
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="grey", alpha=0.2, lw=0)


def make_charts(df: pd.DataFrame) -> None:
    CHART_DIR.mkdir(exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df.index, df["sales_thousands"], lw=0.8, color="#1f3a5f")
    shade(ax)
    ax.set_title("US heavy-truck retail sales, 1967-present (grey = recessions)")
    ax.set_ylabel("Thousand units, annualized rate")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "full_history.png", dpi=150)
    plt.close(fig)

    recent = df.loc["2000":]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(recent.index, recent["sales_thousands"], lw=0.8, color="#7a8fa6", label="Monthly")
    ax.plot(recent.index, recent["rolling_12m_mean"], lw=2, color="#1f3a5f", label="12-month average")
    shade(ax, "2000-01")
    ax.set_xlim(recent.index.min(), recent.index.max())
    ax.set_title("Since 2000: monthly vs. 12-month average")
    ax.set_ylabel("Thousand units, annualized rate")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "since_2000.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved charts to {CHART_DIR}/")


def main() -> None:
    df = load_from_sql()
    df = quality_report(df)
    df = add_features(df)
    basic_stats(df)
    make_charts(df)
    df.to_csv(OUT_CSV)
    print(f"Saved {len(df)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
