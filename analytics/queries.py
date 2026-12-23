"""Run the SQL files in ./sql against the dataset and return pandas DataFrames."""
from __future__ import annotations

import sqlite3
from functools import cache
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
REPORTS = ["kpis", "monthly", "cohort_retention", "rfm", "abc", "channel_romi"]


@cache
def load_sql(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")


class Analytics:
    def __init__(self, db_path: str | Path):
        self.con = sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True,
                                   check_same_thread=False)
        self.con.executescript(load_sql("views"))

    def run(self, name: str, **params) -> pd.DataFrame:
        return pd.read_sql_query(load_sql(name), self.con, params=params)

    def date_range(self) -> tuple[str, str]:
        return self.con.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()

    def kpis(self, date_from: str, date_to: str) -> dict:
        return self.run("kpis", date_from=date_from, date_to=date_to).iloc[0].to_dict()

    def monthly(self, date_from: str, date_to: str) -> pd.DataFrame:
        return self.run("monthly", date_from=date_from, date_to=date_to)

    def cohorts(self, date_from: str, date_to: str, max_months: int = 12) -> pd.DataFrame:
        df = self.run("cohort_retention", date_from=date_from, date_to=date_to,
                      max_months=max_months)
        return df.pivot(index="cohort", columns="months_since", values="retention_pct")

    def rfm(self, as_of: str) -> pd.DataFrame:
        return self.run("rfm", as_of=as_of)

    def abc(self, date_from: str, date_to: str) -> pd.DataFrame:
        return self.run("abc", date_from=date_from, date_to=date_to)

    def channels(self, date_from: str, date_to: str) -> pd.DataFrame:
        return self.run("channel_romi", date_from=date_from, date_to=date_to)
