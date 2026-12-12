from typing import TypedDict, Annotated
import operator


class ClaimState(TypedDict, total=False):
    claim_id: str
    claim: dict
    policy_result: dict
    retrieved_evidence: list
    estimate: dict
    preliminary_report: dict
    missing_information: list
    errors: Annotated[list, operator.add]
    trace: Annotated[list, operator.add]
    status: str

    # Day 37: Human review
    reviewer_decision: str
    reviewer_comments: str
    assessment_review_status: str