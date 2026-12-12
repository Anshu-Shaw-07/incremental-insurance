import pytest
from pydantic import ValidationError

from src.tools.claims import get_claim_details
from src.tools.policy import lookup_policy_coverage
from src.tools.estimates import calculate_repair_estimate


# Test 1: Valid claim
def test_valid_claim():
    result = get_claim_details("CLM-1004")

    assert result["ok"] is True
    assert result["claim"]["claim_id"] == "CLM-1004"
    assert result["claim"]["policy_number"] == "POLICY-5004"


# Test 2: Unknown claim
def test_unknown_claim():
    result = get_claim_details("CLM-9999")

    assert result["ok"] is False
    assert result["error_code"] == "CLAIM_NOT_FOUND"


# Test 3: Empty claim ID
def test_invalid_claim():
    with pytest.raises(ValidationError):
        get_claim_details("")


# Test 4: Active comprehensive policy
def test_active_policy():
    result = lookup_policy_coverage(
        "POLICY-5004",
        "2026-10-18",
        "front_bumper"
    )

    assert result["ok"] is True
    assert result["policy_active_on_date"] is True
    assert result["coverage_result"] == "needs_review"
    assert "OD-ACC-001" in result["rule_ids"]


# Test 5: Third-party-only policy
def test_third_party_policy():
    result = lookup_policy_coverage(
        "POLICY-5002",
        "2026-03-18",
        "front_bumper"
    )

    assert result["coverage_result"] == "not_covered"
    assert "TP-OWN-001" in result["rule_ids"]


# Test 6: Expired policy
def test_expired_policy():
    result = lookup_policy_coverage(
        "POLICY-5005",
        "2026-02-10",
        "front_bumper"
    )

    assert result["policy_active_on_date"] is False
    assert "PERIOD-001" in result["rule_ids"]


# Test 7: Cancelled policy
def test_cancelled_policy():
    result = lookup_policy_coverage(
        "POLICY-5007",
        "2026-10-18",
        "front_bumper"
    )

    assert result["policy_active_on_date"] is False
    assert "CANCEL-001" in result["rule_ids"]


# Test 8: Unknown policy
def test_unknown_policy():
    result = lookup_policy_coverage(
        "POLICY-9999",
        "2026-10-18",
        "front_bumper"
    )

    assert result["ok"] is False
    assert result["error_code"] == "POLICY_NOT_FOUND"


# Test 9: Invalid date
def test_invalid_date():
    with pytest.raises(ValidationError):
        lookup_policy_coverage(
            "POLICY-5004",
            "invalid-date",
            "front_bumper"
        )


# Test 10: Valid repair estimate
def test_repair_estimate():
    result = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "moderate"
    )

    assert result["ok"] is True
    assert result["parts_total"] == 20500
    assert result["labour_total"] == 4500
    assert result["tax"] == 4500
    assert result["total"] == 29500


# Test 11: Invalid damage type
def test_invalid_damage():
    result = calculate_repair_estimate(
        "unknown_damage",
        "hatchback",
        "moderate"
    )

    assert result["ok"] is False
    assert result["error_code"] == "INVALID_DAMAGE_TYPE"


# Test 12: Invalid vehicle type
def test_invalid_vehicle():
    result = calculate_repair_estimate(
        "front_bumper",
        "truck",
        "moderate"
    )

    assert result["ok"] is False
    assert result["error_code"] == "INVALID_VEHICLE_TYPE"


# Test 13: Invalid severity
def test_invalid_severity():
    with pytest.raises(ValidationError):
        calculate_repair_estimate(
            "front_bumper",
            "hatchback",
            "extreme"
        )


# Test 14: Deterministic calculation
def test_same_estimate():
    result1 = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "moderate"
    )

    result2 = calculate_repair_estimate(
        "front_bumper",
        "hatchback",
        "moderate"
    )

    assert result1 == result2


# Test 15: Missing policy number
def test_missing_policy_number():
    with pytest.raises(ValidationError):
        lookup_policy_coverage(
            "",
            "2026-10-18",
            "front_bumper"
        )
