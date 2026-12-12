from src.workflows.claim_graph import graph
from src.workflows.routing import route_assessment
from uuid import uuid4


def run_claim(claim_id):
    return graph.invoke(
        {"claim_id": claim_id, "errors": []},
        config={
            "configurable": {"thread_id": str(uuid4())},
            "recursion_limit": 15
        }
    )


# Test 1: Valid claim
def test_valid_claim():
    result = run_claim("CLM-1004")

    assert result["claim"]["claim_id"] == "CLM-1004"
    assert result["status"] == "ready_for_human_review"
    assert result["estimate"]["total"] == 29500


# Test 2: Unknown claim
def test_unknown_claim():
    result = run_claim("CLM-9999")

    assert result["status"] == "error"
    assert result["errors"]


# Test 3: Expired policy
def test_expired_policy():
    result = run_claim("CLM-1005")

    assert result["status"] == "needs_review"
    assert result["policy_result"]["policy_active_on_date"] is False


# Test 4: Missing evidence
def test_missing_evidence():
    result = run_claim("CLM-1003")

    assert result["status"] == "needs_information"
    assert "close_up_damage_photos" in result["missing_information"]


# Test 5: Routing function
def test_routing():
    state = {
        "claim": {
            "evidence_missing": []
        },
        "policy_result": {
            "ok": True,
            "policy_active_on_date": True
        },
        "retrieved_evidence": [
            {"document_id": "POL-001", "page": 1}
        ],
        "errors": []
    }

    result = route_assessment(state)

    assert result["status"] == "ready_for_human_review"