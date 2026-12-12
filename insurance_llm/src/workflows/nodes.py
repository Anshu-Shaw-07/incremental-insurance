from src.tools.claims import get_claim_details
from src.tools.policy import lookup_policy_coverage
from src.tools.estimates import calculate_repair_estimate
from src.rag.metadata_filter import filtered_search
import time


def load_claim(state):
    result = get_claim_details(state["claim_id"])

    if not result["ok"]:
        return {
            "status": "error",
            "errors": ["Claim not found"]
        }

    return {"claim": result["claim"]}


def check_policy(state):
    claim = state["claim"]

    result = lookup_policy_coverage(
        claim["policy_number"],
        claim["incident_date"],
        claim["damage_type"]
    )

    return {"policy_result": result}


# def retrieve_evidence(state):
#     claim = state["claim"]

#     documents = filtered_search(
#         query=claim["reported_description"],
#         source_type="policy",
#         department="motor_claims",
#         role="claims_reviewer"
#     )

#     evidence = [
#         {
#             "text": doc.page_content,
#             "document_id": doc.metadata.get("document_id"),
#             "page": doc.metadata.get("page")
#         }
#         for doc in documents
#     ]

#     return {"retrieved_evidence": evidence}
def retrieve_evidence(state):
    claim = state["claim"]

    # Maximum 2 attempts
    for attempt in range(2):
        try:
            documents = filtered_search(
                query=claim["reported_description"],
                source_type="policy",
                department="motor_claims",
                role="claims_reviewer"
            )

            evidence = [
                {
                    "text": doc.page_content,
                    "document_id": doc.metadata.get("document_id"),
                    "page": doc.metadata.get("page")
                }
                for doc in documents
            ]

            return {"retrieved_evidence": evidence}

        except (TimeoutError, ConnectionError):
            if attempt == 0:
                time.sleep(1)

        except Exception:
            return {
                "retrieved_evidence": [],
                "errors": ["Evidence retrieval failed"]
            }

    return {
        "retrieved_evidence": [],
        "errors": ["Evidence retrieval temporarily unavailable"]
    }


def calculate_estimate(state):
    claim = state["claim"]

    result = calculate_repair_estimate(
        claim["damage_type"],
        claim["vehicle_type"],
        claim["severity"]
    )

    return {"estimate": result}


def prepare_assessment(state):
    claim = state["claim"]

    missing = claim.get("evidence_missing", [])

    report = {
        "claim_id": state["claim_id"],
        "summary": claim["reported_description"],
        "policy_result": state.get("policy_result"),
        "citations": state.get("retrieved_evidence", []),
        "missing_information": missing,
        "estimate": state.get("estimate"),
        "uncertainty": "Preliminary assessment. Human review required."
    }

    return {
        "preliminary_report": report,
        "missing_information": missing
    }
from langgraph.types import interrupt


def human_review(state):

    decision = interrupt({
        "claim_id": state["claim_id"],
        "report": state["preliminary_report"],
        "message": "Waiting for human review"
    })

    return {
        "reviewer_decision": decision["decision"],
        "reviewer_comments": decision.get("comments", ""),
        "assessment_review_status": decision["decision"]
    }
