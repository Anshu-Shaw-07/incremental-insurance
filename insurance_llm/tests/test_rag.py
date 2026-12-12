from unittest.mock import patch, MagicMock

from langchain_core.documents import Document

from src.rag.evaluator import recall_at_k, reciprocal_rank
from src.rag.hybrid_search import get_document_id
from src.rag.reranker import rerank_documents
from src.rag.metadata_filter import filtered_search


# Test 1: Recall@K
def test_recall():
    retrieved = ["POL-001", "POL-002"]
    expected = ["POL-001"]

    assert recall_at_k(retrieved, expected) == 1.0


# Test 2: MRR
def test_mrr():
    retrieved = ["POL-002", "POL-001"]
    expected = ["POL-001"]

    assert reciprocal_rank(retrieved, expected) == 0.5


# Test 3: No matching documents
def test_no_match():
    retrieved = ["POL-002"]
    expected = ["POL-001"]

    assert recall_at_k(retrieved, expected) == 0


# Test 4: Empty expected sources
def test_empty_expected():
    assert recall_at_k(["POL-001"], []) == 0


# Test 5: Document ID generation
def test_document_id():
    doc = Document(page_content="Insurance policy")

    doc_id = get_document_id(doc)

    assert isinstance(doc_id, str)
    assert len(doc_id) == 64


# Test 6: Empty reranking
def test_empty_reranking():
    assert rerank_documents("Insurance coverage", []) == []


# Test 7: Metadata filtering
def test_metadata_filter():

    fake_db = MagicMock()
    fake_db.similarity_search.return_value = []

    with patch(
        "src.rag.metadata_filter.load_vector_store",
        return_value=fake_db
    ):

        filtered_search(
            "Claim registration",
            source_type="sop",
            department="motor_claims"
        )

    fake_db.similarity_search.assert_called_once_with(
        "Claim registration",
        k=5,
        filter={
            "$and": [
                {"source_type": "sop"},
                {"department": "motor_claims"}
            ]
        }
    )


# Test 8: No results after filtering
def test_metadata_no_results():

    fake_db = MagicMock()
    fake_db.similarity_search.return_value = []

    with patch(
        "src.rag.metadata_filter.load_vector_store",
        return_value=fake_db
    ):

        results = filtered_search(
            "Unknown document",
            source_type="sop",
            department="motor_claims"
        )

    assert results == []