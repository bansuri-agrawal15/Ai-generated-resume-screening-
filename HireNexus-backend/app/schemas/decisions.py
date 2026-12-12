
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CandidateDecisionUpdate(BaseModel):
    status: Literal["shortlisted", "rejected", "under_review"]
    # None keeps the existing note; a string (even empty) replaces it.
    notes: str | None = Field(default=None, max_length=1000)


class CandidateDecisionResponse(BaseModel):
    id: str
    job_id: str
    candidate_id: str
    recruiter_id: str
    status: Literal["shortlisted", "rejected", "under_review"]
    notes: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
