# Heavy-Truck Demand Forecast

Forecasting U.S. heavy-truck retail sales 6 months ahead with SQL, Python and a Power BI dashboard.
Data: FRED series [HTRUCKSSAAR](https://fred.stlouisfed.org/series/HTRUCKSSAAR) (BEA), monthly, 1967 to 2026.

**Headline result:** gradient boosting beat a "same as today" baseline by only ~1.8% over 2005-2026
(about 9% in steady years, about 17% *worse* in the 2008-10 crash). See `RESULTS_MEMO.md`.

![Dashboard](images/dashboard.png)

## Files
| File | What it does |
|---|---|
| `PROJECT_BRIEF.md` | The problem, KPIs and limits, written before modeling |
| `load_to_sql.py` | Loads the CSV into SQLite and runs SQL queries (aggregates, window function, CTE) |
| `clean_explore.py` | Data-quality checks, features, statistics, charts, `truck_clean.csv` |
| `train_models.py` | Walk-forward evaluation of 4 forecasters; writes `predictions.csv` and `results_summary.csv` |
| `truck_forecast_dashboard.pbix` | Power BI dashboard with DAX measures and a date slicer |
| `RESULTS_MEMO.md` | One-page write-up for a non-technical reader |

## How to reproduce
```
py -m pip install -r requirements.txt
```
1. Download the CSV from FRED (Download > CSV) and save it as `data/HTRUCKSSAAR.csv`
2. `py load_to_sql.py`
3. `py clean_explore.py`
4. `py train_models.py`
5. Open the `.pbix` in Power BI Desktop (it reads `predictions.csv`; use Home > Transform data > Data source settings to repoint the file if needed)

## Method in brief
- **Quality checks:** duplicates, missing months, missing values, month-to-month jumps over 40%.
- **Models:** naive baseline, 12-month average, ARIMA(1,1,1), gradient boosting (predicts the 6-month *change*, then adds it to today's level).
- **Evaluation:** walk-forward, one forecast per month from 2005 on, using only data known at the time. Metrics: MAE, MAPE, direction accuracy.
- **DAX measures:** `Naive Avg Error`, `Boosted Avg Error`, `Improvement vs Naive %`.

## Limits
Retail truck sales are a proxy for a component supplier's demand, not Hendrickson's own data. Only two major shocks are in the test period, and model differences of 1-3% were not tested for statistical significance.
