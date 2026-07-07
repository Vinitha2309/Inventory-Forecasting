"""
Module 3 - Event Database
--------------------------
The unique part of this project: a collection of upcoming/past events
that affect demand for specific products.

Document shape:
{
    "event": "Diwali",
    "date": "2025-10-20",
    "category": "Festival",
    "impact": "High",          # Low / Medium / High
    "impact_pct": 180,          # historical avg % demand increase
    "products": ["Laptop", "TV", "Mobile"]
}
"""

from datetime import datetime, timedelta
from config import get_db


def add_event(event, date, category, impact, impact_pct, products):
    db = get_db()
    doc = {
        "event": event,
        "date": date,
        "category": category,
        "impact": impact,
        "impact_pct": impact_pct,
        "products": products,
    }
    db.events.update_one({"event": event, "date": date}, {"$set": doc}, upsert=True)
    return doc


def list_events():
    db = get_db()
    return list(db.events.find({}, {"_id": 0}).sort("date", 1))


def upcoming_events(days_ahead=45):
    """Events happening within the next `days_ahead` days."""
    db = get_db()
    today = datetime.utcnow()
    cutoff = (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
    today_str = today.strftime("%Y-%m-%d")
    cursor = db.events.find(
        {"date": {"$gte": today_str, "$lte": cutoff}}, {"_id": 0}
    ).sort("date", 1)
    return list(cursor)


def events_for_product(product):
    db = get_db()
    return list(db.events.find({"products": product}, {"_id": 0}).sort("date", 1))


def seed_sample_events():
    """10-20 sample events, enough for a convincing demo without needing
    a live events API (per the 2-day timeline recommendation)."""
    db = get_db()
    db.events.delete_many({})

    today = datetime.utcnow()

    def in_days(n):
        return (today + timedelta(days=n)).strftime("%Y-%m-%d")

    events = [
        ("Diwali", in_days(20), "Festival", "High", 200, ["Laptop", "TV", "LED Lights", "Mobile"]),
        ("Christmas", in_days(75), "Festival", "High", 150, ["TV", "Mobile", "Bag"]),
        ("Black Friday", in_days(10), "Promotion", "High", 220, ["Laptop", "TV", "Mobile"]),
        ("College Reopening", in_days(35), "Seasonal", "Medium", 60, ["Laptop", "Bag"]),
        ("Republic Day Sale", in_days(50), "Promotion", "Medium", 40, ["TV", "Mobile"]),
        ("Weekend Flash Sale", in_days(5), "Promotion", "Low", 20, ["Mobile", "Bag"]),
        ("Summer Sale", in_days(-40), "Promotion", "Medium", 70, ["TV", "LED Lights"]),
        ("New Year Sale", in_days(85), "Festival", "Medium", 50, ["Laptop", "TV"]),
        ("Monsoon Clearance", in_days(-10), "Promotion", "Low", 25, ["Bag"]),
        ("Diwali (last year)", in_days(-345), "Festival", "High", 190, ["Laptop", "TV", "Mobile"]),
    ]

    for e in events:
        add_event(*e)

    return list_events()


if __name__ == "__main__":
    seed_sample_events()
    print("Upcoming events (next 45 days):")
    for e in upcoming_events():
        print(" ", e)
