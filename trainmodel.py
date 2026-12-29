### Step 3: forecast heavy-truck sales 6 months ahead and test each model honestly.

### Input : truck_clean.csv   (made by clean_explore.py)
### Output: predictions.csv, results_summary.csv, charts/forecast_vs_actual.png
### Run   : py train_models.py        (takes about 1-3 minutes)

### How the test works ("walk-forward"):
### Pretend it is January 2005. Using ONLY data up to then, forecast July 2005.
###  Score it against what really happened. Move forward one month and repeat,
### all the way to today. The model never sees the future it is being graded on.

  
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from statsmodels.tsa.arima.model import ARIMA

warnings.filterwarnings("ignore")

CSV_PATH = Path("truck_clean.csv")
HORIZON = 6                 # forecast this many months ahead
TEST_START = "2005-01-01"   # first month we forecast (includes 2008-09 and 2020)
REFIT_EVERY = 3             # retrain the gradient-boosting model every 3 months (saves time)
CHART_DIR = Path("charts")

# Months that were unusual shocks. We report accuracy with and without them.
SHOCKS = [("2008-09-01", "2010-06-01"), ("2020-02-01", "2020-12-01")]


# ----------------------------------------------------------------------
# 1. Data and features
# ----------------------------------------------------------------------
def load_series() -> pd.Series:
    if not CSV_PATH.exists():
        raise SystemExit("truck_clean.csv not found. Run clean_explore.py first.")
    df = pd.read_csv(CSV_PATH, index_col="date", parse_dates=True)
    return df["sales_thousands"]


def make_features(y: np.ndarray) -> pd.DataFrame:
    """One row per month. Every column describes the PAST only (never the future)."""
    s = pd.Series(y)
    return pd.DataFrame({
        "level": s,
        "chg_1m": s - s.shift(1),
        "chg_3m": s - s.shift(3),
        "chg_6m": s - s.shift(6),
        "chg_12m": s - s.shift(12),
        "vs_12m_avg": s / s.rolling(12).mean() - 1,   # above or below its own yearly average
        "vs_36m_avg": s / s.rolling(36).mean() - 1,   # above or below its 3-year average
    })


# ----------------------------------------------------------------------
# 2. The models. Each takes "everything known up to month i" and returns
#    a forecast for month i + HORIZON.
# ----------------------------------------------------------------------
def forecast_naive(y, i):
    """Baseline 1: assume nothing changes. The future looks like right now."""
    return y[i]


def forecast_avg12(y, i):
    """Baseline 2: forecast the average of the last 12 months."""
    return y[i - 11:i + 1].mean()


def forecast_arima(y, i):
    """A classic statistics model. ARIMA(1,1,1) looks at recent changes and recent errors."""
    fit = ARIMA(y[:i + 1], order=(1, 1, 1)).fit()
    return fit.forecast(steps=HORIZON)[-1]


class BoostedForecaster:
    """Machine-learning model. It predicts the CHANGE over the next 6 months,
    then adds it to today's level (trees cannot predict values beyond what they have seen,
    but they can predict changes)."""

    def __init__(self, feats: pd.DataFrame, y: np.ndarray):
        self.feats = feats
        self.y = y
        self.model = None
        self.last_fit = None

    def forecast(self, i):
        if self.model is None or i - self.last_fit >= REFIT_EVERY:
            # Only train on rows whose 6-month outcome was already known at month i.
            rows = [j for j in range(36, i - HORIZON + 1)]
            X = self.feats.iloc[rows]
            target = np.array([self.y[j + HORIZON] - self.y[j] for j in rows])
            self.model = GradientBoostingRegressor(
                n_estimators=150, max_depth=2, learning_rate=0.05,
                subsample=0.8, random_state=0)
            self.model.fit(X, target)
            self.last_fit = i
        change = self.model.predict(self.feats.iloc[[i]])[0]
        return self.y[i] + change


