"""Render the static charts used in the README (matplotlib, no browser needed)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mt  # noqa: E402
import numpy as np  # noqa: E402

from analytics.data import ensure_dataset  # noqa: E402
from analytics.queries import Analytics  # noqa: E402

OUT = Path("docs")
BLUE, LIGHT, GREEN = "#4C6EF5", "#91A7FF", "#12B886"


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=13, weight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    a = Analytics(ensure_dataset("data/shop.db"))
    lo, hi = a.date_range()

    m = a.monthly(lo, hi)
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=120)
    ax.bar(m.month, m.new_customer_revenue, color=LIGHT, label="New customers")
    ax.bar(m.month, m.returning_customer_revenue, bottom=m.new_customer_revenue, color=BLUE,
           label="Returning customers")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"{v / 1000:,.0f}k"))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    ax.legend(frameon=False)
    style(ax, "Monthly revenue: new vs returning customers")
    fig.tight_layout()
    fig.savefig(OUT / "monthly-revenue.png")

    coh = a.cohorts(lo, "2025-12-31", max_months=9).iloc[:, 1:]
    fig, ax = plt.subplots(figsize=(10, 5), dpi=120)
    im = ax.imshow(coh.values, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(coh.shape[1]), coh.columns)
    ax.set_yticks(range(coh.shape[0]), coh.index)
    dark_from = np.nanmax(coh.values) * 0.6
    for (i, j), v in np.ndenumerate(coh.values):
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8,
                    color="white" if v > dark_from else "black")
    ax.set_xlabel("Months since first order")
    fig.colorbar(im, ax=ax, label="% of cohort ordering")
    ax.set_title("Cohort retention (month 0 = first order)", loc="left", fontsize=13, weight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "cohort-retention.png")

    ch = a.channels(lo, hi)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), dpi=120)
    axes[0].barh(ch.channel, ch.cac, color=BLUE)
    style(axes[0], "CAC by channel")
    axes[1].barh(ch.channel, ch.romi_pct, color=GREEN)
    style(axes[1], "ROMI by channel, %")
    for ax in axes:
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.25)
        ax.grid(axis="y", visible=False)
    axes[1].set_yticklabels([])
    fig.tight_layout()
    fig.savefig(OUT / "marketing.png")
    print("written:", *sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
