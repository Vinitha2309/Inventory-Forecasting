"""
Stock Manifest — Event-Aware Inventory Agent
Full backend for index.html.
 
Run with:
    pip install fastapi uvicorn --break-system-packages
    python api_server.py
 
Then open:
    http://127.0.0.1:8000/
"""
 
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional
 
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
 
app = FastAPI(title="Stock Manifest API")
 
# ---------------------------------------------------------------------------
# CORS — allows the HTML page to call this API even if opened from a
# slightly different origin (file://, 127.0.0.1 vs localhost, etc).
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
 
# ---------------------------------------------------------------------------
# In-memory "database" — resets every time you restart the server.
# Seeded with the same sample data your frontend already falls back to,
# so the page looks identical whether or not the backend is running.
# ---------------------------------------------------------------------------
products_db = [
    {"name": "Laptop", "stock": 60, "supplier": "Dell", "price": 55000, "safety_stock": 30},
    {"name": "TV", "stock": 25, "supplier": "Samsung", "price": 32000, "safety_stock": 10},
    {"name": "Mobile", "stock": 100, "supplier": "Xiaomi", "price": 15000, "safety_stock": 40},
    {"name": "LED Lights", "stock": 15, "supplier": "Philips", "price": 500, "safety_stock": 20},
    {"name": "Bag", "stock": 40, "supplier": "American Tourister", "price": 2500, "safety_stock": 15},
]
 
events_db = [
    {
        "event": "Weekend Flash Sale",
        "date": "2026-07-12",
        "category": "Promotion",
        "impact": "Low",
        "impact_pct": 20,
        "products": [
            {"product": "Mobile", "expected_increase_pct": 20},
            {"product": "Bag", "expected_increase_pct": 20},
        ],
    },
    {
        "event": "Black Friday",
        "date": "2026-07-17",
        "category": "Promotion",
        "impact": "High",
        "impact_pct": 220,
        "products": [
            {"product": "Laptop", "expected_increase_pct": 220},
            {"product": "TV", "expected_increase_pct": 220},
            {"product": "Mobile", "expected_increase_pct": 220},
        ],
    },
    {
        "event": "Diwali",
        "date": "2026-07-27",
        "category": "Festival",
        "impact": "High",
        "impact_pct": 200,
        "products": [
            {"product": "Laptop", "expected_increase_pct": 200},
            {"product": "TV", "expected_increase_pct": 200},
            {"product": "LED Lights", "expected_increase_pct": 200},
            {"product": "Mobile", "expected_increase_pct": 200},
        ],
    },
    {
        "event": "College Reopening",
        "date": "2026-08-11",
        "category": "Seasonal",
        "impact": "Medium",
        "impact_pct": 60,
        "products": [
            {"product": "Laptop", "expected_increase_pct": 60},
            {"product": "Bag", "expected_increase_pct": 60},
        ],
    },
]
 
 
# ---------------------------------------------------------------------------
# Request/response models
# ---------------------------------------------------------------------------
class ProductIn(BaseModel):
    name: str
    stock: int = 0
    supplier: str
    price: float = 0
    safety_stock: int = 10
 
 
class EventIn(BaseModel):
    event: str
    date: str
    category: str = "Festival"
    impact: str = "Medium"
    impact_pct: float = 0
    products: List[str] = Field(default_factory=list)
 
 
class ChatIn(BaseModel):
    question: str
 
 
# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def with_low_stock(p: dict) -> dict:
    return {**p, "low_stock": p["stock"] <= p["safety_stock"]}
 
 
def days_left_for(event_date_str: str) -> int:
    try:
        event_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
    except ValueError:
        return 9999
    return (event_date - date.today()).days
 
 
def with_days_left(e: dict) -> dict:
    return {**e, "days_left": days_left_for(e["date"])}
 
 
def find_product(name: str) -> Optional[dict]:
    for p in products_db:
        if p["name"].lower() == name.lower():
            return p
    return None
 
 
# ---------------------------------------------------------------------------
# Product routes
# ---------------------------------------------------------------------------
@app.get("/api/products")
def get_products():
    return {"products": [with_low_stock(p) for p in products_db]}
 
 
@app.post("/api/products")
def create_product(payload: ProductIn):
    if find_product(payload.name):
        raise HTTPException(status_code=400, detail="Product already exists")
    new_product = payload.model_dump()
    products_db.append(new_product)
    return {"product": with_low_stock(new_product)}
 
 
