# Can We Predict U.S. Heavy-Truck Sales Six Months Ahead?

To: Production and supply-chain planning  
From: Ferdinand Domeh  
Date: December 28, 2026

## Main finding

The best model, called gradient boosting, reduced forecasting errors by about 2% compared with simply assuming sales six months from now would equal today's sales.

It performed better during relatively stable periods, but struggled during major market downturns. I would use it as an additional source of information, rather than rely on it alone to plan production.

## Why this matters

Heavy trucks need parts such as suspensions and axles. Predicting truck sales could help suppliers decide how many parts to produce and when to produce them.

The question was: **Can past truck-sales data help us predict sales six months into the future?**

## What I did

I used monthly U.S. heavy-truck sales data from 1967 to 2026, obtained from FRED, the Federal Reserve's economic data service (series HTRUCKSSAAR).

I checked the data using SQL and Python and found no missing values, repeated records, or gaps in the monthly dates.

I compared four forecasting methods:

| Method | Simple explanation |
|---|---|
| **Same-as-today baseline** | Predicts that sales six months ahead will equal the latest sales figure. |
| **12-month average** | Uses the average of the most recent 12 months as the prediction. |
| **ARIMA** | Uses patterns in past sales and changes over time to predict future sales. |
| **Gradient boosting** | Combines many small decision trees, with later trees helping correct earlier errors. |

I tested the methods from 2005 to 2026. For each prediction, I used only information available at that time.

This is called **walk-forward testing**: make a prediction, move forward in time, and repeat. It helps prevent a model from using future information it would not have had in real life.

## Results

The table shows how far each prediction was from the actual value, on average. Lower numbers mean smaller errors.

The figures are in thousands of trucks at an annual sales rate. For example, 41.8 means an average error of 41,800 in the annualized sales rate—not 41,800 trucks sold during one month.

| Method | All test months | Months outside the crash periods | Crash periods |
|---|---:|---:|---:|
| Same-as-today baseline | 41.8 | 38.5 | **65.4** |
| 12-month average | 56.9 | 54.2 | 75.8 |
| ARIMA | 42.6 | 39.2 | 66.3 |
| Gradient boosting | **41.1** | **37.3** | 67.3 |

The crash periods were September 2008–June 2010 and February–December 2020.

Gradient boosting:

- Reduced average error by **1.8% overall** compared with the baseline.
- Correctly predicted whether sales would rise or fall **61.6% of the time**.
- During months outside the crash periods, reduced error by **3.0%** and predicted direction correctly **64.8% of the time**.
- During crash periods, performed worse than the baseline and predicted direction correctly only **39.4% of the time**.

The dashboard also showed that the chosen test period matters. Gradient boosting reduced error by **8.95%** from mid-2009 to mid-2020, but increased error by **16.57%** during 2008–2010.

**Predicting direction correctly is different from predicting the sales figure accurately.** A model can correctly predict that sales will fall but still get the size of the fall wrong.

## What the findings mean

**Recent sales are a strong starting point.** Sales in neighboring months tend to be very similar. The reported correlation of 0.97 describes this close relationship, which helps explain why the same-as-today baseline was difficult to beat.

**Past sales alone gave limited warning of sudden downturns.** In these tests, the models reacted after sales began falling. They did not reliably predict the downturn beforehand.

**Results depend on the period tested.** Showing only a favorable period would make the model appear more reliable than the full results suggest.

## Limitations

Truck sales are only an indirect measure of demand for a supplier's parts. Actual demand also depends on customer orders, inventory, and truck manufacturers' production schedules, which were not included.

The test covered only two major downturns, so there are few examples for judging performance during crashes.

The improvements were small. I did not check whether they were large enough to rule out chance.

## Next steps

- Add information that might change before truck sales, such as freight activity and interest rates.
- Test predictions one to three months ahead to see whether shorter forecasts perform better.
- Show a likely range of sales values instead of one number, so planners can understand the uncertainty.
