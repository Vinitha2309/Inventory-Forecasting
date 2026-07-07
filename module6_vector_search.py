"""
Module 6 - Vector Search (Knowledge Base)
-------------------------------------------
Stores company policy documents and lets the agent semantically search
them, e.g. "What is our Diwali stocking policy?" -> Festival Planning doc.

Two modes are supported:
1. LOCAL (default): TF-IDF + cosine similarity, no external API needed.
   Good enough for a demo and works offline.
2. ATLAS: if you have a MongoDB Atlas cluster with a vector search index
   named "vector_index" on the `embedding` field, you can instead store
   real embeddings (e.g. from Gemini's embedding model) and query with
   the $vectorSearch aggregation stage. See `atlas_vector_search()` below.

Document shape:
{
    "title": "Festival Policy",
    "text": "Increase stock by 40% before Diwali.",
    "embedding": [...]   # only populated if using real embeddings
}
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from config import get_db


SAMPLE_DOCS = [
    ("Festival Planning Policy",
     "Before Diwali, increase stock of laptops, TVs, and LED lights by "
     "40 percent. Place orders with suppliers at least three weeks in "
     "advance to avoid festival season shipping delays."),
    ("Inventory Reorder Policy",
     "Reorder a product whenever current stock falls below its safety "
     "stock level. Standard reorder quantity is enough to cover 30 days "
     "of average demand, adjusted upward for any known upcoming event."),
    ("Supplier Policy",
     "Preferred suppliers get first priority for bulk festival orders. "
     "Dell and Samsung offer expedited delivery within 5 business days "
     "during the October to December peak season."),
    ("Warehouse SOP",
     "High-value electronics such as laptops and TVs must be stored in "
     "the secure section of the warehouse and checked weekly for stock "
     "accuracy against the system count."),
    ("Promotion Stocking Policy",
     "For flash sales and weekend promotions, increase stock by 20 to "
     "30 percent only for the specific products included in the "
     "promotion, not the entire catalog."),
]


def seed_sample_knowledge():
    db = get_db()
    db.knowledge.delete_many({})
    for title, text in SAMPLE_DOCS:
        db.knowledge.insert_one({"title": title, "text": text, "embedding": []})
    return db.knowledge.count_documents({})


def local_vector_search(query, top_k=2):
    """TF-IDF cosine similarity search - no external embedding API needed."""
    db = get_db()
    docs = list(db.knowledge.find({}, {"_id": 0}))
    if not docs:
        return []

    corpus = [d["text"] for d in docs]
    vectorizer = TfidfVectorizer().fit(corpus + [query])
    doc_vectors = vectorizer.transform(corpus)
    query_vector = vectorizer.transform([query])

    scores = cosine_similarity(query_vector, doc_vectors)[0]
    ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)

    return [
        {"title": d["title"], "text": d["text"], "score": round(float(s), 3)}
        for d, s in ranked[:top_k]
    ]


def atlas_vector_search(query_embedding, top_k=2):
    """
    Example of a real MongoDB Atlas $vectorSearch pipeline.
    Requires: an Atlas cluster + a vector search index called
    "vector_index" on the knowledge.embedding field, and documents whose
    `embedding` field was populated with a real embedding model
    (e.g. Gemini's `embed_content`).
    """
    db = get_db()
    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 50,
                "limit": top_k,
            }
        },
        {"$project": {"_id": 0, "title": 1, "text": 1,
                       "score": {"$meta": "vectorSearchScore"}}},
    ]
    return list(db.knowledge.aggregate(pipeline))


if __name__ == "__main__":
    seed_sample_knowledge()
    results = local_vector_search("What is our Diwali stocking policy?")
    for r in results:
        print(f"[{r['score']}] {r['title']} -> {r['text']}")
