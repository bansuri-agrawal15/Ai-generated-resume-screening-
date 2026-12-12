import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.config import settings
from app.database import get_database
from app.routes.auth import get_current_recruiter
from app.schemas.resumes import ResumeResponse
from app.services.resume_parser import compute_file_hash, parse_resume_document

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["Resumes"])

UPLOAD_DIR = Path("uploads/resumes").resolve()
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _to_resume_response(doc: dict, is_duplicate: bool = False) -> ResumeResponse:
    return ResumeResponse(
        id=str(doc["_id"]),
        job_id=doc["job_id"],
        recruiter_id=doc["recruiter_id"],
        original_filename=doc.get("original_filename", ""),
        file_type=doc.get("file_type", ""),
        upload_status=doc.get("upload_status", "uploaded"),
        extraction_status=doc.get("extraction_status"),
        extraction_error=doc.get("extraction_error"),
        extraction_limitations=doc.get("extraction_limitations", []),
        is_scanned=bool(doc.get("is_scanned", False)),
        ocr_used=bool(doc.get("ocr_used", False)),
        is_duplicate=is_duplicate,
        screening_status=doc.get("screening_status", "queued"),
        screening_error=doc.get("screening_error"),
        uploaded_at=doc["uploaded_at"],
    )


@router.post(
    "/{job_id}/resumes",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    job_id: str,
    file: UploadFile = File(...),
    recruiter: dict = Depends(get_current_recruiter),
):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    db = get_database()
    recruiter_id = str(recruiter["_id"])
    job = await db.jobs.find_one({"_id": ObjectId(job_id), "recruiter_id": recruiter_id})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    safe_name = os.path.basename(file.filename or "")
    extension = Path(safe_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed.")

    max_bytes = max(1, settings.max_upload_size_mb) * 1024 * 1024
    file_content = await file.read()
    if not file_content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(file_content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File size must not exceed {settings.max_upload_size_mb} MB.",
        )

    content_hash = compute_file_hash(file_content)
    existing = await db.resumes.find_one(
        {"job_id": job_id, "recruiter_id": recruiter_id, "content_hash": content_hash}
    )
    if existing is not None:
        # If the previous upload completed extraction, return it cleanly to avoid duplicates.
        if existing.get("extraction_status") == "completed":
            return _to_resume_response(existing, is_duplicate=True)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{ObjectId()}{extension}"
    file_path = (UPLOAD_DIR / stored_filename).resolve()
    if not str(file_path).startswith(str(UPLOAD_DIR) + os.sep):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    try:
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)

        extracted_text = ""
        extraction_status = "failed"
        extraction_error = None
        extraction_limitations: list[str] = []
        is_scanned = False
        ocr_used = False
        page_count = 0

        try:
            parsed = parse_resume_document(str(file_path))
            extracted_text = parsed["text"]
            page_count = parsed["page_count"]
            is_scanned = parsed["is_scanned"]
            ocr_used = parsed["ocr_used"]
            extraction_limitations = parsed["extraction_limitations"]
            extraction_status = "completed"
        except ValueError as error:
            extraction_error = str(error)

        now = datetime.now(timezone.utc)
        resume_data = {
            "job_id": job_id,
            "recruiter_id": recruiter_id,
            "original_filename": safe_name,
            "stored_path": str(file_path),
            "file_type": extension.lstrip("."),
            "file_size": len(file_content),
            "content_hash": content_hash,
            "upload_status": "uploaded",
            "extracted_text": extracted_text,
            "page_count": page_count,
            "is_scanned": is_scanned,
            "ocr_used": ocr_used,
            "extraction_limitations": extraction_limitations,
            "extraction_status": extraction_status,
            "extraction_error": extraction_error,
            "screening_status": "queued" if extraction_status == "completed" else "failed",
            "screening_error": extraction_error if extraction_status == "failed" else None,
            "uploaded_at": now,
            "updated_at": now,
        }

        if existing is not None:
            # Replace failed prior attempt cleanly without creating a duplicate record
            old_path = existing.get("stored_path")
            if old_path and Path(old_path).exists():
                try:
                    Path(old_path).unlink(missing_ok=True)
                except OSError:
                    pass
            await db.resumes.update_one({"_id": existing["_id"]}, {"$set": resume_data})
            updated = await db.resumes.find_one({"_id": existing["_id"]})
            return _to_resume_response(updated, is_duplicate=True)

        result = await db.resumes.insert_one(resume_data)
        resume_data["_id"] = result.inserted_id
        return _to_resume_response(resume_data, is_duplicate=False)
    except HTTPException:
        raise
    except Exception as exc:
        if file_path.exists():
            file_path.unlink(missing_ok=True)
        logger.error("Resume upload failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Resume upload failed.")


@router.get(
    "/{job_id}/resumes",
    response_model=list[ResumeResponse],
)
async def get_job_resumes(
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
    return [_to_resume_response(resume) for resume in resumes]
