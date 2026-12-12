import json
from pathlib import Path

from src.schemas.tool_schemas import EstimateRequest


DATA_PATH = Path("data/synthetic_db/rate_card.json")


def calculate_repair_estimate(
    damage_type: str,
    vehicle_type: str,
    severity: str
):

    # Step 1: Validate input
    request = EstimateRequest(
        damage_type=damage_type,
        vehicle_type=vehicle_type,
        severity=severity
    )

    # Step 2: Load rate card
    with open(DATA_PATH, encoding="utf-8") as file:
        rate_card = json.load(file)

    # Step 3: Get required rates
    damage = rate_card["damage_types"].get(request.damage_type)

    if damage is None:
        return {
            "ok": False,
            "error_code": "INVALID_DAMAGE_TYPE"
        }

    labour_rate = rate_card["labour_rate_per_hour"].get(
        request.vehicle_type
    )

    if labour_rate is None:
        return {
            "ok": False,
            "error_code": "INVALID_VEHICLE_TYPE"
        }

    multiplier = rate_card["severity_multiplier"][request.severity]

    # Step 4: Calculate parts cost
    parts = damage["parts"]

    parts_total = sum(parts.values())

    # Step 5: Calculate labour cost
    labour_hours = damage["labour_hours"]

    labour_total = labour_hours * labour_rate

    # Step 6: Apply severity multiplier
    subtotal = (parts_total + labour_total) * multiplier

    # Step 7: Calculate tax
    tax = subtotal * rate_card["tax_rate"]

    total = round(subtotal + tax, 2)

    return {
        "ok": True,
        "damage_type": request.damage_type,
        "vehicle_type": request.vehicle_type,
        "severity": request.severity,
        "parts": parts,
        "parts_total": round(parts_total, 2),
        "labour_hours": labour_hours,
        "labour_rate": labour_rate,
        "labour_total": round(labour_total, 2),
        "severity_multiplier": multiplier,
        "tax": round(tax, 2),
        "total": total,
        "currency": rate_card["currency"],
        "assumptions": rate_card["calculation_note"]
    }


if __name__ == "__main__":

    result = calculate_repair_estimate(
        damage_type="front_bumper",
        vehicle_type="hatchback",
        severity="moderate"
    )

    print(result)
