"""
Module 1 - Inventory Management
--------------------------------
CRUD operations for the `products` collection.

Document shape:
{
    "name": "Laptop",
    "stock": 60,
    "supplier": "Dell",
    "price": 55000,
    "safety_stock": 20
}
"""

from config import get_db


def add_product(name, stock, supplier, price, safety_stock=10):
    db = get_db()
    doc = {
        "name": name,
        "stock": stock,
        "supplier": supplier,
        "price": price,
        "safety_stock": safety_stock,
    }
    db.products.update_one({"name": name}, {"$set": doc}, upsert=True)
    return doc


def update_stock(name, delta):
    """delta can be negative (sale) or positive (restock)."""
    db = get_db()
    db.products.update_one({"name": name}, {"$inc": {"stock": delta}})
    return get_product(name)


def get_product(name):
    db = get_db()
    return db.products.find_one({"name": name}, {"_id": 0})


def list_products():
    db = get_db()
    return list(db.products.find({}, {"_id": 0}))


def low_stock_products():
    """Products at or below their safety stock level."""
    db = get_db()
    products = db.products.find({}, {"_id": 0})
    return [p for p in products if p["stock"] <= p.get("safety_stock", 0)]


def seed_sample_products():
    sample = [
        ("Laptop", 60, "Dell", 55000, 30),
        ("TV", 25, "Samsung", 40000, 10),
        ("Mobile", 100, "Xiaomi", 15000, 40),
        ("LED Lights", 15, "Philips", 500, 20),
        ("Bag", 40, "American Tourister", 1200, 15),
    ]
    for name, stock, supplier, price, safety in sample:
        add_product(name, stock, supplier, price, safety)
    return list_products()


if __name__ == "__main__":
    seed_sample_products()
    print("Seeded products:")
    for p in list_products():
        print(" ", p)
    print("\nLow stock alerts:", low_stock_products())
