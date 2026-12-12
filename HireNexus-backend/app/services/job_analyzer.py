"""Job requirement normalization and pre-screening validation."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.services.screening_engine import _canonical, normalize_skill_list


class JobRequirementValidationError(ValueError):
    """Raised when a job lacks essential criteria needed for reliable screening."""


class AnalyzedJobRequirements(BaseModel):
    job_id: str = ""
    title: str
    description: str
    mandatory_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience: float = 0.0
    education_requirement: str = ""
    all_target_skills: list[str] = Field(default_factory=list)


def analyze_job_requirements(job: dict) -> AnalyzedJobRequirements:
    """Normalize and validate job requirements before candidate screening."""
    if not isinstance(job, dict):
        raise JobRequirementValidationError("Job record is invalid or missing.")

    title = str(job.get("title") or "").strip()
    description = str(job.get("description") or "").strip()
    mandatory = normalize_skill_list(job.get("required_skills") or [])
    mandatory_canon = {_canonical(s) for s in mandatory}

    preferred_raw = normalize_skill_list(job.get("preferred_skills") or [])
    preferred = [s for s in preferred_raw if _canonical(s) not in mandatory_canon]

    try:
        min_exp = max(0.0, float(job.get("min_experience") or 0.0))
    except (TypeError, ValueError):
        min_exp = 0.0

    education = str(job.get("education") or "").strip()

    errors: list[str] = []
    if len(title) < 2:
        errors.append("Job title is required.")
    if len(description) < 10:
        errors.append("Job description must be at least 10 characters.")
    if not mandatory and not preferred and min_exp <= 0 and not education:
        errors.append(
            "Specify at least one screening criterion (required skills, preferred skills, minimum experience, or education)."
        )

    if errors:
        raise JobRequirementValidationError(" ".join(errors))

    return AnalyzedJobRequirements(
        job_id=str(job.get("_id") or job.get("id") or ""),
        title=title,
        description=description,
        mandatory_skills=mandatory,
        preferred_skills=preferred,
        min_experience=min_exp,
        education_requirement=education,
        all_target_skills=mandatory + preferred,
    )