# ---------------------------------------------------------------------------
# Event routes
# ---------------------------------------------------------------------------
@app.get("/api/events")
def get_events():
    return {"events": [with_days_left(e) for e in events_db]}
 
 
@app.post("/api/events")
def create_event(payload: EventIn):
    new_event = {
        "event": payload.event,
        "date": payload.date,
        "category": payload.category,
        "impact": payload.impact,
        "impact_pct": payload.impact_pct,
        "products": [
            {"product": name, "expected_increase_pct": payload.impact_pct}
            for name in payload.products
        ],
    }
    events_db.append(new_event)
    return {"event": with_days_left(new_event)}
 
 
# ---------------------------------------------------------------------------
# Forecast route
# ---------------------------------------------------------------------------
@app.get("/api/forecast/{product_name}")
def get_forecast(product_name: str):
    product = find_product(product_name)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
 
    stock = product["stock"]
    base_demand = max(stock * 0.5, 10)
 
    # Find the most impactful upcoming event (next 45 days) touching this product
    relevant_boosts = []
    for e in events_db:
        dleft = days_left_for(e["date"])
        if 0 <= dleft <= 45:
            for p in e["products"]:
                if p["product"].lower() == product_name.lower():
                    relevant_boosts.append((dleft, e["event"], p["expected_increase_pct"]))
 
    if relevant_boosts:
        dleft, event_name, pct = max(relevant_boosts, key=lambda x: x[2])
        forecast = round(base_demand * (1 + pct / 100))
        reorder_qty = max(round(forecast - stock), 0)
        explanation = (
            f"{event_name} starts in {dleft} days. Historical sales increase by roughly "
            f"{int(pct)}% during this event. Current stock is {stock}, forecasted demand is "
            f"{forecast}, so a reorder of {reorder_qty} units is recommended."
            if reorder_qty > 0
            else
            f"{event_name} starts in {dleft} days, but current stock of {stock} already "
            f"covers forecasted demand of {forecast}. No reorder needed yet."
        )
    else:
        forecast = round(base_demand)
        reorder_qty = max(round(forecast - stock), 0)
        explanation = (
            f"No major events are scheduled in the next 45 days. Based on baseline demand, "
            f"forecasted need is {forecast} units against current stock of {stock}."
        )
 
    return {
        "product": product["name"],
        "stock": stock,
        "forecast": forecast,
        "reorder_qty": reorder_qty,
        "explanation": explanation,
    }
 
 
# ---------------------------------------------------------------------------
# Chat route (very simple rule-based responder — swap in a real LLM call if desired)
# ---------------------------------------------------------------------------
@app.post("/api/chat")
def chat(payload: ChatIn):
    q = payload.question.strip().lower()
 
    # Try to find a product mentioned in the question and answer with its forecast
    for p in products_db:
        if p["name"].lower() in q and ("reorder" in q or "stock" in q or "forecast" in q):
            forecast_data = get_forecast(p["name"])
            return {"answer": forecast_data["explanation"]}
 
    if "diwali" in q and "policy" in q:
        return {
            "answer": "Increase stock of laptops, TVs, and LED lights by 40% before Diwali, "
                      "and place supplier orders at least three weeks in advance."
        }
 
    if "diwali" in q and ("sell" in q or "best" in q):
        diwali = next((e for e in events_db if e["event"].lower() == "diwali"), None)
        if diwali:
            names = ", ".join(p["product"] for p in diwali["products"])
            return {"answer": f"During Diwali, the products with the highest expected demand increase are: {names}."}
 
    upcoming = sorted(
        (with_days_left(e) for e in events_db if with_days_left(e)["days_left"] >= 0),
        key=lambda e: e["days_left"],
    )
    if upcoming:
        next_event = upcoming[0]
        return {
            "answer": f"I don't have a specific answer for that yet. The next upcoming event is "
                      f"{next_event['event']} in {next_event['days_left']} days, with {next_event['impact']} "
                      f"expected impact. Try asking about a specific product's reorder needs."
        }
 
    return {"answer": "I don't have a specific answer for that yet — try asking about a product's stock or an upcoming event."}
 
 
# ---------------------------------------------------------------------------
# Serve the frontend itself, so http://127.0.0.1:8000/ just works
# ---------------------------------------------------------------------------
FRONTEND_DIR = Path(__file__).parent
 
 
@app.get("/")
def serve_index():
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="index.html not found next to api_server.py")
    return FileResponse(index_path)
 
 
if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
 

