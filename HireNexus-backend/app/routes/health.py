from fastapi import APIRouter
from app.database import get_database

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    db = get_database()
    await db.command("ping")
    return {
        "status": "healthy",
        "database": "connected",
        "message": "AI Resume Screening backend is running."
    }
