import json
from datetime import date
from pathlib import Path

from src.schemas.tool_schemas import PolicyRequest


DATA_PATH = Path("data/synthetic_db")


def load_json(filename):
    with open(DATA_PATH / filename, encoding="utf-8") as file:
        return json.load(file)


def lookup_policy_coverage(
    policy_number: str,
    incident_date: str,
    damage_type: str
):

    # Step 1: Validate input
    request = PolicyRequest(
        policy_number=policy_number,
        incident_date=incident_date,
        damage_type=damage_type
    )

    # Step 2: Load data
    policies = load_json("policies.json")
    rules_data = load_json("coverage_rules.json")

    rules = {
        rule["rule_id"]: rule
        for rule in rules_data["rules"]
    }

    # Step 3: Find policy
    policy = next(
        (
            p for p in policies
            if p["policy_number"] == request.policy_number
        ),
        None
    )

    if policy is None:
        return {
            "ok": False,
            "error_code": "POLICY_NOT_FOUND"
        }

    # Step 4: Check policy dates
    start = date.fromisoformat(policy["effective_date"])
    end = date.fromisoformat(policy["expiry_date"])

    incident = request.incident_date

    cancellation = policy.get("cancelled_effective_date")

    active = start <= incident <= end

    if cancellation:
        if incident >= date.fromisoformat(cancellation):
            active = False

    # Step 5: Select coverage rule
    rule_id = None

    body_damage = [
        "front_bumper",
        "rear_bumper",
        "windscreen",
        "rear_door",
        "side_mirror",
        "front_fender"
    ]

    if not (start <= incident <= end):
        rule_id = "PERIOD-001"

    elif cancellation and incident >= date.fromisoformat(cancellation):
        rule_id = "CANCEL-001"

    elif damage_type in ["engine_failure", "wear_and_tear"]:
        rule_id = "WEAR-001"

    elif policy["policy_type"] == "third_party_only":
        if damage_type in body_damage:
            rule_id = "TP-OWN-001"

    elif policy["policy_type"] == "comprehensive":

        if damage_type in body_damage:
            rule_id = "OD-ACC-001"

        elif damage_type == "theft":
            rule_id = "THEFT-001"

        elif damage_type == "fire_damage":
            rule_id = "FIRE-001"

    # Step 6: Handle unknown conditions
    if rule_id is None:
        return {
            "ok": True,
            "policy_number": policy_number,
            "policy_active_on_date": active,
            "coverage_result": "needs_review",
            "applicable_clause_ids": [],
            "source_document_ids": [policy["document_id"]],
            "exclusions_checked": [],
            "rule_ids": [],
            "explanation": "No matching rule. Human review required."
        }

    # Step 7: Get selected rule
    rule = rules[rule_id]

    return {
        "ok": True,
        "policy_number": policy_number,
        "policy_active_on_date": active,
        "coverage_result": rule["result"],
        "applicable_clause_ids": [],
        "source_document_ids": [policy["document_id"]],
        "exclusions_checked": [
            "policy period",
            "cancellation",
            "policy type",
            "damage type"
        ],
        "rule_ids": [rule_id],
        "explanation": rule["reason"],
        "human_review_required": True
    }


if __name__ == "__main__":

    result = lookup_policy_coverage(
        policy_number="POLICY-5004",
        incident_date="2026-10-18",
        damage_type="front_bumper"
    )

    print(result)