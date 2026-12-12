from pathlib import Path

from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker


Path("storage").mkdir(exist_ok=True)

engine = create_engine(
    "sqlite:///storage/memory.db"
)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True)
    session_id = Column(String, nullable=False)
    question = Column(Text)
    answer = Column(Text)
    
    
    
class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True)

    claim_id = Column(String, unique=True, nullable=False)
    policy_number = Column(String, nullable=False)
    incident_date = Column(String, nullable=False)

    vehicle_type = Column(String, nullable=False)
    damage_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)

    reported_description = Column(Text)
    claim_status = Column(String, default="registered")

from datetime import datetime, timezone


class ClaimReview(Base):
    __tablename__ = "claim_reviews"

    id = Column(Integer, primary_key=True)
    claim_id = Column(String, nullable=False)
    thread_id = Column(String, unique=True, nullable=False)
    reviewer_id = Column(String, nullable=False)
    decision = Column(String, nullable=False)
    comments = Column(Text)
    reviewed_at = Column(
        String,
        default=lambda: datetime.now(timezone.utc).isoformat()
    )

class ClaimAssessment(Base):
    __tablename__ = "claim_assessments"

    id = Column(Integer, primary_key=True)

    claim_id = Column(String, nullable=False)
    thread_id = Column(String, unique=True, nullable=False)

    status = Column(String, default="awaiting_review")
    review_status = Column(String, default="pending")

    report = Column(Text)


Base.metadata.create_all(engine)