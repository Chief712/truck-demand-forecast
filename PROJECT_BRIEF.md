# Project Brief: Heavy-Truck Demand Forecast

*Fill in the bracketed parts yourself. The point of this page is to practice
turning a vague request into a clear problem, requirements and success metrics.*

## 1. Who is this for?
A [production / supply-chain planner] at a commercial-vehicle component maker.
Their products are sold to truck and trailer manufacturers, so their volume
follows how many heavy trucks are being built and sold.

## 2. The decision it supports
[Example: "Should we plan next quarter's production and staffing higher, lower,
or the same as this quarter?"]

## 3. The question
Can we forecast U.S. heavy-truck sales 6 and 12 months ahead well enough to be
more useful than simply assuming "next month looks like this month"?

## 4. Success metrics (KPIs) - decide these BEFORE modeling
| Metric | Target | Why |
|---|---|---|
| MAPE at 6 months | [e.g. under 10%] | Average % miss a planner would feel |
| Beats seasonal-naive baseline | [yes, by at least X%] | A model that can't beat "same as last month" isn't worth using |
| Direction right (up vs. down) | [e.g. 70% of months] | Planners often care most about the turn |

## 5. Data
- Source: FRED series HTRUCKSSAAR, monthly, 1967 to present (Bureau of Economic Analysis)
- Units: millions of units, seasonally adjusted annual rate (the scripts convert to thousands)
- Optional extra signals: truck tonnage index (TRUCKD11), interest rates

## 6. Known limits (write these honestly)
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
- [What horizon do you actually plan on: 1 month, 1 quarter, 1 year?]
- [How costly is over-forecasting vs. under-forecasting?]
- [What do you use today, and how accurate is it?]
- [Which numbers would change your mind?]
