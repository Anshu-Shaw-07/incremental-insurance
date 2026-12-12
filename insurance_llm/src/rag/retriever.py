"""Day 33: retriever implementation goes here."""
from src.ingestion.vector_store import load_vector_store


def retrieve_documents(query, k=5):

    db = load_vector_store()

    results = db.similarity_search(query, k=k)

    return results


if __name__ == "__main__":

    query = "What does comprehensive motor insurance cover?"

    documents = retrieve_documents(query)

    for doc in documents:
        print("\nText:", doc.page_content[:300])
        print("Source:", doc.metadata.get("source"))
        print("Page:", doc.metadata.get("page"))
