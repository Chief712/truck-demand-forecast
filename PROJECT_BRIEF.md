## 1. Who is this for?
A production / supply-chain planner at a commercial-vehicle component maker.
Their products are sold to truck and trailer manufacturers, so their volume
follows how many heavy trucks are being built and sold.

## 2. The decision it supports
Should we plan next quarter's production and staffing higher, lower,
or the same as this quarter?

## 3. The question
Can we forecast U.S. heavy-truck sales 6 and 12 months ahead well enough to be
more useful than simply assuming "next month looks like this month"?

## 4. Success metrics (KPIs)
| Metric | Target | Result | Met? |
|---|---|---|---|
| MAPE at 6 months | under 10% | 10.7% overall (8.8% in steady months) | Partly |
| Beats the naive baseline | by at least 5% | 1.8% overall (3.0% steady, -2.9% in crashes) | No |
| Direction right (up vs. down) | at least 60% of months | 61.6% | Yes |

## 5. Data
- Source: FRED series HTRUCKSSAAR, monthly, 1967 to present (Bureau of Economic Analysis)
- Units: millions of units, seasonally adjusted annual rate (the scripts convert to thousands)
- Optional extra signals: truck tonnage index (TRUCKD11), interest rates

## 6. Known limits
- Retail sales of heavy trucks are a *proxy* for what a component supplier ships.
- Public data only: no order backlog, no inventory, no OEM build schedules.
- Shocks (2008-09, 2020) are rare; any model has few examples to learn from.

## 7. Deliverables
1. Clean dataset + SQL queries
2. Forecast models with documented evaluation
3. Power BI dashboard (actual vs. forecast, error, KPI cards)
4. One-page results memo for a non-technical reader
5. README so anyone can rerun everything

## 8. Questions I would ask the stakeholder in a real discovery call
- How far ahead are orders from truck makers already locked in?
- Would a forecast range ("between 400 and 480") be more useful to you than one number?
