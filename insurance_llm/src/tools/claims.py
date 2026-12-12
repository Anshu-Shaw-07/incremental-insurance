import json

from src.schemas.tool_schemas import ClaimRequest
from src.memory.database import SessionLocal, Claim


def get_claim_details(claim_id: str):

    request = ClaimRequest(claim_id=claim_id)

    # First search SQLite
    with SessionLocal() as db:

        claim = db.query(Claim).filter_by(
            claim_id=request.claim_id
        ).first()

        if claim:
            return {
                "ok": True,
                "claim": {
                    "claim_id": claim.claim_id,
                    "policy_number": claim.policy_number,
                    "incident_date": claim.incident_date,
                    "claim_status": claim.claim_status,
                    "vehicle_type": claim.vehicle_type,
                    "damage_type": claim.damage_type,
                    "severity": claim.severity,
                    "reported_description": claim.reported_description
                }
            }

    # If not in SQLite, search trainer JSON
    with open("data/synthetic_db/claims.json", encoding="utf-8") as file:
        claims = json.load(file)

    for claim in claims:
        if claim["claim_id"] == request.claim_id:
            return {
                "ok": True,
                "claim": claim
            }

    return {
        "ok": False,
        "error_code": "CLAIM_NOT_FOUND"
    }