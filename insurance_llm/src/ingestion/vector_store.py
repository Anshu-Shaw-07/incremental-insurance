from pathlib import Path
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()

DB_PATH = "storage/chroma_db"
COLLECTION = "knowledgehub"


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001"
    )


def create_vector_store(chunks):
    Path(DB_PATH).mkdir(parents=True, exist_ok=True)

    db = Chroma(
        collection_name=COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=DB_PATH
    )

    # Stable IDs prevent duplicate chunks on repeated ingestion.
    import hashlib

    ids = [
        hashlib.sha256(
            (
                str(chunk.metadata.get("source", "")) +
                str(chunk.metadata.get("page", "")) +
                chunk.page_content
            ).encode("utf-8")
        ).hexdigest()
        for chunk in chunks
    ]

    if chunks:
        db.add_documents(chunks, ids=ids)

    print("Chunks stored:", len(chunks))
    return db


def load_vector_store():
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=DB_PATH
    )


def search_documents(query, k=3):
    db = load_vector_store()
    return db.similarity_search_with_score(query, k=k)

if __name__ == "__main__":
    from src.ingestion.loader import load_documents
    from src.ingestion.metadata import normalize_metadata
    from src.ingestion.chunker import split_documents

    documents = load_documents("data/raw")
    documents = normalize_metadata(documents)

    chunks = split_documents(documents, 1000, 150)

    create_vector_store(chunks)