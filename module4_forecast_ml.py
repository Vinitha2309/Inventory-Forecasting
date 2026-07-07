"""
Module 4 - Forecast ML
------------------------
Trains a small regression model per product using:
    features = [month_index, is_event_month, event_impact_pct]
    target   = total quantity sold that month

This is intentionally simple (RandomForest on monthly aggregates) so it
trains instantly on demo-sized data, but it demonstrably behaves
differently from a plain trend model because the event flag/impact
features let it learn that events cause spikes.
"""

from datetime import datetime, timedelta
import numpy as np
from sklearn.ensemble import RandomForestRegressor

from module2_sales import get_sales_history
from module3_events import events_for_product
from config import get_db


def _monthly_series_with_events(product, months_back=8):
    """Build (month_index, is_event, impact_pct) -> qty rows for training,
    by scanning daily sales and flagging months that contained an event
    (using the event's historical impact_pct as a feature)."""
    history = get_sales_history(product, days=months_back * 31)
    if not history:
        return []

    event_docs = events_for_product(product)
    event_months = {}
    for e in event_docs:
        month_key = e["date"][:7]
        event_months[month_key] = max(event_months.get(month_key, 0), e["impact_pct"])

    monthly_qty = {}
    for row in history:
        month = row["date"][:7]
        monthly_qty[month] = monthly_qty.get(month, 0) + row["quantity"]

    months_sorted = sorted(monthly_qty.keys())
    rows = []
    for i, month in enumerate(months_sorted):
        is_event = 1 if month in event_months else 0
        impact_pct = event_months.get(month, 0)
        rows.append((i, is_event, impact_pct, monthly_qty[month]))
    return rows


def train_and_forecast(product, upcoming_impact_pct=0):
    """Returns predicted next-month demand for `product`.
    upcoming_impact_pct: pass the impact_pct of an event landing in the
    forecast month (0 if no event)."""
    rows = _monthly_series_with_events(product)

    if len(rows) < 3:
        # Not enough history yet -> fall back to a naive average
        history = get_sales_history(product, days=90)
        avg = np.mean([r["quantity"] for r in history]) * 30 if history else 50
        return round(avg * (1 + upcoming_impact_pct / 100), 1)

    X = np.array([[r[0], r[1], r[2]] for r in rows])
    y = np.array([r[3] for r in rows])

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    next_month_index = rows[-1][0] + 1
    is_event = 1 if upcoming_impact_pct > 0 else 0
    X_pred = np.array([[next_month_index, is_event, upcoming_impact_pct]])

    prediction = model.predict(X_pred)[0]
    return round(float(prediction), 1)


def save_forecast(product, prediction):
    db = get_db()
    db.forecast.update_one(
        {"product": product},
        {"$set": {"product": product, "prediction": prediction}},
        upsert=True,
    )


if __name__ == "__main__":
    for product in ["Laptop", "TV", "Mobile"]:
        pred_no_event = train_and_forecast(product, upcoming_impact_pct=0)
        pred_diwali = train_and_forecast(product, upcoming_impact_pct=200)
        print(f"{product}: baseline forecast = {pred_no_event}, "
              f"with Diwali-level event = {pred_diwali}")
        save_forecast(product, pred_diwali)
