import uuid
import json

from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from langgraph.types import Command

from src.agents.supervisor import supervisor_agent

from src.memory.database import (
    SessionLocal,
    Claim,
    ClaimReview,
    ClaimAssessment
)

from src.workflows.claim_graph import graph


app = FastAPI(title="KnowledgeHub Insurance Assistant")


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class QuestionRequest(BaseModel):
    question: str
    session_id: str = "default"


class ClaimCreate(BaseModel):
    policy_number: str = Field(min_length=1)
    incident_date: date
    vehicle_type: Literal["hatchback", "sedan", "SUV"]
    damage_type: str = Field(min_length=1)
    severity: Literal["minor", "moderate", "major"]
    reported_description: str = Field(min_length=1)


class ReviewRequest(BaseModel):
    thread_id: str
    reviewer_id: str
    decision: Literal["approved", "rejected", "amended"]
    comments: str = ""


# ==========================================
# 1. UNIFIED CHATBOT
# ==========================================

@app.post("/chat")
def chat(request: QuestionRequest):

    return supervisor_agent(
        request.question,
        request.session_id
    )


# ==========================================
# 2. REGISTER NEW CLAIM
# ==========================================

@app.post("/claims")
def create_claim(request: ClaimCreate):

    claim_id = "CLM-" + uuid.uuid4().hex[:8].upper()

    with SessionLocal() as db:

        claim = Claim(
            claim_id=claim_id,
            policy_number=request.policy_number,
            incident_date=str(request.incident_date),
            vehicle_type=request.vehicle_type,
            damage_type=request.damage_type,
            severity=request.severity,
            reported_description=request.reported_description,
            claim_status="registered"
        )

        db.add(claim)
        db.commit()

    return {
        "claim_id": claim_id,
        "status": "registered",
        "message": "Claim stored successfully"
    }


# ==========================================
# 3. LIST, SEARCH AND FILTER CLAIMS
# ==========================================

@app.get("/claims")
def list_claims(search: str = "", status: str = ""):

    # Load trainer's claims
    with open(
        "data/synthetic_db/claims.json",
        encoding="utf-8"
    ) as file:
        claims = json.load(file)

    # Load newly registered SQLite claims
    with SessionLocal() as db:

        saved_claims = db.query(Claim).all()

        for claim in saved_claims:
            claims.append({
                "claim_id": claim.claim_id,
                "policy_number": claim.policy_number,
                "incident_date": claim.incident_date,
                "claim_status": claim.claim_status,
                "vehicle_type": claim.vehicle_type,
                "damage_type": claim.damage_type,
                "severity": claim.severity,
                "reported_description": claim.reported_description
            })

    # Search by Claim ID or Policy Number
    if search:
        search_text = search.lower().strip()

        claims = [
            claim for claim in claims
            if search_text in claim["claim_id"].lower()
            or search_text in claim["policy_number"].lower()
        ]

    # Filter by claim status
    if status and status.lower() != "all":
        claims = [
            claim for claim in claims
            if claim["claim_status"].lower() == status.lower()
        ]

    return {
        "total": len(claims),
        "claims": claims
    }


# ==========================================
# 4. START PRELIMINARY ASSESSMENT
# ==========================================

@app.post("/claims/{claim_id}/preliminary-assessment")
def preliminary_assessment(claim_id: str):

    thread_id = str(uuid.uuid4())

    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 15
    }

    graph.invoke(
        {
            "claim_id": claim_id,
            "errors": [],
            "trace": []
        },
        config=config
    )

    state = graph.get_state(config)

    # Save assessment for reviewer dashboard
    with SessionLocal() as db:

        assessment = ClaimAssessment(
            claim_id=claim_id,
            thread_id=thread_id,
            status=state.values.get("status"),
            review_status=(
                "pending" if state.interrupts else "not_pending"
            ),
            report=json.dumps(
                state.values.get("preliminary_report")
            )
        )

        db.add(assessment)
        db.commit()

    # Remove duplicate citations
    citations = []
    seen = set()

    for doc in state.values.get("retrieved_evidence", []):

        key = (doc["document_id"], doc["page"])

        if key not in seen:
            citations.append({
                "document_id": doc["document_id"],
                "page": doc["page"]
            })

            seen.add(key)

    return {
        "claim_id": claim_id,
        "thread_id": thread_id,
        "status": state.values.get("status"),
        "report": state.values.get("preliminary_report"),
        "citations": citations,
        "trace": state.values.get("trace", []),
        "awaiting_review": bool(state.interrupts),
        "errors": state.values.get("errors", [])
    }


