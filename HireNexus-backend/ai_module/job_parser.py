"""Thin wrapper re-exporting job description parsing & requirement analysis."""

from app.services.jd_extractor import (
    build_jd_suggestions,
    extract_job_requirements_from_text,
)
from app.services.job_analyzer import (
    AnalyzedJobRequirements,
    JobRequirementValidationError,
    analyze_job_requirements,
)

__all__ = [
    "AnalyzedJobRequirements",
    "JobRequirementValidationError",
    "analyze_job_requirements",
    "build_jd_suggestions",
    "extract_job_requirements_from_text",
]
