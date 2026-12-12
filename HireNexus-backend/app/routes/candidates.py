from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.candidates import (
    CandidateDetailResponse,
    CandidateJobMatchResponse,
    CandidateResponse,
)
from app.services.candidate_extractor import (
    extract_structured_candidate,
    save_candidate_from_extraction,
)
from app.services.candidate_view import build_candidate_details
from app.services.recommendation_bands import classify_recommendation_band

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.get("", response_model=list[CandidateDetailResponse])
async def list_candidates(
    job_id: str | None = None,
    recruiter: dict = Depends(get_current_recruiter),
):
    """All screened candidates for the recruiter, best match first.

    Pass ``job_id`` to limit the list to a single job.
    """
    if job_id is not None and not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])
    resume_filter: dict = {"recruiter_id": recruiter_id}
    if job_id is not None:
        resume_filter["job_id"] = job_id

    resumes = await db.resumes.find(resume_filter).to_list(length=None)
    resumes_by_id = {str(r["_id"]): r for r in resumes}
    if not resumes_by_id:
        return []

    candidates = await db.candidates.find(
        {"resume_id": {"$in": list(resumes_by_id)}}
    ).to_list(length=None)
    return await build_candidate_details(db, recruiter_id, candidates, resumes_by_id)


@router.get("/{candidate_id}", response_model=CandidateDetailResponse)
async def get_candidate(
    candidate_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(candidate_id):
        raise HTTPException(status_code=400, detail="Invalid candidate ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])
    candidate = await db.candidates.find_one({"_id": ObjectId(candidate_id)})
    if candidate is None or not ObjectId.is_valid(str(candidate.get("resume_id"))):
        raise HTTPException(status_code=404, detail="Candidate not found.")

    resume = await db.resumes.find_one(
        {"_id": ObjectId(candidate["resume_id"]), "recruiter_id": recruiter_id}
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")

    details = await build_candidate_details(
        db,
        recruiter_id,
        [candidate],
        {str(resume["_id"]): resume},
    )
    return details[0]


@router.get("/{candidate_id}/match/{job_id}", response_model=CandidateJobMatchResponse)
async def get_candidate_job_match(
    candidate_id: str,
    job_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(candidate_id):
        raise HTTPException(status_code=400, detail="Invalid candidate ID.")
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])

    job = await db.jobs.find_one({"_id": ObjectId(job_id), "recruiter_id": recruiter_id})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    candidate = await db.candidates.find_one({"_id": ObjectId(candidate_id)})
    if candidate is None or not ObjectId.is_valid(str(candidate.get("resume_id"))):
        raise HTTPException(status_code=404, detail="Candidate not found.")

    resume = await db.resumes.find_one(
        {"_id": ObjectId(candidate["resume_id"]), "recruiter_id": recruiter_id}
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")

    result = await db.screening_results.find_one(
        {"job_id": job_id, "candidate_id": candidate_id}
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Screening result not found for this job.")

    return CandidateJobMatchResponse(
        candidate_id=candidate_id,
        job_id=job_id,
        job_title=job.get("title", ""),
        candidate_name=candidate.get("name"),
        rank=result.get("rank"),
        is_tied=bool(result.get("is_tied", False)),
        match_score=float(result.get("match_score") or result.get("overall_score") or 0.0),
        overall_score=float(result.get("overall_score") or 0.0),
        recommendation_band=result.get("recommendation_band")
        or classify_recommendation_band(result.get("overall_score")),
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
        explanation=result.get("explanation", ""),
        processing_status=result.get("processing_status", "completed"),
        screened_at=result.get("created_at"),
    )


@router.post(
    "/extract/{resume_id}",
    response_model=CandidateResponse,
    status_code=201,
)
async def create_candidate_from_extraction(
    resume_id: str,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])
    resume = await db.resumes.find_one(
        {"_id": ObjectId(resume_id), "recruiter_id": recruiter_id}
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")

    extracted_data = resume.get("candidate_data")
    if not extracted_data:
        text = resume.get("extracted_text", "")
        if not text.strip():
            raise HTTPException(
                status_code=400,
                detail="Structured candidate data is not available (resume has no extracted text).",
            )
        job = None
        if ObjectId.is_valid(str(resume.get("job_id"))):
            job = await db.jobs.find_one(
                {"_id": ObjectId(resume["job_id"]), "recruiter_id": recruiter_id}
            )
        job_skills = (job.get("required_skills", []) + job.get("preferred_skills", [])) if job else None
        extracted_data = await extract_structured_candidate(
            text,
            fallback_name=Path(resume.get("original_filename", "")).name,
            job_skills=job_skills,
            use_llm=True,
        )
        await db.resumes.update_one(
            {"_id": resume["_id"]},
            {"$set": {"candidate_data": extracted_data}},
        )

    candidate = await save_candidate_from_extraction(db, resume, extracted_data)
    return CandidateResponse(
        id=str(candidate["_id"]),
        resume_id=candidate["resume_id"],
        recruiter_id=candidate.get("recruiter_id"),
        job_id=candidate.get("job_id"),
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
        projects=candidate.get("projects", []),
        certifications=candidate.get("certifications", []),
        extraction_method=candidate.get("extraction_method", "deterministic_fallback"),
    )
