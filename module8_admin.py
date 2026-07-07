"""
Module 8 - Admin helper for creating products and timeline events.
"""

from module1_inventory import add_product
from module3_events import add_event


def create_product(name, stock, supplier, price, safety_stock=10):
    return add_product(name, stock, supplier, price, safety_stock)


def create_timeline_event(event, date, category, impact, impact_pct, products):
    return add_event(event, date, category, impact, impact_pct, products)
