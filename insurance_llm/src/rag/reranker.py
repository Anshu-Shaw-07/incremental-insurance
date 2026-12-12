"""Day 33: reranker implementation goes here."""
from sentence_transformers import CrossEncoder

from src.rag.hybrid_search import hybrid_search


model = None


def rerank_documents(query, documents, k=3):

    global model

    if not documents:
        return []

    if model is None:
        model = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

    pairs = [
        (query, doc.page_content)
        for doc in documents
    ]

    scores = model.predict(pairs)

    ranked = sorted(
        zip(documents, scores),
        key=lambda x: x[1],
        reverse=True
    )

    return [doc for doc, score in ranked[:k]]


if __name__ == "__main__":

    query = "What does comprehensive motor insurance cover?"

    documents = hybrid_search(query, k=5)

    print("Before reranking:")
    for doc in documents:
        print(doc.metadata.get("document_id"))

    results = rerank_documents(query, documents)

    print("\nAfter reranking:")
    for doc in results:
        print(doc.metadata.get("document_id"))
