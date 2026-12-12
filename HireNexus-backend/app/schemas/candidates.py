from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class ProjectEntry(BaseModel):
    name: str
    summary: str = ""
    tech: list[str] = Field(default_factory=list)


class CandidateResponse(BaseModel):
    id: str
    resume_id: str
    recruiter_id: str | None = None
    job_id: str | None = None
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    internships: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    extraction_method: str = "deterministic_fallback"
    model_config = ConfigDict(from_attributes=True)


class ActivityItem(BaseModel):
    action: str
    actor: str
    time: datetime


class CandidateDetailResponse(CandidateResponse):
    """Candidate + job + screening result + recruiter decision in one object."""

    job_title: str | None = None
    company: str = ""
    file_name: str | None = None
    experience_years: float | None = None
    status: Literal["shortlisted", "rejected", "under_review"] = "under_review"
    notes: str = ""
    activity: list[ActivityItem] = Field(default_factory=list)
    rank: int | None = None
    is_tied: bool = False
    overall_score: float | None = None
    match_score: float | None = None
    recommendation_band: dict[str, Any] | None = None
    skill_score: float | None = None
    required_skill_score: float | None = None
    preferred_skill_score: float | None = None
    experience_score: float | None = None
    education_score: float | None = None
    semantic_score: float | None = None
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
    insights_source: str = "deterministic_fallback"
    insights_notice: str | None = None
    extraction_limitations: list[str] = Field(default_factory=list)
    processing_status: str | None = None
    explanation: str = ""
    uploaded_at: datetime | None = None
    screened_at: datetime | None = None
    decided_at: datetime | None = None


class CandidateJobMatchResponse(BaseModel):
    candidate_id: str
    job_id: str
    job_title: str
    candidate_name: str | None = None
    rank: int | None = None
    is_tied: bool = False
    match_score: float
    overall_score: float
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
    explanation: str = ""
    processing_status: str = "completed"
    screened_at: datetime | None = None