# ==========================================
# 5. GET ASSESSMENT STATUS
# ==========================================

@app.get("/claims/{claim_id}/assessment")
def get_claim_assessment(claim_id: str):

    with SessionLocal() as db:

        assessment = (
            db.query(ClaimAssessment)
            .filter_by(claim_id=claim_id)
            .order_by(ClaimAssessment.id.desc())
            .first()
        )

        if not assessment:
            raise HTTPException(
                status_code=404,
                detail="Assessment not found"
            )

        return {
            "claim_id": assessment.claim_id,
            "status": assessment.status,
            "review_status": assessment.review_status,
            "report": (
                json.loads(assessment.report)
                if assessment.report else {}
            )
        }


# ==========================================
# 6. HUMAN REVIEW
# ==========================================

@app.post("/claims/{claim_id}/review")
def review_claim(claim_id: str, request: ReviewRequest):

    config = {
        "configurable": {"thread_id": request.thread_id},
        "recursion_limit": 15
    }

    state = graph.get_state(config)

    if state.values.get("claim_id") != claim_id:
        raise HTTPException(404, "Assessment not found")

    # Prevent duplicate reviews
    with SessionLocal() as db:

        existing = db.query(ClaimReview).filter_by(
            thread_id=request.thread_id
        ).first()

        if existing:
            if (
                existing.claim_id == claim_id
                and existing.decision == request.decision
                and existing.reviewer_id == request.reviewer_id
                and existing.comments == request.comments
            ):
                return {
                    "claim_id": claim_id,
                    "assessment_review_status": existing.decision,
                    "message": "Review already recorded"
                }

            raise HTTPException(
                409,
                "Review already completed"
            )

    # Ensure workflow is awaiting human review
    if not state.interrupts:
        raise HTTPException(
            409,
            "Assessment is not awaiting review"
        )

    # Resume LangGraph
    result = graph.invoke(
        Command(resume={
            "decision": request.decision,
            "comments": request.comments
        }),
        config=config
    )

    if result.get("assessment_review_status") != request.decision:
        raise HTTPException(
            500,
            "Review was not completed"
        )

    # Save review and update assessment
    with SessionLocal() as db:

        review = ClaimReview(
            claim_id=claim_id,
            thread_id=request.thread_id,
            reviewer_id=request.reviewer_id,
            decision=request.decision,
            comments=request.comments
        )

        db.add(review)

        assessment = db.query(ClaimAssessment).filter_by(
            thread_id=request.thread_id
        ).first()

        if assessment:
            assessment.review_status = request.decision

        try:
            db.commit()

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                409,
                "Review already recorded"
            )

    return {
        "claim_id": claim_id,
        "assessment_review_status": result["assessment_review_status"],
        "reviewer_comments": request.comments,
        "message": "Human review saved successfully"
    }


# ==========================================
# 7. GET PENDING REVIEWS
# ==========================================

@app.get("/reviews/pending")
def get_pending_reviews():

    with SessionLocal() as db:

        assessments = db.query(ClaimAssessment).filter_by(
            review_status="pending"
        ).all()

        return [
            {
                "claim_id": a.claim_id,
                "thread_id": a.thread_id,
                "status": a.status
            }
            for a in assessments
        ]


# ==========================================
# 8. GET REVIEW HISTORY
# ==========================================

@app.get("/reviews/history")
def get_review_history():

    with SessionLocal() as db:

        reviews = db.query(ClaimReview).order_by(
            ClaimReview.id.desc()
        ).all()

        return [
            {
                "claim_id": r.claim_id,
                "reviewer_id": r.reviewer_id,
                "decision": r.decision,
                "comments": r.comments,
                "reviewed_at": r.reviewed_at
            }
            for r in reviews
        ]