# ----------------------------------------------------------------------
# 3. Walk-forward test
# ----------------------------------------------------------------------
def walk_forward(series: pd.Series) -> pd.DataFrame:
    y = series.to_numpy(dtype=float)
    dates = series.index
    feats = make_features(y)
    boosted = BoostedForecaster(feats, y)

    first_target = int(np.searchsorted(dates, pd.Timestamp(TEST_START)))
    rows = []
    for t in range(first_target, len(y)):
        i = t - HORIZON            # "today" at the moment of forecasting
        rows.append({
            "forecast_made": dates[i],
            "target_date": dates[t],
            "actual": y[t],
            "today": y[i],
            "naive": forecast_naive(y, i),
            "avg12": forecast_avg12(y, i),
            "arima": forecast_arima(y, i),
            "boosted": boosted.forecast(i),
        })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# 4. Scoring
# ----------------------------------------------------------------------
MODELS = ["naive", "avg12", "arima", "boosted"]
LABELS = {"naive": "Naive (same as today)", "avg12": "12-month average",
          "arima": "ARIMA(1,1,1)", "boosted": "Gradient boosting"}


def score(pred: pd.DataFrame, name: str) -> dict:
    err = pred[name] - pred["actual"]
    mae = err.abs().mean()
    mape = (err.abs() / pred["actual"]).mean() * 100
    # Direction: did the model get "up vs down from today" right?
    real_dir = np.sign(pred["actual"] - pred["today"])
    model_dir = np.sign(pred[name] - pred["today"])
    valid = model_dir != 0           # the naive model never predicts a direction
    direction = (real_dir[valid] == model_dir[valid]).mean() * 100 if valid.any() else np.nan
    return {"MAE": mae, "MAPE_%": mape, "Direction_right_%": direction}


def in_shock(dates: pd.Series) -> pd.Series:
    mask = pd.Series(False, index=dates.index)
    for a, b in SHOCKS:
        mask |= (dates >= a) & (dates <= b)
    return mask


def summarize(pred: pd.DataFrame) -> pd.DataFrame:
    shock = in_shock(pred["target_date"])
    parts = {"All months": pred, "Calm months only": pred[~shock], "Shock months only": pred[shock]}
    out = []
    for label, part in parts.items():
        naive_mae = score(part, "naive")["MAE"]
        for m in MODELS:
            s = score(part, m)
            s.update({"Period": label, "Model": LABELS[m], "n_months": len(part),
                      "MAE_vs_naive_%": (1 - s["MAE"] / naive_mae) * 100})
            out.append(s)
    cols = ["Period", "Model", "n_months", "MAE", "MAPE_%", "MAE_vs_naive_%", "Direction_right_%"]
    return pd.DataFrame(out)[cols].round(1)


def make_chart(pred: pd.DataFrame) -> None:
    CHART_DIR.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(pred["target_date"], pred["actual"], color="black", lw=1.6, label="Actual")
    ax.plot(pred["target_date"], pred["naive"], color="#9aa7b8", lw=1, label="Naive")
    ax.plot(pred["target_date"], pred["arima"], color="#d98b2b", lw=1.2, label="ARIMA")
    ax.plot(pred["target_date"], pred["boosted"], color="#1f3a5f", lw=1.6, label="Gradient boosting")
    for a, b in SHOCKS:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="grey", alpha=0.15, lw=0)
    ax.set_title(f"{HORIZON}-month-ahead forecasts vs. what actually happened (grey = shock periods)")
    ax.set_ylabel("Thousand units, annualized rate")
    ax.legend(frameon=False, ncol=4, loc="upper left")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "forecast_vs_actual.png", dpi=150)
    plt.close(fig)


def main() -> None:
    series = load_series()
    print(f"Forecasting {HORIZON} months ahead, testing {TEST_START[:4]} to {series.index.max():%Y-%m} ...")
    pred = walk_forward(series)
    pred.to_csv("predictions.csv", index=False)

    summary = summarize(pred)
    summary.to_csv("results_summary.csv", index=False)
    for period in summary["Period"].unique():
        print(f"\n=== {period} ===")
        print(summary[summary["Period"] == period].drop(columns="Period").to_string(index=False))

    make_chart(pred)
    print("\nSaved predictions.csv, results_summary.csv and charts/forecast_vs_actual.png")


if __name__ == "__main__":
    main()