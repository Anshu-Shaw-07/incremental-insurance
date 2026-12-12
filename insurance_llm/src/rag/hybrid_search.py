"""Day 33: hybrid_search implementation goes here."""
import hashlib

from rank_bm25 import BM25Okapi

from src.ingestion.vector_store import load_vector_store
from src.rag.retriever import retrieve_documents


def get_document_id(doc):
    text = doc.page_content.encode("utf-8")
    return hashlib.sha256(text).hexdigest()


def bm25_search(query, k=5):

    db = load_vector_store()

    data = db.get(include=["documents", "metadatas"])

    from langchain_core.documents import Document

    documents = [
        Document(page_content=text, metadata=metadata or {})
        for text, metadata in zip(
            data["documents"],
            data["metadatas"]
        )
    ]

    if not documents:
        return []

    tokenized = [
        doc.page_content.lower().split()
        for doc in documents
    ]

    bm25 = BM25Okapi(tokenized)

    scores = bm25.get_scores(query.lower().split())

    ranked = sorted(
        zip(documents, scores),
        key=lambda x: x[1],
        reverse=True
    )

    return [doc for doc, score in ranked[:k]]


def hybrid_search(query, k=5):

    dense_docs = retrieve_documents(query, k=k)
    sparse_docs = bm25_search(query, k=k)

    scores = {}
    documents = {}

    for results in [dense_docs, sparse_docs]:

        for rank, doc in enumerate(results, start=1):

            doc_id = get_document_id(doc)

            scores[doc_id] = scores.get(doc_id, 0) + 1 / (60 + rank)

            documents[doc_id] = doc

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [documents[doc_id] for doc_id in ranked_ids[:k]]


if __name__ == "__main__":

    query = "What does comprehensive motor insurance cover?"

    results = hybrid_search(query)

    for doc in results:
        print("\n", doc.page_content[:200])
        print("Source:", doc.metadata.get("document_id"))
