"""
Module 7 - AI Decision Agent
------------------------------
Ties every other module together into the workflow described in the
architecture doc:

    Manager asks
      -> Read Inventory
      -> Read Sales
      -> Check Upcoming Events
      -> Forecast Demand
      -> Search Company Policy
      -> Gemini generates recommendation
      -> Show answer
"""

from module1_inventory import get_product
from module4_forecast_ml import train_and_forecast, save_forecast
from module5_event_engine import next_event_for_product
from module6_vector_search import local_vector_search
from config import get_gemini_model


def build_context(product):
    """Gather everything the LLM needs to reason about one product."""
    inventory = get_product(product)
    event = next_event_for_product(product)
    impact_pct = event["expected_increase_pct"] if event else 0

    forecast = train_and_forecast(product, upcoming_impact_pct=impact_pct)
    save_forecast(product, forecast)

    policy_query = f"What is our stocking policy for {product} around a festival or promotion?"
    policy_hits = local_vector_search(policy_query, top_k=1)
    policy_text = policy_hits[0]["text"] if policy_hits else "No specific policy found."

    return {
        "inventory": inventory,
        "event": event,
        "forecast": forecast,
        "policy": policy_text,
    }


def recommend_reorder(product, use_gemini=True):
    """Return a plain-language recommendation + the raw numbers behind it."""
    ctx = build_context(product)

    current_stock = ctx["inventory"]["stock"] if ctx["inventory"] else 0
    forecast = ctx["forecast"]
    reorder_qty = max(round(forecast - current_stock), 0)

    if not use_gemini:
        # Deterministic fallback so the module works without an API key.
        event_note = (
            f"{ctx['event']['event']} in {ctx['event']['days_left']} days "
            f"(expected +{ctx['event']['expected_increase_pct']}% demand)."
            if ctx["event"] else "No major upcoming event."
        )
        explanation = (
            f"Forecasted demand for {product} is {forecast} units. "
            f"Current stock is {current_stock}. {event_note} "
            f"Policy note: {ctx['policy']} "
            f"Recommended reorder quantity: {reorder_qty} units."
        )
        return {"reorder_qty": reorder_qty, "forecast": forecast, "explanation": explanation}

    prompt = f"""
You are an inventory planning assistant. Given this data, write a short
(3-4 sentence) recommendation for a store manager, in plain language.

Product: {product}
Current stock: {current_stock}
Forecasted demand for next period: {forecast}
Upcoming event: {ctx['event']}
Relevant company policy: {ctx['policy']}
Suggested reorder quantity (already calculated): {reorder_qty}

Explain WHY this reorder quantity makes sense, referencing the event and
policy where relevant. Do not just repeat the numbers - interpret them.
"""
    model = get_gemini_model()
    response = model.generate_content(prompt)
    explanation = response.text.strip()

    return {"reorder_qty": reorder_qty, "forecast": forecast, "explanation": explanation}


def answer_question(question):
    """Free-form Q&A grounded in the knowledge base (RAG-style)."""
    hits = local_vector_search(question, top_k=2)
    context = "\n\n".join(f"{h['title']}: {h['text']}" for h in hits)

    model = get_gemini_model()
    prompt = f"""
Answer the manager's question using only the context below. If the
context doesn't cover it, say so honestly.

Context:
{context}

Question: {question}
"""
    response = model.generate_content(prompt)
    return response.text.strip()


if __name__ == "__main__":
    # use_gemini=False so this runs even without an API key configured
    result = recommend_reorder("Laptop", use_gemini=False)
    print("Reorder quantity:", result["reorder_qty"])
    print("Explanation:", result["explanation"])
