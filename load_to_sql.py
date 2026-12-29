## load the FRED heavy-truck sales CSV into SQLite and run SQL queries.

## Input : data/HTRUCKSSAAR.csv  (downloaded from fred.stlouisfed.org)
## Output: truck.db  (table: truck_sales)
## Run   : py load_to_sql.py

import sqlite3
import sys
from pathlib import Path

import pandas as pd

CSV_PATH = Path("data/HTRUCKSSAAR.csv")
DB_PATH = Path("truck.db")


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        sys.exit(f"Missing {path}. Download the CSV from FRED first (see README).")
    df = pd.read_csv(path)
    # FRED has used both 'DATE' and 'observation_date' as the first column name.
    df = df.rename(columns={df.columns[0]: "date", df.columns[1]: "sales_millions"})
    df["date"] = pd.to_datetime(df["date"])
    # Missing values appear as '.' in some FRED exports, so force to numeric.
    df["sales_millions"] = pd.to_numeric(df["sales_millions"], errors="coerce")
    # Millions of units -> thousands of units (easier to read: 368 not 0.368)
    df["sales_thousands"] = df["sales_millions"] * 1000
    return df[["date", "sales_thousands"]]


def run_query(conn: sqlite3.Connection, title: str, sql: str) -> None:
    print(f"\n--- {title} ---")
    print(pd.read_sql_query(sql, conn).to_string(index=False))


def main() -> None:
    df = load_csv(CSV_PATH)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")  # SQLite stores dates as text

    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("truck_sales", conn, if_exists="replace", index=False)
        print(f"Loaded {len(df)} rows into {DB_PATH} (table truck_sales)")

        run_query(conn, "Coverage",
                  """SELECT COUNT(*) AS rows_total,
                            MIN(date) AS first_month,
                            MAX(date) AS last_month,
                            SUM(sales_thousands IS NULL) AS missing_values
                     FROM truck_sales""")

        run_query(conn, "Average annualized sales by decade (thousand units)",
                  """SELECT (CAST(strftime('%Y', date) AS INT) / 10) * 10 AS decade,
                            ROUND(AVG(sales_thousands), 1) AS avg_sales,
                            ROUND(MIN(sales_thousands), 1) AS lowest_month,
                            ROUND(MAX(sales_thousands), 1) AS highest_month
                     FROM truck_sales
                     GROUP BY decade
                     ORDER BY decade""")

        run_query(conn, "5 weakest months on record",
                  """SELECT date, ROUND(sales_thousands, 1) AS sales_thousands
                     FROM truck_sales
                     WHERE sales_thousands IS NOT NULL
                     ORDER BY sales_thousands ASC
                     LIMIT 5""")

        run_query(conn, "Last 6 months with year-over-year change (window function)",
                  """SELECT date,
                            ROUND(sales_thousands, 1) AS sales,
                            ROUND(LAG(sales_thousands, 12) OVER (ORDER BY date), 1) AS year_ago,
                            ROUND(100.0 * (sales_thousands
                                  / LAG(sales_thousands, 12) OVER (ORDER BY date) - 1), 1) AS yoy_pct
                     FROM truck_sales
                     ORDER BY date DESC
                     LIMIT 6""")

        run_query(conn, "Years with the biggest annual drop (full years only)",
                  """WITH yearly AS (
                         SELECT strftime('%Y', date) AS year,
                                AVG(sales_thousands) AS avg_sales,
                                COUNT(*) AS months
                         FROM truck_sales
                         GROUP BY year
                     ),
                     changes AS (
                         SELECT year, months,
                                ROUND(avg_sales, 1) AS avg_sales,
                                ROUND(100.0 * (avg_sales / LAG(avg_sales) OVER (ORDER BY year) - 1), 1)
                                    AS change_pct
                         FROM yearly
                     )
                     SELECT year, avg_sales, change_pct
                     FROM changes
                     WHERE months = 12 AND change_pct IS NOT NULL
                     ORDER BY change_pct ASC
                     LIMIT 5""")


if __name__ == "__main__":
    main()
