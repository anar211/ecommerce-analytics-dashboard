"""Export a star schema as CSV for Power BI / Excel: `python -m analytics.export`.

fact_sales (one row per delivered order line) + dim_customer, dim_product, dim_date,
plus the marketing_spend table. Load the folder in Power BI with Get Data -> Folder.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .data import ensure_dataset
from .queries import load_sql


def export(db_path: str | Path = "data/shop.db", out_dir: str | Path = "exports") -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ensure_dataset(db_path))
    con.executescript(load_sql("views"))
    tables = {
        "fact_sales": "SELECT order_id, customer_id, product_id, order_date, device, quantity, "
                      "ROUND(revenue, 2) AS revenue, ROUND(cost, 2) AS cost FROM order_lines",
        "dim_customer": "SELECT * FROM customers",
        "dim_product": "SELECT * FROM products",
        "marketing_spend": "SELECT * FROM marketing_spend",
    }
    written = []
    for name, sql in tables.items():
        path = out / f"{name}.csv"
        pd.read_sql_query(sql, con).to_csv(path, index=False)
        written.append(path)
    lo, hi = con.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()
    dates = pd.DataFrame({"date": pd.date_range(lo, hi, freq="D")})
    dates["year"], dates["month"] = dates.date.dt.year, dates.date.dt.strftime("%Y-%m")
    dates["quarter"] = "Q" + dates.date.dt.quarter.astype(str)
    dates["weekday"] = dates.date.dt.day_name()
    dates.to_csv(out / "dim_date.csv", index=False)
    written.append(out / "dim_date.csv")
    return written


if __name__ == "__main__":
    for p in export():
        print(p)
