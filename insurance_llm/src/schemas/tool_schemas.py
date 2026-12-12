from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class ClaimRequest(BaseModel):
    claim_id: str = Field(min_length=1)


class PolicyRequest(BaseModel):
    policy_number: str = Field(min_length=1)
    incident_date: date
    damage_type: str = Field(min_length=1)


class EstimateRequest(BaseModel):
    damage_type: str = Field(min_length=1)
    vehicle_type: str = Field(min_length=1)
    severity: Literal["minor", "moderate", "major"]