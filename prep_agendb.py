
### Step A: add your forecast results to truck.db so the agent can query them.
### Input : truck.db, predictions.csv, results_summary.csv  (from your earlier scripts)
### Output: truck.db now also has the tables `forecasts` and `model_results`
### Run   : py prepare_agent_db.py

import sqlite3
import sys
from pathlib import Path
 
import pandas as pd
 
DB_PATH = Path("truck.db")
 
 
def main() -> None:
    for needed in [DB_PATH, Path("predictions.csv"), Path("results_summary.csv")]:
        if not needed.exists():
            sys.exit(f"Missing {needed}. Run load_to_sql.py and train_models.py first.")
 
    forecasts = pd.read_csv("predictions.csv", parse_dates=["forecast_made", "target_date"])
    for col in ["forecast_made", "target_date"]:
        forecasts[col] = forecasts[col].dt.strftime("%Y-%m-%d")  # same text format as truck_sales
 
    # Column names with symbols like % are awkward in SQL, so rename them.
    results = pd.read_csv("results_summary.csv").rename(columns={
        "Period": "period", "Model": "model", "n_months": "n_months", "MAE": "mae",
        "MAPE_%": "mape_pct", "MAE_vs_naive_%": "mae_vs_naive_pct",
        "Direction_right_%": "direction_right_pct"})
 
    with sqlite3.connect(DB_PATH) as conn:
        forecasts.to_sql("forecasts", conn, if_exists="replace", index=False)
        results.to_sql("model_results", conn, if_exists="replace", index=False)
        for table in ["truck_sales", "forecasts", "model_results"]:
            n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {n} rows")
 
 
if __name__ == "__main__":
    main()