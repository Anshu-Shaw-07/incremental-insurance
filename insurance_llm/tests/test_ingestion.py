"""Add ingestion tests as part of Day 32."""
import pytest
from langchain_core.documents import Document

from src.ingestion.loader import load_documents
from src.ingestion.metadata import normalize_metadata
from src.ingestion.chunker import split_documents


# Test 1: Document loading
def test_loader():
    documents = load_documents("data/raw")

    assert len(documents) > 0


# Test 2: Metadata
def test_metadata():
    documents = [
        Document(
            page_content="Insurance policy",
            metadata={"source": "POL-001.pdf", "page": 0}
        )
    ]

    result = normalize_metadata(documents)

    assert result[0].metadata["document_id"] == "POL-001"
    assert result[0].metadata["page"] == 1


# Test 3: Chunking
def test_chunking():
    documents = [
        Document(page_content="Insurance coverage. " * 100)
    ]

    chunks = split_documents(documents, 100, 20)

    assert len(chunks) > 1
    assert all(len(chunk.page_content) <= 100 for chunk in chunks)


# Test 4: Empty documents
def test_empty_documents():
    chunks = split_documents([], 500, 50)

    assert chunks == []


# Test 5: Missing folder
def test_missing_folder():
    documents = load_documents("data/does_not_exist")

    assert documents == []
