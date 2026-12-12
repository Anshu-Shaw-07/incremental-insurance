def route_assessment(state):

    claim = state.get("claim", {})
    policy = state.get("policy_result", {})

    if not claim:
        status = "error"

    elif not policy.get("ok", False):
        status = "needs_review"

    elif policy.get("policy_active_on_date") is not True:
        status = "needs_review"

    # NEW: Handle retrieval failures
    elif state.get("errors"):
        status = "needs_review"

    elif not state.get("retrieved_evidence"):
        status = "needs_review"

    elif any(
        item != "police_report_if_required"
        for item in claim.get("evidence_missing", [])
    ):
        status = "needs_information"

    else:
        status = "ready_for_human_review"

    report = state.get("preliminary_report", {}).copy()
    report["status"] = status

    return {
        "status": status,
        "preliminary_report": report
    }