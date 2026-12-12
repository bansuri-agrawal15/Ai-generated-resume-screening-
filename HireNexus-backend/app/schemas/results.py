from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ScreeningResultResponse(BaseModel):
    id: str
    result_id: str | None = None
    recruiter_id: str | None = None
    job_id: str
    resume_id: str | None = None
    candidate_id: str
    candidate_name: str | None = None
    candidate_email: str | None = None
    candidate_skills: list[str] = Field(default_factory=list)
    experience_years: float | None = None
    decision_status: str = "under_review"
    rank: int | None = None
    is_tied: bool = False
    skill_score: float
    required_skill_score: float | None = None
    preferred_skill_score: float | None = None
    experience_score: float
    semantic_score: float
    education_score: float
    overall_score: float
    match_score: float | None = None
    recommendation_band: dict[str, Any] | None = None
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    matched_required_skills: list[str] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)
    matched_preferred_skills: list[str] = Field(default_factory=list)
    missing_preferred_skills: list[str] = Field(default_factory=list)
    unknown_components: list[str] = Field(default_factory=list)
    score_breakdown: dict[str, Any] = Field(default_factory=dict)
    strengths: dict[str, Any] = Field(default_factory=dict)
    skill_gaps: dict[str, Any] = Field(default_factory=dict)
    recommendations: dict[str, Any] = Field(default_factory=dict)
    screening_summary: dict[str, Any] = Field(default_factory=dict)
    processing_status: str = "completed"
    explanation: str = ""
    created_at: datetime
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class JobScreeningOverviewResponse(BaseModel):
    job_id: str
    job_title: str
    screening_status: str = "idle"
    total_resumes: int = 0
    processed_resumes: int = 0
    failed_resumes: int = 0
    average_score: float | None = None
    results: list[ScreeningResultResponse] = Field(default_factory=list)