from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ResumeResponse(BaseModel):
    id: str
    job_id: str
    recruiter_id: str
    original_filename: str
    file_type: str
    upload_status: str
    extraction_status: str | None = None
    extraction_error: str | None = None
    extraction_limitations: list[str] = Field(default_factory=list)
    is_scanned: bool = False
    ocr_used: bool = False
    is_duplicate: bool = False
    screening_status: Literal["queued", "processing", "completed", "failed"] = "queued"
    screening_error: str | None = None
    uploaded_at: datetime
    model_config = ConfigDict(from_attributes=True)