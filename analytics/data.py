"""Synthetic e-commerce dataset (fixed seed, fake data for demos).

Tables: customers, products, orders, order_items, marketing_spend.
Customers are acquired through marketing channels; each channel has its own
cost and repeat-purchase behaviour, so the analyses have something to find.
"""
from __future__ import annotations

import math
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY, first_order_date DATE NOT NULL,
    acquisition_channel TEXT NOT NULL, region TEXT NOT NULL
);
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    price REAL NOT NULL, cost REAL NOT NULL
);
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers,
    order_date DATE NOT NULL, status TEXT NOT NULL, device TEXT NOT NULL
);
CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders, product_id INTEGER NOT NULL REFERENCES products,
    quantity INTEGER NOT NULL, unit_price REAL NOT NULL, PRIMARY KEY (order_id, product_id)
);
CREATE TABLE marketing_spend (
    month TEXT NOT NULL, channel TEXT NOT NULL, spend REAL NOT NULL,
    PRIMARY KEY (month, channel)
);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_date ON orders(order_date);
"""

# channel: (share of new customers, CAC-ish cost per customer, monthly repeat probability)
CHANNELS = {
    "Paid Search": (0.30, 48.0, 0.07),
    "Social Ads": (0.25, 36.0, 0.05),
    "SEO": (0.20, 14.0, 0.08),
    "Email/Referral": (0.15, 18.0, 0.12),
    "Marketplace": (0.10, 26.0, 0.035),
}
REGIONS = ["Baku", "Ganja", "Sumgait", "Riga", "Tbilisi", "Almaty"]
CATALOG = [
    ("Electronics", ["Headphones", "Power Bank", "Smart Speaker", "Webcam", "Keyboard"], (25, 180)),
    ("Home & Kitchen", ["Kettle", "Blender", "Bedding Set", "Storage Box", "Lamp"], (12, 90)),
    ("Beauty", ["Face Cream", "Shampoo", "Perfume", "Hair Dryer"], (8, 70)),
    ("Kids", ["Lego Set", "Puzzle", "Plush Toy", "Kids Book"], (6, 60)),
    ("Sports", ["Yoga Mat", "Dumbbells", "Bike Light", "Sports Bottle"], (7, 85)),
]


def _months_between(start: date, day: date) -> int:
    return (day.year - start.year) * 12 + day.month - start.month


def build_dataset(path: str | Path, *, seed: int = 7, months: int = 24,
                  start: date = date(2025, 1, 1), base_new_customers: int = 260) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    rng = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)

    products, pid = [], 1
    for category, names, (lo, hi) in CATALOG:
        for name in names:
            price = round(rng.uniform(lo, hi), 2)
            # long-tail popularity so ABC analysis is meaningful
            products.append((pid, name, category, price, round(price * rng.uniform(0.45, 0.7), 2)))
            pid += 1
    con.executemany("INSERT INTO products VALUES (?,?,?,?,?)", products)
    weights = [1 / (i + 1) ** 0.6 for i in range(len(products))]
    rng.shuffle(weights)

    channels = list(CHANNELS)
    cust_id = order_id = 0
    customers, orders, items, spend = [], [], [], []
    active: list[tuple[int, str]] = []  # (customer_id, channel)

    def add_order(cid: int, day: date) -> None:
        nonlocal order_id
        order_id += 1
        status = rng.choices(["delivered", "returned", "cancelled"], [90, 6, 4])[0]
        device = rng.choices(["mobile", "desktop", "app"], [5, 3, 2])[0]
        orders.append((order_id, cid, day.isoformat(), status, device))
        for p in rng.choices(products, weights=weights, k=rng.choices([1, 2, 3], [6, 3, 1])[0]):
            if any(it[0] == order_id and it[1] == p[0] for it in items[-3:]):
                continue
            promo = rng.choice([1, 1, 1, 0.9, 0.85])
            items.append((order_id, p[0], rng.choices([1, 2, 3], [80, 15, 5])[0],
                          round(p[3] * promo, 2)))

    for m in range(months):
        month_start = date(start.year + (start.month - 1 + m) // 12,
                           (start.month - 1 + m) % 12 + 1, 1)
        next_month = date(month_start.year + month_start.month // 12,
                          month_start.month % 12 + 1, 1)
        days_in_month = (next_month - month_start).days
        season = 1 + 0.35 * math.sin((month_start.month - 3) / 12 * 2 * math.pi) \
            + (0.45 if month_start.month in (11, 12) else 0)
        growth = 1 + 0.045 * m
        n_new = int(base_new_customers * growth * season * rng.uniform(0.9, 1.1))

        for ch in channels:
            share, cac, _ = CHANNELS[ch]
            spend.append((month_start.strftime("%Y-%m"), ch,
                          round(n_new * share * cac * rng.uniform(0.85, 1.15), 2)))

        for _ in range(n_new):
            cust_id += 1
            ch = rng.choices(channels, [CHANNELS[c][0] for c in channels])[0]
            day = month_start + timedelta(days=rng.randrange(days_in_month))
            customers.append((cust_id, day.isoformat(), ch, rng.choice(REGIONS)))
            add_order(cust_id, day)
            active.append((cust_id, ch))

        # repeat purchases from earlier customers
        for cid, ch in active:
            if customers[cid - 1][1] >= month_start.isoformat():
                continue
            age = m - _months_between(start, date.fromisoformat(customers[cid - 1][1]))
            decay = 0.35 + 1.6 * math.exp(-age / 4)  # loyalty fades with time since first order
            if rng.random() < CHANNELS[ch][2] * season * decay:
                add_order(cid, month_start + timedelta(days=rng.randrange(days_in_month)))

    con.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)
    con.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", orders)
    con.executemany("INSERT OR IGNORE INTO order_items VALUES (?,?,?,?)", items)
    con.executemany("INSERT INTO marketing_spend VALUES (?,?,?)", spend)
    con.commit()
    con.close()
    return path


def ensure_dataset(path: str | Path = "data/shop.db") -> Path:
    path = Path(path)
    return path if path.exists() else build_dataset(path)


if __name__ == "__main__":
    p = build_dataset("data/shop.db")
    con = sqlite3.connect(p)
    for t in ("customers", "products", "orders", "order_items", "marketing_spend"):
        print(f"{t:16} {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>8,}")
