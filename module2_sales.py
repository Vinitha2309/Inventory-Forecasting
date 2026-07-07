"""
Module 2 - Sales History
-------------------------
Stores and retrieves per-day sales for each product.

Document shape:
{
    "product": "Laptop",
    "quantity": 5,
    "date": "2025-08-05"
}
"""

from datetime import datetime, timedelta
import random
from config import get_db


def record_sale(product, quantity, date=None):
    db = get_db()
    date = date or datetime.utcnow().strftime("%Y-%m-%d")
    doc = {"product": product, "quantity": quantity, "date": date}
    db.sales.insert_one(doc)
    return doc


def get_sales_history(product, days=180):
    """Return sales for a product over the last N days, oldest first."""
    db = get_db()
    cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    cursor = db.sales.find(
        {"product": product, "date": {"$gte": cutoff}}, {"_id": 0}
    ).sort("date", 1)
    return list(cursor)


def monthly_totals(product):
    """Aggregate daily sales into month totals, e.g. {'2025-08': 150}."""
    history = get_sales_history(product, days=365 * 2)
    totals = {}
    for row in history:
        month = row["date"][:7]  # "YYYY-MM"
        totals[month] = totals.get(month, 0) + row["quantity"]
    return totals


def seed_sample_sales():
    """Generate ~6 months of semi-random daily sales for demo products,
    with an artificial spike around a 'festival' period to make the
    event-aware effect visible later."""
    db = get_db()
    db.sales.delete_many({})

    products = ["Laptop", "TV", "Mobile", "LED Lights", "Bag"]
    start = datetime.utcnow() - timedelta(days=180)

    for product in products:
        base = random.randint(3, 8)
        for day_offset in range(180):
            date = start + timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")

            qty = base + random.randint(-1, 2)

            # simulate a festival spike ~30 days before "today"
            if 150 <= day_offset <= 155:
                qty = int(qty * random.uniform(2.5, 4.0))

            qty = max(qty, 0)
            if qty > 0:
                record_sale(product, qty, date_str)

    return "Seeded ~6 months of sales for: " + ", ".join(products)


if __name__ == "__main__":
    print(seed_sample_sales())
    print("\nMonthly totals for Laptop:")
    for month, total in monthly_totals("Laptop").items():
        print(" ", month, "->", total)
