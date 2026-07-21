"""
RAG engine that embeds the WooCommerce knowledge base into ChromaDB
and retrieves the most relevant entries for a given support message.
"""

import json
import os

import chromadb
from chromadb.utils import embedding_functions

from config import settings

# Singleton collection reference
_collection = None


def _get_collection() -> chromadb.Collection:
    """Return the ChromaDB collection, creating and populating it if needed."""
    global _collection
    if _collection is not None:
        return _collection

    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.EMBEDDING_MODEL
    )

    client = chromadb.PersistentClient(path=settings.CHROMA_DIR)
    _collection = client.get_or_create_collection(
        name="woo_kb",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    # Populate if empty
    if _collection.count() == 0:
        _ingest_knowledge()

    return _collection


def _ingest_knowledge():
    """Load the WooCommerce knowledge base JSON and embed it into ChromaDB."""
    kb_path = os.path.join(settings.KNOWLEDGE_DIR, "woocommerce_kb.json")
    if not os.path.exists(kb_path):
        raise FileNotFoundError(f"Knowledge base not found at {kb_path}")

    with open(kb_path, "r") as f:
        entries = json.load(f)

    ids = []
    documents = []
    metadatas = []

    for entry in entries:
        # Build a searchable document that combines symptoms, diagnostics, and solutions
        # so the embedding captures the full context of each issue.
        symptoms_text = " | ".join(entry["common_symptoms"])
        diag_text = " ".join(entry["diagnostic_steps"])
        solutions_text = " ".join(entry["common_solutions"])

        doc = (
            f"Category: {entry['category']} — {entry['subcategory']}\n"
            f"Issue: {entry['title']}\n"
            f"Severity: {entry['severity']}\n"
            f"Customer says: {symptoms_text}\n"
            f"Diagnostic steps: {diag_text}\n"
            f"Solutions: {solutions_text}\n"
            f"Docs: {', '.join(entry['doc_links'])}"
        )

        ids.append(entry["id"])
        documents.append(doc)
        metadatas.append(
            {
                "category": entry["category"],
                "subcategory": entry["subcategory"],
                "severity": entry["severity"],
                "title": entry["title"],
                "doc_links": json.dumps(entry["doc_links"]),
            }
        )

    _collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Ingested {len(ids)} knowledge base entries into ChromaDB.")


def retrieve(query: str, top_k: int = 3) -> list[dict]:
    """
    Retrieve the top-k most relevant knowledge base entries for a query.
    Returns a list of dicts with 'document', 'metadata', and 'distance'.
    """
    collection = _get_collection()
    results = collection.query(query_texts=[query], n_results=top_k)

    retrieved = []
    for i in range(len(results["ids"][0])):
        retrieved.append(
            {
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i] if results["distances"] else None,
            }
        )

    return retrieved
