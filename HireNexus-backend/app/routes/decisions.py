
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.decisions import (
    CandidateDecisionUpdate,
    CandidateDecisionResponse,
)


router = APIRouter(prefix="/candidates", tags=["Candidate Decisions"])


@router.patch(
    "/{candidate_id}/decision",
    response_model=CandidateDecisionResponse,
)
async def update_candidate_decision(
    candidate_id: str,
    decision: CandidateDecisionUpdate,
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(candidate_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid candidate ID.",
        )

    db = get_database()

    candidate = await db.candidates.find_one({
        "_id": ObjectId(candidate_id),
    })

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found.",
        )

    resume_id = candidate.get("resume_id")

    if not ObjectId.is_valid(str(resume_id)):
        raise HTTPException(
            status_code=404,
            detail="Candidate resume not found.",
        )

    resume = await db.resumes.find_one({
        "_id": ObjectId(str(resume_id)),
        "recruiter_id": str(recruiter["_id"]),
    })

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found.",
        )

    job_id = resume["job_id"]
    recruiter_id = str(recruiter["_id"])
    now = datetime.now(timezone.utc)

    key = {
        "job_id": job_id,
        "candidate_id": candidate_id,
        "recruiter_id": recruiter_id,
    }

    existing = await db.candidate_decisions.find_one(key)

    # A candidate with no decision yet is implicitly "under_review".
    previous_status = existing["status"] if existing else "under_review"
    previous_notes = existing.get("notes", "") if existing else ""

    labels = {
        "shortlisted": "Shortlisted",
        "rejected": "Rejected",
        "under_review": "In Review",
    }

    activity = []
    if decision.status != previous_status:
        activity.append({
            "action": f"Status updated to {labels[decision.status]}",
            "actor": recruiter["name"],
            "time": now,
        })
    if decision.notes and decision.notes != previous_notes:
        activity.append({
            "action": f'Recruiter note: "{decision.notes}"',
            "actor": recruiter["name"],
            "time": now,
        })

    set_fields = {**key, "status": decision.status, "updated_at": now}
    update = {"$set": set_fields}

    if decision.notes is not None:
        set_fields["notes"] = decision.notes
    else:
        update["$setOnInsert"] = {"notes": ""}

    if activity:
        update["$push"] = {"activity": {"$each": activity}}

    await db.candidate_decisions.update_one(key, update, upsert=True)

    saved_decision = await db.candidate_decisions.find_one(key)

    return CandidateDecisionResponse(
        id=str(saved_decision["_id"]),
        **{
            field: value
            for field, value in saved_decision.items()
            if field not in ("_id", "activity")
        },
    )
