"""Structured candidate extraction combining deterministic rules and optional LLM extraction."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.llm_service import extract_candidate_with_llm
from app.services.screening_engine import (
    extract_candidate_data,
    normalize_skill_list,
)
from app.services.spacy_extractor import extract_with_spacy


class ProjectItemSchema(BaseModel):
    name: str
    summary: str = ""
    tech: list[str] = Field(default_factory=list)


class ExtractedCandidateSchema(BaseModel):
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
    projects: list[ProjectItemSchema] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience_years: float | None = Field(default=None, ge=0.0, le=60.0)
    extraction_method: str = "deterministic_fallback"
    extraction_notes: list[str] = Field(default_factory=list)
    spacy_evidence: dict[str, list[str]] = Field(default_factory=dict)


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _clean_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in value:
            if item is None:
                continue
            text = str(item).strip()
            if text and text.lower() not in seen:
                seen.add(text.lower())
                cleaned.append(text)
        return cleaned
    return []


def _merge_lists(primary: list[str], secondary: list[str], limit: int = 30) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for item in [*primary, *secondary]:
        cleaned = str(item or "").strip()
        if not cleaned:
            continue
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            merged.append(cleaned)
        if len(merged) >= limit:
            break
    return merged


def _merge_projects(llm_projects: list[Any], det_projects: list[dict]) -> list[dict]:
    merged: list[dict] = []
    seen_names: set[str] = set()

    for item in llm_projects or []:
        if hasattr(item, "model_dump"):
            item = item.model_dump()
        if not isinstance(item, dict):
            continue
        name = _clean_text(item.get("name"))
        if not name or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())
        merged.append(
            {
                "name": name[:120],
                "summary": (_clean_text(item.get("summary")) or "")[:400],
                "tech": normalize_skill_list(_clean_list(item.get("tech")))[:10],
            }
        )

    for item in det_projects or []:
        if not isinstance(item, dict):
            continue
        name = _clean_text(item.get("name"))
        if not name or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())
        merged.append(
            {
                "name": name[:120],
                "summary": (_clean_text(item.get("summary")) or "")[:400],
                "tech": normalize_skill_list(_clean_list(item.get("tech")))[:10],
            }
        )
    return merged[:8]


def _ground_skills_in_text(skills: list[str], resume_text: str) -> list[str]:
    """Keep LLM-extracted skills only when grounded in the resume text (avoids hallucinated skills)."""
    lowered = (resume_text or "").lower()
    grounded: list[str] = []
    for s in skills:
        token = s.strip().lower()
        if token and token in lowered:
            grounded.append(s)
    return grounded


async def extract_structured_candidate(
    text: str,
    fallback_name: str = "",
    job_skills: list[str] | None = None,
    use_llm: bool = True,
    use_spacy: bool | None = None,
) -> dict:
    """Extract, normalize, and Pydantic-validate candidate data from resume text."""
    det = extract_candidate_data(text, fallback_name=fallback_name, job_skills=job_skills)
    notes: list[str] = []
    method = "deterministic_fallback"
    spacy_enabled = settings.enable_spacy_extraction if use_spacy is None else bool(use_spacy)

    llm_data = None
    if use_llm:
        llm_data, llm_err = await extract_candidate_with_llm(text)
        if llm_data is not None:
            method = "llm+deterministic"
        elif llm_err:
            notes.append(llm_err)

    if llm_data is not None:
        llm_skills = _ground_skills_in_text(_clean_list(llm_data.skills), text)
        merged_skills = normalize_skill_list([*det["skills"], *llm_skills])
        merged_soft = normalize_skill_list(
            _merge_lists(det["soft_skills"], _clean_list(llm_data.soft_skills), limit=15)
        )
        # Deterministic contact details take precedence when present; LLM fills gaps conservatively
        name = det["name"] or _clean_text(llm_data.candidate_name)
        email = det["email"] or _clean_text(llm_data.email)
        phone = det["phone"] or _clean_text(llm_data.phone)
        location = det["location"] or _clean_text(llm_data.location)
        education = _merge_lists(det["education"], _clean_list(llm_data.education), limit=8)
        certifications = _merge_lists(
            det["certifications"], _clean_list(llm_data.certifications), limit=10
        )
        qualifications = _merge_lists(
            det["qualifications"],
            _merge_lists(_clean_list(llm_data.qualifications), education + certifications),
            limit=12,
        )
        experience = _merge_lists(_clean_list(llm_data.experience), det["experience"], limit=12)
        internships = _merge_lists(_clean_list(llm_data.internships), det["internships"], limit=8)
        projects = _merge_projects(llm_data.projects, det["projects"])
        exp_years = (
            det["experience_years"]
            if det["experience_years"] is not None
            else llm_data.experience_years
        )
    else:
        name = det["name"]
        email = det["email"]
        phone = det["phone"]
        location = det["location"]
        merged_skills = normalize_skill_list(det["skills"])
        merged_soft = normalize_skill_list(det["soft_skills"])
        education = det["education"]
        qualifications = det["qualifications"]
        experience = det["experience"]
        internships = det["internships"]
        projects = det["projects"]
        certifications = det["certifications"]
        exp_years = det["experience_years"]

    spacy_evidence: dict[str, list[str]] = {}
    if spacy_enabled:
        spacy_data, spacy_notes = extract_with_spacy(text, job_skills=job_skills)
        notes.extend(spacy_notes)
        spacy_evidence = spacy_data.get("evidence") or {}
        if not _clean_text(name) and _clean_text(spacy_data.get("name")):
            name = spacy_data["name"]
        if not _clean_text(location) and _clean_text(spacy_data.get("location")):
            location = spacy_data["location"]
        if spacy_data.get("skills"):
            merged_skills = normalize_skill_list([*merged_skills, *spacy_data["skills"]])
        if spacy_data.get("education"):
            education = _merge_lists(education, spacy_data["education"], limit=8)
        if spacy_data.get("certifications"):
            certifications = _merge_lists(certifications, spacy_data["certifications"], limit=10)
        if spacy_data.get("experience"):
            experience = _merge_lists(experience, spacy_data["experience"], limit=12)
        if spacy_data.get("education") or spacy_data.get("certifications"):
            qualifications = _merge_lists(qualifications, education + certifications, limit=12)
        if spacy_evidence and "spacy" not in method:
            method = f"{method}+spacy"

    validated = ExtractedCandidateSchema(
        name=_clean_text(name),
        email=_clean_text(email),
        phone=_clean_text(phone),
        location=_clean_text(location),
        skills=merged_skills,
        soft_skills=merged_soft,
        education=education,
        qualifications=qualifications,
        experience=experience,
        internships=internships,
        projects=[ProjectItemSchema.model_validate(p) for p in projects],
        certifications=certifications,
        experience_years=exp_years,
        extraction_method=method,
        extraction_notes=notes,
        spacy_evidence=spacy_evidence,
    )
    return validated.model_dump()


def build_candidate_data(extracted_data: dict) -> dict:
    """Validate and normalize a candidate dictionary for MongoDB persistence."""
    if not isinstance(extracted_data, dict):
        raise ValueError("Candidate data must be a dictionary.")

    raw_projects = extracted_data.get("projects") or []
    projects: list[dict] = []
    for p in raw_projects:
        if isinstance(p, dict) and _clean_text(p.get("name")):
            projects.append(
                {
                    "name": str(p["name"]).strip()[:120],
                    "summary": str(p.get("summary") or "").strip()[:400],
                    "tech": normalize_skill_list(_clean_list(p.get("tech")))[:10],
                }
            )
        elif isinstance(p, str) and p.strip():
            projects.append({"name": p.strip()[:120], "summary": "", "tech": []})

    exp_years = extracted_data.get("experience_years")
    try:
        exp_years = round(float(exp_years), 1) if exp_years is not None else None
    except (TypeError, ValueError):
        exp_years = None

    return {
        "name": _clean_text(extracted_data.get("name")),
        "email": _clean_text(extracted_data.get("email")),
        "phone": _clean_text(extracted_data.get("phone")),
        "location": _clean_text(extracted_data.get("location")),
        "skills": normalize_skill_list(_clean_list(extracted_data.get("skills"))),
        "soft_skills": normalize_skill_list(_clean_list(extracted_data.get("soft_skills"))),
        "education": _clean_list(extracted_data.get("education")),
        "qualifications": _clean_list(extracted_data.get("qualifications")),
        "experience": _clean_list(extracted_data.get("experience")),
        "internships": _clean_list(extracted_data.get("internships")),
        "projects": projects,
        "certifications": _clean_list(extracted_data.get("certifications")),
        "experience_years": exp_years,
        "extraction_method": _clean_text(extracted_data.get("extraction_method"))
        or "deterministic_fallback",
        "extraction_notes": _clean_list(extracted_data.get("extraction_notes")),
        "spacy_evidence": extracted_data.get("spacy_evidence")
        if isinstance(extracted_data.get("spacy_evidence"), dict)
        else {},
    }


async def save_candidate_from_extraction(db, resume: dict, extracted_data: dict):
    """Persist structured candidate data idempotently per resume_id."""
    candidate_data = build_candidate_data(extracted_data)
    now = datetime.now(timezone.utc)
    resume_id = str(resume["_id"])
    recruiter_id = str(resume.get("recruiter_id", ""))
    job_id = str(resume.get("job_id", ""))

    update_fields = {
        "resume_id": resume_id,
        "recruiter_id": recruiter_id,
        "job_id": job_id,
        **candidate_data,
        "updated_at": now,
    }
    await db.candidates.update_one(
        {"resume_id": resume_id},
        {"$set": update_fields, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    saved = await db.candidates.find_one({"resume_id": resume_id})
    return saved
