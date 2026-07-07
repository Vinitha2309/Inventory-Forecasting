"""
dashboard.py
------------
Streamlit UI with four tabs: Inventory, Forecast, Events, AI Chat.
Run with:  streamlit run dashboard.py
"""

import streamlit as st

from module1_inventory import list_products, low_stock_products, seed_sample_products
from module2_sales import monthly_totals, seed_sample_sales
from module3_events import upcoming_events, seed_sample_events
from module5_event_engine import get_event_impacts
from module6_vector_search import seed_sample_knowledge
from module7_ai_agent import recommend_reorder, answer_question

st.set_page_config(page_title="Event-Aware Inventory Agent", layout="wide")
st.title("📦 Event-Aware Inventory Forecasting Agent")

with st.sidebar:
    st.header("Demo setup")
    if st.button("Seed sample data (run once)"):
        seed_sample_products()
        seed_sample_sales()
        seed_sample_events()
        seed_sample_knowledge()
        st.success("Sample products, sales, events, and policy docs loaded.")

    use_gemini = st.checkbox("Use Gemini for explanations", value=False,
                              help="Requires GEMINI_API_KEY to be set. "
                                   "Leave off to use the offline fallback.")

tab1, tab2, tab3, tab4 = st.tabs(["Inventory", "Forecast", "Events", "AI Chat"])

with tab1:
    st.subheader("Current Inventory")
    products = list_products()
    if products:
        st.dataframe(products, use_container_width=True)
    else:
        st.info("No products yet — seed sample data from the sidebar.")

    st.subheader("⚠️ Low Stock Alerts")
    low = low_stock_products()
    if low:
        st.warning(f"{len(low)} product(s) at or below safety stock.")
        st.dataframe(low, use_container_width=True)
    else:
        st.success("All products are above their safety stock level.")

with tab2:
    st.subheader("Demand Forecast & Reorder Recommendation")
    products = list_products()
    if products:
        product_name = st.selectbox("Choose a product", [p["name"] for p in products])
        if st.button("Get recommendation"):
            with st.spinner("Reading inventory, sales, events, and policy..."):
                result = recommend_reorder(product_name, use_gemini=use_gemini)
            st.metric("Forecasted demand (next period)", result["forecast"])
            st.metric("Recommended reorder quantity", result["reorder_qty"])
            st.write(result["explanation"])
    else:
        st.info("Seed sample data first.")

with tab3:
    st.subheader("Upcoming Events & Expected Impact")
    impacts = get_event_impacts()
    if impacts:
        for imp in impacts:
            with st.expander(f"{imp['event']} — {imp['days_left']} days left "
                              f"({imp['impact']} impact)"):
                st.write(f"Category: {imp['category']}")
                for p in imp["products"]:
                    st.write(f"- {p['product']}: expected +{p['expected_increase_pct']}% demand")
    else:
        st.info("No upcoming events found — seed sample data first.")

with tab4:
    st.subheader("Ask the AI Agent")
    question = st.text_input(
        "e.g. 'Why should I reorder laptops?' or 'What is our Diwali stocking policy?'"
    )
    if st.button("Ask") and question:
        with st.spinner("Thinking..."):
            if use_gemini:
                answer = answer_question(question)
            else:
                answer = ("Offline mode: enable 'Use Gemini' in the sidebar and "
                          "set GEMINI_API_KEY to get a generated answer. For now, "
                          "check the Forecast tab for a deterministic recommendation.")
        st.write(answer)
