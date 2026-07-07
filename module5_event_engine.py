"""
Module 5 - Event Engine
-------------------------
Looks at today's date, finds upcoming events, and works out which
products are affected and by how much - the "Today -> Upcoming events
-> Products affected -> Expected demand increase" pipeline from the
architecture doc.
"""

from datetime import datetime
from module3_events import upcoming_events


def days_until(date_str):
    target = datetime.strptime(date_str, "%Y-%m-%d")
    return (target - datetime.utcnow()).days


def get_event_impacts(days_ahead=45):
    """
    Returns a list like:
    [
      {
        "event": "Diwali",
        "days_left": 20,
        "impact": "High",
        "products": [
            {"product": "Laptop", "expected_increase_pct": 200},
            ...
        ]
      },
      ...
    ]
    """
    events = upcoming_events(days_ahead=days_ahead)
    results = []
    for e in events:
        results.append({
            "event": e["event"],
            "date": e["date"],
            "days_left": days_until(e["date"]),
            "category": e["category"],
            "impact": e["impact"],
            "products": [
                {"product": p, "expected_increase_pct": e["impact_pct"]}
                for p in e["products"]
            ],
        })
    return results


def next_event_for_product(product, days_ahead=45):
    """The single most imminent event affecting a given product, or None."""
    impacts = get_event_impacts(days_ahead=days_ahead)
    relevant = [
        {**imp, "expected_increase_pct": pp["expected_increase_pct"]}
        for imp in impacts
        for pp in imp["products"]
        if pp["product"] == product
    ]
    if not relevant:
        return None
    return sorted(relevant, key=lambda r: r["days_left"])[0]


if __name__ == "__main__":
    for impact in get_event_impacts():
        print(f"{impact['event']} in {impact['days_left']} days "
              f"({impact['impact']} impact)")
        for p in impact["products"]:
            print(f"    {p['product']}: +{p['expected_increase_pct']}%")

    print("\nNext event affecting Laptop:")
    print(next_event_for_product("Laptop"))
