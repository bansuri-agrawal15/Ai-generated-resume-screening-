"""Thin wrapper re-exporting AI pipeline Pydantic schemas."""

from app.schemas.candidates import (
    CandidateDetailResponse,
    CandidateJobMatchResponse,
    CandidateResponse,
    ProjectEntry,
)
from app.schemas.jobs import JobCreate, JobExtractPreviewRequest, JobResponse, JobUpdate
from app.schemas.results import JobScreeningOverviewResponse, ScreeningResultResponse
from app.services.candidate_extractor import ExtractedCandidateSchema, ProjectItemSchema
from app.services.job_analyzer import AnalyzedJobRequirements

__all__ = [
    "AnalyzedJobRequirements",
    "CandidateDetailResponse",
    "CandidateJobMatchResponse",
    "CandidateResponse",
    "ExtractedCandidateSchema",
    "JobCreate",
    "JobExtractPreviewRequest",
    "JobResponse",
    "JobScreeningOverviewResponse",
    "JobUpdate",
    "ProjectEntry",
    "ProjectItemSchema",
    "ScreeningResultResponse",
]
