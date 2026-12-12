from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.results import JobScreeningOverviewResponse, ScreeningResultResponse
from app.services.recommendation_bands import classify_recommendation_band

router = APIRouter(prefix="/jobs", tags=["Screening Results"])


async def _load_job_results(db, job_id: str, recruiter_id: str) -> list[ScreeningResultResponse]:
    results = await db.screening_results.find(
        {"job_id": job_id, "$or": [{"recruiter_id": recruiter_id}, {"recruiter_id": {"$exists": False}}]}
    ).sort([("rank", 1), ("overall_score", -1)]).to_list(length=None)

    if not results:
        return []

    candidates = await db.candidates.find({"job_id": job_id}).to_list(length=None)
    cand_by_id = {str(c["_id"]): c for c in candidates}

    decisions = await db.candidate_decisions.find(
        {"job_id": job_id, "recruiter_id": recruiter_id}
    ).to_list(length=None)
    dec_by_cand = {d["candidate_id"]: d.get("status", "under_review") for d in decisions}

    response_rows: list[ScreeningResultResponse] = []
    for idx, res in enumerate(results, start=1):
        cid = str(res.get("candidate_id") or "")
        cand = cand_by_id.get(cid, {})
        response_rows.append(
            ScreeningResultResponse(
                id=str(res["_id"]),
                result_id=res.get("result_id") or str(res["_id"]),
                recruiter_id=res.get("recruiter_id") or recruiter_id,
                job_id=res["job_id"],
                resume_id=res.get("resume_id") or cand.get("resume_id"),
                candidate_id=cid,
                candidate_name=cand.get("name"),
                candidate_email=cand.get("email"),
                candidate_skills=cand.get("skills", []),
                experience_years=cand.get("experience_years"),
                decision_status=dec_by_cand.get(cid, "under_review"),
                rank=res.get("rank") or idx,
                is_tied=bool(res.get("is_tied", False)),
                skill_score=float(res.get("skill_score") or 0.0),
                required_skill_score=res.get("required_skill_score"),
                preferred_skill_score=res.get("preferred_skill_score"),
                experience_score=float(res.get("experience_score") or 0.0),
                semantic_score=float(res.get("semantic_score") or 0.0),
                education_score=float(res.get("education_score") or 0.0),
                overall_score=float(res.get("overall_score") or 0.0),
                match_score=float(res.get("match_score") or res.get("overall_score") or 0.0),
                recommendation_band=res.get("recommendation_band")
                or classify_recommendation_band(res.get("overall_score")),
                matched_skills=res.get("matched_skills", []),
                missing_skills=res.get("missing_skills", []),
                matched_required_skills=res.get("matched_required_skills", []),
                missing_required_skills=res.get("missing_required_skills", []),
                matched_preferred_skills=res.get("matched_preferred_skills", []),
                missing_preferred_skills=res.get("missing_preferred_skills", []),
                unknown_components=res.get("unknown_components", []),
                score_breakdown=res.get("score_breakdown", {}),
                strengths=res.get("strengths", {}),
                skill_gaps=res.get("skill_gaps", {}),
                recommendations=res.get("recommendations", {}),
                screening_summary=res.get("screening_summary", {}),
                processing_status=res.get("processing_status", "completed"),
                explanation=res.get("explanation", ""),
                created_at=res["created_at"],
                updated_at=res.get("updated_at"),
            )
        )
    return response_rows


@router.get(
    "/{job_id}/results",
    response_model=list[ScreeningResultResponse],
)
async def get_screening_results_legacy(
    job_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")
    db = get_database()
    recruiter_id = str(recruiter["_id"])
    job = await db.jobs.find_one({"_id": ObjectId(job_id), "recruiter_id": recruiter_id})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return await _load_job_results(db, job_id, recruiter_id)


@router.get(
    "/{job_id}/screening-results",
    response_model=JobScreeningOverviewResponse,
)
async def get_job_screening_results(
    job_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")
    db = get_database()
    recruiter_id = str(recruiter["_id"])
    job = await db.jobs.find_one({"_id": ObjectId(job_id), "recruiter_id": recruiter_id})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    resumes = await db.resumes.find(
        {"job_id": job_id, "recruiter_id": recruiter_id}
    ).to_list(length=None)
    results = await _load_job_results(db, job_id, recruiter_id)

    completed_scores = [
        r.overall_score for r in results if r.processing_status == "completed"
    ]
    failed_count = sum(
        1
        for r in resumes
        if r.get("extraction_status") == "failed" or r.get("screening_status") == "failed"
    )
    avg_score = (
        round(sum(completed_scores) / len(completed_scores), 1) if completed_scores else None
    )

    return JobScreeningOverviewResponse(
        job_id=job_id,
        job_title=job.get("title", ""),
        screening_status=job.get("screening_status", "idle"),
        total_resumes=len(resumes),
        processed_resumes=len(completed_scores),
        failed_resumes=failed_count,
        average_score=avg_score,
        results=results,
    )