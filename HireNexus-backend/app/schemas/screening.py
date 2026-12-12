from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ResumeProcessingStatus(BaseModel):
    resume_id: str
    original_filename: str
    extraction_status: str | None = None
    screening_status: Literal["queued", "processing", "completed", "failed"] = "queued"
    error: str | None = None


class ScreeningResponse(BaseModel):
    job_id: str
    status: Literal["queued", "processing", "completed", "failed"]
    message: str
    started_at: datetime
    screened_count: int = 0
    failed_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class ScreeningStatusResponse(BaseModel):
    job_id: str
    job_title: str
    status: Literal["idle", "queued", "processing", "completed", "failed"]
    total_resumes: int = 0
    queued_count: int = 0
    processing_count: int = 0
    completed_count: int = 0
    failed_count: int = 0
    average_score: float | None = None
    started_at: datetime | None = None
    updated_at: datetime | None = None
    resumes: list[ResumeProcessingStatus] = Field(default_factory=list)
