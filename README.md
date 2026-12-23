# 🛒 E-commerce Analytics Dashboard

> End-to-end analytics for an online store: SQL reports (KPIs, cohorts, RFM, ABC, marketing ROMI), an interactive Streamlit dashboard and a star-schema export for Power BI.
>
> *Аналитика интернет-магазина: SQL-отчёты (KPI, когорты, RFM, ABC, ROMI маркетинга), интерактивный дашборд на Streamlit + Plotly и выгрузка схемы «звезда» для Power BI.*

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-window_functions_·_CTE-003B57?logo=sqlite)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-ready_export-F2C811?logo=powerbi&logoColor=black)

![Monthly revenue](docs/monthly-revenue.png)

## Business questions it answers

| Question | Report | Technique |
|---|---|---|
| How are we doing this period? | [`kpis.sql`](sql/kpis.sql) | Revenue, gross margin, AOV, repeat rate, return rate |
| Is growth coming from new or returning customers? | [`monthly.sql`](sql/monthly.sql) | First-order CTE, `LAG` for month-over-month growth |
| Do customers come back? | [`cohort_retention.sql`](sql/cohort_retention.sql) | Monthly acquisition cohorts, retention matrix |
| Who are our best and at-risk customers? | [`rfm.sql`](sql/rfm.sql) | `NTILE(5)` scoring, named segments, revenue share |
| Which products drive revenue? | [`abc.sql`](sql/abc.sql) | Running total with window frame, A/B/C classes |
| Which marketing channel pays off? | [`channel_romi.sql`](sql/channel_romi.sql) | CAC, gross profit per acquired customer, ROMI |

All reports run on a shared view, [`views.sql`](sql/views.sql), that defines revenue once (delivered orders only), so every number on the dashboard follows the same rules.

| Cohort retention | Marketing efficiency |
|---|---|
| ![Cohorts](docs/cohort-retention.png) | ![Marketing](docs/marketing.png) |

> The dataset is **synthetic**: `analytics/data.py` generates 2 years of orders for ~10k customers with a fixed seed, with seasonality, growth, channel-specific acquisition costs and fading loyalty built in. The numbers illustrate the method, not a real business.

## Example findings on the demo data

- Email/Referral and SEO bring customers at the lowest CAC and the highest ROMI; Paid Search brings the most new customers but has the weakest return on spend.
- Retention drops sharply after the first order: about 11% of a cohort orders again in month 1, and the share keeps falling over the following months, so a second-purchase campaign is the clearest lever.
- 10 of the 22 products make up the "A" class (80% of revenue), so stock-outs there matter most.

## Dashboard

Four tabs with a shared period filter: **Sales** (new vs returning revenue), **Customers** (cohort heatmap, RFM treemap), **Products** (ABC Pareto chart), **Marketing** (CAC, ROMI).

```bash
git clone https://github.com/anar211/ecommerce-analytics-dashboard.git
cd ecommerce-analytics-dashboard
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m analytics.data       # generate the demo database
streamlit run app.py           # http://localhost:8501
```

Or with Docker: `docker build -t ecom-dash . && docker run -p 8501:8501 ecom-dash`.

## Power BI / Excel

```bash
python -m analytics.export     # writes exports/*.csv
```

Produces a star schema: `fact_sales` (one row per delivered order line) with `dim_customer`, `dim_product`, `dim_date` and `marketing_spend`. In Power BI use *Get Data → Folder*, then relate the facts to the dimensions by `customer_id`, `product_id` and `order_date → date`.

## Quality

Each SQL report is tested against a tiny hand-made dataset where the right answer is known in advance (for example ROMI = (75 − 20) / 20 = 275%), plus determinism and export tests:

```bash
pytest -q
ruff check .
```

## Project layout

```
sql/          one file per report (SQLite dialect, parameterised)
analytics/    data generator, query runner, Power BI export
app.py        Streamlit dashboard
scripts/      renders the README charts
tests/        known-answer tests for every report
```

## License

MIT
