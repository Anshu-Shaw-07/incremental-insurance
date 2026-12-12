"""Day 33: evaluator implementation goes here."""
import json
from src.rag.retriever import retrieve_documents


def recall_at_k(retrieved_ids, expected_ids):

    if not expected_ids:
        return 0

    matches = set(retrieved_ids) & set(expected_ids)

    return len(matches) / len(set(expected_ids))


def reciprocal_rank(retrieved_ids, expected_ids):

    for rank, doc_id in enumerate(retrieved_ids, start=1):

        if doc_id in expected_ids:
            return 1 / rank

    return 0


def evaluate_retrieval(question, expected_ids, k=5):

    documents = retrieve_documents(question, k=k)

    retrieved_ids = [
        doc.metadata.get("document_id")
        for doc in documents
    ]

    return {
        "retrieved": retrieved_ids,
        "recall": recall_at_k(retrieved_ids, expected_ids),
        "mrr": reciprocal_rank(retrieved_ids, expected_ids)
    }


def evaluate_golden_dataset():

    with open(
        "data/evaluation/rag_golden_questions.json",
        encoding="utf-8"
    ) as file:
        questions = json.load(file)

    total_recall = 0
    total_mrr = 0
    evaluated = 0

    for item in questions:

        question = item["question"]
        expected = item["expected_sources"]

        # Unanswerable questions are evaluated separately
        if item.get("unanswerable", False):
            print(f"\n{item['id']}: Unanswerable question")
            continue

        result = evaluate_retrieval(question, expected)

        print(f"\n{item['id']}: {question}")
        print("Expected:", expected)
        print("Retrieved:", result["retrieved"])
        print("Recall@5:", result["recall"])
        print("Reciprocal Rank:", result["mrr"])

        total_recall += result["recall"]
        total_mrr += result["mrr"]
        evaluated += 1

    if evaluated:
        print("\nFINAL EVALUATION")
        print("Questions evaluated:", evaluated)
        print("Average Recall@5:", round(total_recall / evaluated, 3))
        print("MRR:", round(total_mrr / evaluated, 3))


if __name__ == "__main__":
    evaluate_golden_dataset()
