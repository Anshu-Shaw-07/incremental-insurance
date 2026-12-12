from src.ingestion.vector_store import load_vector_store


# Roles and their allowed access levels
ROLE_ACCESS = {
    "shared": ["shared"],
    "claims_officer": ["shared", "claims_officer"],
    "claims_reviewer": ["shared", "claims_officer", "claims_reviewer"]
}


def filtered_search(query, source_type, department, role, k=5):

    # Validate inputs
    if role not in ROLE_ACCESS:
        raise ValueError("Invalid role")

    if not source_type or not department:
        raise ValueError("Source type and department are required")

    # Load existing ChromaDB
    db = load_vector_store()

    # Apply metadata and role filters
    filters = {
        "$and": [
            {"source_type": source_type},
            {"department": department},
            {"access_level": {"$in": ROLE_ACCESS[role]}}
        ]
    }

    results = db.similarity_search(
        query,
        k=k,
        filter=filters
    )

    return results


if __name__ == "__main__":

    query = "What documents are required for claim registration?"

    # Search without filters (comparison only)
    db = load_vector_store()
    normal_results = db.similarity_search(query, k=5)

    print("\nWITHOUT FILTER:")
    for doc in normal_results:
        print(doc.metadata.get("document_id"))

    # Search with metadata and role filters
    filtered_results = filtered_search(
    query="Summarise historical claim HIST-001",
    source_type="historical_claim",
    department="motor_claims",
    role="claims_officer"
)

    print("\nWITH FILTER:")
    for doc in filtered_results:
        print(
            doc.metadata.get("document_id"),
            doc.metadata.get("source_type"),
            doc.metadata.get("department"),
            doc.metadata.get("access_level")
        )