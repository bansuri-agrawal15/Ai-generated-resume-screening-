import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.screening import (
    ResumeProcessingStatus,
    ScreeningResponse,
    ScreeningStatusResponse,
)
from app.services.candidate_extractor import (
    extract_structured_candidate,
    save_candidate_from_extraction,
)
from app.services.job_analyzer import (
    JobRequirementValidationError,
    analyze_job_requirements,
)
from app.services.ranking_service import recalculate_job_ranks
from app.services.recommendation_bands import classify_recommendation_band
from app.services.scoring_service import (
    generate_grounded_insights,
    score_candidate_against_job,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["Screening"])

# Keep references to active background tasks so they are not garbage-collected prematurely
_active_tasks: dict[str, asyncio.Task] = {}


async def _process_single_resume(
    db,
    resume: dict,
    job: dict,
    analyzed_job,
    recruiter_id: str,
    job_id: str,
) -> bool:
    resume_id = str(resume["_id"])
    now = datetime.now(timezone.utc)
    await db.resumes.update_one(
        {"_id": resume["_id"]},
        {"$set": {"screening_status": "processing", "screening_error": None, "updated_at": now}},
    )

    try:
        text = resume.get("extracted_text", "")
        if not text.strip():
            raise ValueError(
                resume.get("extraction_error") or "No readable resume text available."
            )

        extracted = await extract_structured_candidate(
            text,
            fallback_name=Path(resume.get("original_filename", "")).name,
            job_skills=analyzed_job.all_target_skills,
            use_llm=True,
        )
        await db.resumes.update_one(
            {"_id": resume["_id"]},
            {"$set": {"candidate_data": extracted, "updated_at": datetime.now(timezone.utc)}},
        )

        candidate = await save_candidate_from_extraction(db, resume, extracted)
        candidate_id = str(candidate["_id"])

        scored = score_candidate_against_job(candidate, text, analyzed_job)
        insights = await generate_grounded_insights(candidate, analyzed_job, scored, use_llm=True)

        result_now = datetime.now(timezone.utc)
        result_fields = {
            "recruiter_id": recruiter_id,
            "job_id": job_id,
            "resume_id": resume_id,
            "candidate_id": candidate_id,
            **scored,
            "recommendation_band": classify_recommendation_band(scored.get("overall_score")),
            "strengths": insights["strengths"],
            "skill_gaps": insights["skill_gaps"],
            "recommendations": insights["recommendations"],
            "screening_summary": insights["recruiter_summary"],
            "insights_source": insights.get("insights_source", "deterministic_fallback"),
            "insights_notice": insights.get("insights_notice"),
            "processing_status": "completed",
            "processing_error": None,
            "updated_at": result_now,
        }
        await db.screening_results.update_one(
            {"job_id": job_id, "candidate_id": candidate_id},
            {"$set": result_fields, "$setOnInsert": {"created_at": result_now}},
            upsert=True,
        )
        saved_result = await db.screening_results.find_one(
            {"job_id": job_id, "candidate_id": candidate_id}
        )
        if saved_result and not saved_result.get("result_id"):
            await db.screening_results.update_one(
                {"_id": saved_result["_id"]},
                {"$set": {"result_id": str(saved_result["_id"])}},
            )

        await db.resumes.update_one(
            {"_id": resume["_id"]},
            {
                "$set": {
                    "screening_status": "completed",
                    "screening_error": None,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        return True
    except Exception as exc:
        err_msg = str(exc) or f"Screening error ({type(exc).__name__})."
        logger.warning("Resume screening failed for job=%s (%s)", job_id, type(exc).__name__)
        await db.resumes.update_one(
            {"_id": resume["_id"]},
            {
                "$set": {
                    "screening_status": "failed",
                    "screening_error": err_msg[:300],
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        existing_cand = await db.candidates.find_one({"resume_id": resume_id})
        if existing_cand is not None:
            await db.screening_results.update_one(
                {"job_id": job_id, "candidate_id": str(existing_cand["_id"])},
                {
                    "$set": {
                        "recruiter_id": recruiter_id,
                        "resume_id": resume_id,
                        "processing_status": "failed",
                        "processing_error": err_msg[:300],
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )
        return False


async def _run_job_screening(db, job: dict, analyzed_job, resumes: list[dict], recruiter_id: str, job_id: str):
    screened = 0
    failed = 0
    try:
        await db.jobs.update_one(
            {"_id": ObjectId(job_id), "recruiter_id": recruiter_id},
            {"$set": {"screening_status": "processing", "screening_updated_at": datetime.now(timezone.utc)}},
        )
        for resume in resumes:
            ok = await _process_single_resume(db, resume, job, analyzed_job, recruiter_id, job_id)
            if ok:
                screened += 1
            else:
                failed += 1

        await recalculate_job_ranks(db, job_id, recruiter_id)

        final_status = "completed" if screened > 0 else "failed"
        await db.jobs.update_one(
            {"_id": ObjectId(job_id), "recruiter_id": recruiter_id},
            {
                "$set": {
                    "screening_status": final_status,
                    "screening_updated_at": datetime.now(timezone.utc),
                }
            },
        )
    except Exception as exc:
        logger.error("Job screening aborted for job=%s (%s)", job_id, type(exc).__name__)
        await db.jobs.update_one(
            {"_id": ObjectId(job_id), "recruiter_id": recruiter_id},
            {
                "$set": {
                    "screening_status": "failed",
                    "screening_updated_at": datetime.now(timezone.utc),
                }
            },
        )
    finally:
        _active_tasks.pop(job_id, None)

    return screened, failed


@router.post(
    "/{job_id}/screen",
    response_model=ScreeningResponse,
)
async def start_screening(
    job_id: str,
    async_mode: bool = Query(default=False, description="Run screening in background and return immediately."),
    recruiter: dict = Depends(get_current_recruiter),
):
    """Extract, score, generate insights, and rank all readable resumes for a job."""
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])
    job = await db.jobs.find_one({"_id": ObjectId(job_id), "recruiter_id": recruiter_id})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    try:
        analyzed_job = analyze_job_requirements(job)
    except JobRequirementValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    resumes = await db.resumes.find(
        {
            "job_id": job_id,
            "recruiter_id": recruiter_id,
            "extraction_status": "completed",
        }
    ).to_list(length=None)
    if not resumes:
        raise HTTPException(
            status_code=400,
            detail="No successfully extracted resumes are available for screening.",
        )

    started_at = datetime.now(timezone.utc)
    resume_ids = [r["_id"] for r in resumes]
    await db.resumes.update_many(
        {"_id": {"$in": resume_ids}},
        {"$set": {"screening_status": "queued", "screening_error": None, "updated_at": started_at}},
    )
    await db.jobs.update_one(
        {"_id": ObjectId(job_id), "recruiter_id": recruiter_id},
        {
            "$set": {
                "screening_status": "queued" if async_mode else "processing",
                "screening_started_at": started_at,
                "screening_updated_at": started_at,
            }
        },
    )

    if async_mode:
        existing_task = _active_tasks.get(job_id)
        if existing_task and not existing_task.done():
            return ScreeningResponse(
                job_id=job_id,
                status="processing",
                message=f"Screening is already running for '{job['title']}'.",
                started_at=started_at,
                screened_count=0,
                failed_count=0,
            )
        task = asyncio.create_task(
            _run_job_screening(db, job, analyzed_job, resumes, recruiter_id, job_id)
        )
        _active_tasks[job_id] = task
        return ScreeningResponse(
            job_id=job_id,
            status="queued",
            message=f"Queued {len(resumes)} resume{'s' if len(resumes) != 1 else ''} for '{job['title']}'.",
            started_at=started_at,
            screened_count=0,
            failed_count=0,
        )

    screened, failed = await _run_job_screening(
        db, job, analyzed_job, resumes, recruiter_id, job_id
    )
    if screened == 0:
        raise HTTPException(
            status_code=500,
            detail="Screening failed while processing resumes.",
        )
    return ScreeningResponse(
        job_id=job_id,
        status="completed",
        message=f"Screened {screened} resume{'s' if screened != 1 else ''} against '{job['title']}'.",
        started_at=started_at,
        screened_count=screened,
        failed_count=failed,
    )


@router.get(
    "/{job_id}/screening-status",
    response_model=ScreeningStatusResponse,
)
async def get_screening_status(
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
    ).sort("uploaded_at", -1).to_list(length=None)

    results = await db.screening_results.find(
        {"job_id": job_id, "recruiter_id": recruiter_id, "processing_status": "completed"}
    ).to_list(length=None)
    scores = [float(r.get("overall_score") or 0.0) for r in results]
    avg_score = round(sum(scores) / len(scores), 1) if scores else None

    statuses = []
    queued_count = 0
    processing_count = 0
    completed_count = 0
    failed_count = 0

    for r in resumes:
        ext_status = r.get("extraction_status")
        scr_status = r.get("screening_status") or ("failed" if ext_status == "failed" else "queued")
        if ext_status == "failed":
            scr_status = "failed"
        if scr_status == "queued":
            queued_count += 1
        elif scr_status == "processing":
            processing_count += 1
        elif scr_status == "completed":
            completed_count += 1
        else:
            failed_count += 1
        statuses.append(
            ResumeProcessingStatus(
                resume_id=str(r["_id"]),
                original_filename=r.get("original_filename", ""),
                extraction_status=ext_status,
                screening_status=scr_status,
                error=r.get("screening_error") or r.get("extraction_error"),
            )
        )

    job_status = job.get("screening_status") or "idle"
    return ScreeningStatusResponse(
        job_id=job_id,
        job_title=job.get("title", ""),
        status=job_status,
        total_resumes=len(resumes),
        queued_count=queued_count,
        processing_count=processing_count,
        completed_count=completed_count,
        failed_count=failed_count,
        average_score=avg_score,
        started_at=job.get("screening_started_at"),
        updated_at=job.get("screening_updated_at"),
        resumes=statuses,
    )
