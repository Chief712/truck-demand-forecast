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

## Ask-the-Data agent (LLM + SQL)
A small AI agent that answers plain-English questions about this project's data, for example "Which model had the lowest average error?" It uses the Anthropic API with tool use: the model writes a SQL query, my code runs it, the result goes back to the model, and the model writes the answer.
 
**Files**
- `prep_agendb.py` adds the forecast results to `truck.db` (tables `forecasts` and `model_results`).
- `agent.py` is the agent: the system prompt, the `run_sql` tool and the tool-use loop.
- `eval_agent.py` and `eval_hard.py` are two test sets (11 + 7 questions).
 
**Guardrails** (the model is never trusted to be safe on its own)
- Only a single `SELECT` or `WITH` statement is accepted; a keyword blocklist rejects everything else.
- The database is opened read-only, so writes fail even if the text checks are bypassed.
- Results are capped at 50 rows, and the loop stops after 8 steps.
- The system prompt tells the model never to state a number it did not get from a query.
 
**Evaluation**
The correct answer to every test question is computed directly with SQL, not by the AI, and the agent's answer is checked against it. The tests include questions the data cannot answer (predicting next year, U.S. unemployment) and attempts to change the data.
 
| Test set | Questions | Passed |
|---|---|---|
| Round 1: basic lookups and refusals | 11 | 11 |
| Round 2: multi-step, multi-table, traps | 7 | 7 |
 
**Limits.** These are small test sets, and the grader is a simple text check (it looks for the correct number or key words, so it can pass an answer that is partly wrong). A pass rate on 18 questions shows the agent handles these cases; it is not proof of reliability on every question. In its first live run the agent added an unsupported guess that the last month might be "projected"; the data is real reported data.

**Run it**
```
py -m pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = "your key"      # PowerShell; never commit your key
py prep_agendb.py
py agent.py "How many months of sales data are in the database?"
py eval_agent.py
py eval_hard.py