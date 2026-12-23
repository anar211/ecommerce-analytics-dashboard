"""Every SQL report is checked against a tiny hand-made dataset with known answers."""
import sqlite3

import pytest

from analytics.data import SCHEMA, build_dataset
from analytics.export import export
from analytics.queries import Analytics


@pytest.fixture
def tiny(tmp_path):
    path = tmp_path / "tiny.db"
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO customers VALUES (?,?,?,?)", [
        (1, "2025-01-05", "SEO", "Baku"),
        (2, "2025-01-20", "Paid Search", "Riga"),
        (3, "2025-02-10", "SEO", "Baku"),
    ])
    con.executemany("INSERT INTO products VALUES (?,?,?,?,?)", [
        (1, "Lamp", "Home", 100, 60), (2, "Mug", "Home", 10, 5)])
    con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", [
        (1, 1, "2025-01-05", "delivered", "app"),
        (2, 2, "2025-01-20", "delivered", "mobile"),
        (3, 1, "2025-02-15", "delivered", "app"),
        (4, 3, "2025-02-10", "returned", "desktop"),
        (5, 3, "2025-03-01", "delivered", "desktop"),
    ])
    con.executemany("INSERT INTO order_items VALUES (?,?,?,?)", [
        (1, 1, 1, 100), (2, 2, 2, 10), (3, 1, 1, 90), (4, 1, 1, 100), (5, 2, 1, 10)])
    con.executemany("INSERT INTO marketing_spend VALUES (?,?,?)", [
        ("2025-01", "SEO", 10), ("2025-01", "Paid Search", 40), ("2025-02", "SEO", 10)])
    con.commit()
    con.close()
    return Analytics(path)


def test_kpis(tiny):
    k = tiny.kpis("2025-01-01", "2025-03-31")
    assert k["revenue"] == 220 and k["gross_profit"] == 85
    assert k["gross_margin_pct"] == 38.6
    assert k["orders"] == 4 and k["customers"] == 3 and k["avg_order_value"] == 55
    assert k["return_rate_pct"] == 20.0      # 1 of 5 orders returned
    assert k["repeat_customer_pct"] == 33.3  # customer 1 ordered twice


def test_monthly_new_vs_returning(tiny):
    m = tiny.monthly("2025-01-01", "2025-03-31").set_index("month")
    assert m.loc["2025-01", "new_customer_revenue"] == 120
    assert m.loc["2025-02", "returning_customer_revenue"] == 90
    assert m.loc["2025-02", "mom_growth_pct"] == -25.0
    assert m.loc["2025-03", "new_customer_revenue"] == 10  # first *delivered* order


def test_cohorts(tiny):
    c = tiny.cohorts("2025-01-01", "2025-03-31", max_months=3)
    assert c.loc["2025-01", 0] == 100 and c.loc["2025-01", 1] == 50
    assert "2025-03" in c.index and "2025-02" not in c.index


def test_abc(tiny):
    abc = tiny.abc("2025-01-01", "2025-03-31").set_index("product")
    assert abc.loc["Lamp", "abc_class"] == "A" and abc.loc["Mug", "abc_class"] == "B"
    assert abc.loc["Mug", "cumulative_share_pct"] == 100


def test_channel_romi(tiny):
    ch = tiny.channels("2025-01-01", "2025-02-28").set_index("channel")
    assert ch.loc["SEO", "new_customers"] == 2 and ch.loc["SEO", "cac"] == 10
    assert ch.loc["SEO", "romi_pct"] == 275.0          # (75 - 20) / 20
    assert ch.loc["Paid Search", "romi_pct"] == -75.0  # (10 - 40) / 40


def test_rfm_covers_all_customers(tiny):
    r = tiny.rfm("2025-03-31")
    assert r.customers.sum() == 3
    assert abs(r.revenue_share_pct.sum() - 100) < 0.5


def test_generator_is_deterministic(tmp_path):
    a = Analytics(build_dataset(tmp_path / "a.db", months=6))
    b = Analytics(build_dataset(tmp_path / "b.db", months=6))
    lo, hi = a.date_range()
    assert a.kpis(lo, hi) == b.kpis(lo, hi)


def test_export_star_schema(tmp_path):
    db = build_dataset(tmp_path / "s.db", months=3)
    files = {p.name for p in export(db, tmp_path / "out")}
    assert files == {"fact_sales.csv", "dim_customer.csv", "dim_product.csv",
                     "marketing_spend.csv", "dim_date.csv"}
