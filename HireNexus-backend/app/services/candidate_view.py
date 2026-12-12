"""Joins candidate, resume, job, screening result and decision into one view."""

from bson import ObjectId
from app.schemas.candidates import ActivityItem, CandidateDetailResponse, ProjectEntry
from app.services.recommendation_bands import classify_recommendation_band


def _object_ids(values) -> list[ObjectId]:
    return [ObjectId(v) for v in set(values) if v and ObjectId.is_valid(str(v))]


def _normalize_projects(raw_projects) -> list[ProjectEntry]:
    entries: list[ProjectEntry] = []
    for p in raw_projects or []:
        if isinstance(p, dict) and p.get("name"):
            entries.append(
                ProjectEntry(
                    name=str(p["name"]),
                    summary=str(p.get("summary") or ""),
                    tech=[str(t) for t in (p.get("tech") or []) if t],
                )
            )
        elif isinstance(p, str) and p.strip():
            entries.append(ProjectEntry(name=p.strip()))
    return entries


async def build_candidate_details(
    db,
    recruiter_id: str,
    candidates: list[dict],
    resumes_by_id: dict[str, dict],
) -> list[CandidateDetailResponse]:
    """Build detail objects for candidates whose resumes the recruiter owns."""
    candidates = [c for c in candidates if str(c.get("resume_id")) in resumes_by_id]
    if not candidates:
        return []

    candidate_ids = [str(c["_id"]) for c in candidates]
    job_ids = {r.get("job_id") for r in resumes_by_id.values()}

    jobs = await db.jobs.find(
        {"_id": {"$in": _object_ids(job_ids)}, "recruiter_id": recruiter_id}
    ).to_list(length=None)
    jobs_by_id = {str(j["_id"]): j for j in jobs}

    results = await db.screening_results.find(
        {"candidate_id": {"$in": candidate_ids}}
    ).to_list(length=None)
    # Scope results to the recruiter when recruiter_id is present (backward compatible with legacy docs)
    results_by_candidate = {
        r["candidate_id"]: r
        for r in results
        if not r.get("recruiter_id") or r.get("recruiter_id") == recruiter_id
    }

    decisions = await db.candidate_decisions.find(
        {"candidate_id": {"$in": candidate_ids}, "recruiter_id": recruiter_id}
    ).to_list(length=None)
    decisions_by_candidate = {d["candidate_id"]: d for d in decisions}

    details: list[CandidateDetailResponse] = []
    for candidate in candidates:
        cid = str(candidate["_id"])
        resume = resumes_by_id[str(candidate["resume_id"])]
        job = jobs_by_id.get(resume.get("job_id"), {})
        result = results_by_candidate.get(cid, {})
        decision = decisions_by_candidate.get(cid, {})

        activity = [
            ActivityItem(
                action=entry["action"],
                actor=entry.get("actor", ""),
                time=entry["time"],
            )
            for entry in reversed(decision.get("activity", []))
        ]

        details.append(
            CandidateDetailResponse(
                id=cid,
                resume_id=str(candidate["resume_id"]),
                recruiter_id=recruiter_id,
                job_id=resume.get("job_id"),
                name=candidate.get("name"),
                email=candidate.get("email"),
                phone=candidate.get("phone"),
                location=candidate.get("location"),
                skills=candidate.get("skills", []),
                soft_skills=candidate.get("soft_skills", []),
                education=candidate.get("education", []),
                qualifications=candidate.get("qualifications", []),
                experience=candidate.get("experience", []),
                internships=candidate.get("internships", []),
                projects=_normalize_projects(candidate.get("projects")),
                certifications=candidate.get("certifications", []),
                extraction_method=candidate.get("extraction_method", "deterministic_fallback"),
                job_title=job.get("title"),
                company=job.get("company", ""),
                file_name=resume.get("original_filename"),
                experience_years=candidate.get("experience_years"),
                status=decision.get("status", "under_review"),
                notes=decision.get("notes", ""),
                activity=activity,
                rank=result.get("rank"),
                is_tied=bool(result.get("is_tied", False)),
                overall_score=result.get("overall_score"),
                match_score=result.get("match_score", result.get("overall_score")),
                recommendation_band=result.get("recommendation_band")
                or classify_recommendation_band(result.get("overall_score")),
                skill_score=result.get("skill_score"),
                required_skill_score=result.get("required_skill_score"),
                preferred_skill_score=result.get("preferred_skill_score"),
                experience_score=result.get("experience_score"),
                education_score=result.get("education_score"),
                semantic_score=result.get("semantic_score"),
                matched_skills=result.get("matched_skills", []),
                missing_skills=result.get("missing_skills", []),
                matched_required_skills=result.get("matched_required_skills", []),
                missing_required_skills=result.get("missing_required_skills", []),
                matched_preferred_skills=result.get("matched_preferred_skills", []),
                missing_preferred_skills=result.get("missing_preferred_skills", []),
                unknown_components=result.get("unknown_components", []),
                score_breakdown=result.get("score_breakdown", {}),
                strengths=result.get("strengths", {}),
                skill_gaps=result.get("skill_gaps", {}),
                recommendations=result.get("recommendations", {}),
                screening_summary=result.get("screening_summary", {}),
                insights_source=result.get("insights_source", "deterministic_fallback"),
                insights_notice=result.get("insights_notice"),
                extraction_limitations=resume.get("extraction_limitations", []),
                processing_status=result.get("processing_status") or resume.get("screening_status"),
                explanation=result.get("explanation", ""),
                uploaded_at=resume.get("uploaded_at"),
                screened_at=result.get("created_at"),
                decided_at=decision.get("updated_at"),
            )
        )

    details.sort(
        key=lambda d: (
            d.rank if d.rank is not None else 999999,
            -(d.overall_score if d.overall_score is not None else -1),
        )
    )
    return details
