"""
config.py
---------
Central place for DB connection and API keys.
Everything else in the project imports `get_db()` from here.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(Path(__file__).resolve().parent / ".env")

# ---- MongoDB ----
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", os.environ.get("MONGO_DB_NAME", "inventory_agent"))

_client = None


def get_db():
    """Return a MongoDB database handle (creates the client once)."""
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client[DB_NAME]


# ---- Gemini ----
# Set this in your shell before running:  export GEMINI_API_KEY="..."
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def get_gemini_model(model_name="gemini-1.5-flash"):
    """Lazy import so the rest of the project works even without the
    google-generativeai package installed (e.g. while unit-testing)."""
    import google.generativeai as genai
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
    genai.configure(api_key=GEMINI_API_KEY)
    return genai.GenerativeModel(model_name)
