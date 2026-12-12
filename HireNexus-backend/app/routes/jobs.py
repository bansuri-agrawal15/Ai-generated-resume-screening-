from datetime import datetime, timezone
from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.jobs import JobCreate, JobExtractPreviewRequest, JobUpdate, JobResponse
from app.services.jd_extractor import build_jd_suggestions
from app.services.screening_engine import normalize_skill_list

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _with_jd_suggestions(job_doc: dict) -> dict:
    if not settings.enable_jd_extraction:
        return {**job_doc, "extracted_suggestions": None}
    return {**job_doc, "extracted_suggestions": build_jd_suggestions(job_doc)}


@router.post("/extract-requirements")
async def preview_jd_extraction(
    payload: JobExtractPreviewRequest,
    recruiter: dict = Depends(get_current_recruiter),
):
    """Return extracted JD suggestions separately for recruiter review (never modifies saved jobs)."""
    if not settings.enable_jd_extraction:
        return {"enabled": False, "suggestions": None}
    return {"enabled": True, "suggestions": build_jd_suggestions(payload.model_dump())}


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job(
    job: JobCreate,
    recruiter: dict = Depends(get_current_recruiter),
):
    db = get_database()
    job_data = job.model_dump()
    job_data["required_skills"] = normalize_skill_list(job_data.get("required_skills"))
    req_lower = {s.lower() for s in job_data["required_skills"]}
    job_data["preferred_skills"] = [
        s for s in normalize_skill_list(job_data.get("preferred_skills")) if s.lower() not in req_lower
    ]
    job_data.update({
        "recruiter_id": str(recruiter["_id"]),
        "created_at": datetime.now(timezone.utc),
    })
    result = await db.jobs.insert_one(job_data)
    job_data["id"] = str(result.inserted_id)
    return JobResponse(**_with_jd_suggestions(job_data))


@router.get("", response_model=list[JobResponse])
async def get_all_jobs(
    recruiter: dict = Depends(get_current_recruiter),
):
    db = get_database()
    cursor = db.jobs.find({
        "recruiter_id": str(recruiter["_id"])
    }).sort("created_at", -1)
    jobs = await cursor.to_list(length=None)
    return [
        JobResponse(
            **_with_jd_suggestions({
                "id": str(job["_id"]),
                **{
                    key: value
                    for key, value in job.items()
                    if key != "_id"
                },
            })
        )
        for job in jobs
    ]


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid job ID.",
        )
    db = get_database()
    job = await db.jobs.find_one({
        "_id": ObjectId(job_id),
        "recruiter_id": str(recruiter["_id"]),
    })
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )
    return JobResponse(
        **_with_jd_suggestions({
            "id": str(job["_id"]),
            **{
                key: value
                for key, value in job.items()
                if key != "_id"
            },
        })
    )


@router.put("/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: str,
    job_update: JobUpdate,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid job ID.",
        )
    db = get_database()
    update_data = job_update.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update.",
        )
    if "required_skills" in update_data and update_data["required_skills"] is not None:
        update_data["required_skills"] = normalize_skill_list(update_data["required_skills"])
    if "preferred_skills" in update_data and update_data["preferred_skills"] is not None:
        update_data["preferred_skills"] = normalize_skill_list(update_data["preferred_skills"])

    result = await db.jobs.update_one(
        {
            "_id": ObjectId(job_id),
            "recruiter_id": str(recruiter["_id"]),
        },
        {"$set": update_data},
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )
    updated_job = await db.jobs.find_one({
        "_id": ObjectId(job_id),
        "recruiter_id": str(recruiter["_id"]),
    })
    return JobResponse(
        **_with_jd_suggestions({
            "id": str(updated_job["_id"]),
            **{
                key: value
                for key, value in updated_job.items()
                if key != "_id"
            },
        })
    )


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    """Delete a job and everything screened under it."""
    if not ObjectId.is_valid(job_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid job ID.",
        )
    db = get_database()
    recruiter_id = str(recruiter["_id"])
    job = await db.jobs.find_one({
        "_id": ObjectId(job_id),
        "recruiter_id": recruiter_id,
    })
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )
    resumes = await db.resumes.find({
        "job_id": job_id,
        "recruiter_id": recruiter_id,
    }).to_list(length=None)
    resume_ids = [str(resume["_id"]) for resume in resumes]
    if resume_ids:
        await db.candidates.delete_many({"resume_id": {"$in": resume_ids}})
    await db.screening_results.delete_many({"job_id": job_id, "recruiter_id": recruiter_id})
    await db.candidate_decisions.delete_many({
        "job_id": job_id,
        "recruiter_id": recruiter_id,
    })
    await db.resumes.delete_many({
        "job_id": job_id,
        "recruiter_id": recruiter_id,
    })
    for resume in resumes:
        stored_path = resume.get("stored_path")
        if stored_path:
            try:
                Path(stored_path).unlink(missing_ok=True)
            except OSError:
                pass
    await db.jobs.delete_one({
        "_id": ObjectId(job_id),
        "recruiter_id": recruiter_id,
    })
