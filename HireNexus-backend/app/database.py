import logging
from pymongo import AsyncMongoClient
from app.core.config import settings

logger = logging.getLogger(__name__)

client: AsyncMongoClient | None = None
database = None


async def ensure_indexes(db) -> None:
    """Create MongoDB indexes idempotently without disturbing existing data."""
    try:
        await db.users.create_index("email", unique=True)
        await db.jobs.create_index([("recruiter_id", 1), ("created_at", -1)])
        await db.resumes.create_index([("job_id", 1), ("recruiter_id", 1), ("uploaded_at", -1)])
        await db.resumes.create_index([("job_id", 1), ("recruiter_id", 1), ("content_hash", 1)])
        await db.candidates.create_index("resume_id", unique=True)
        await db.candidates.create_index([("recruiter_id", 1), ("job_id", 1)])
        await db.screening_results.create_index(
            [("job_id", 1), ("candidate_id", 1)],
            unique=True,
        )
        await db.screening_results.create_index([("job_id", 1), ("recruiter_id", 1), ("rank", 1)])
        await db.candidate_decisions.create_index(
            [("job_id", 1), ("candidate_id", 1), ("recruiter_id", 1)],
            unique=True,
        )
    except Exception as exc:
        logger.warning("Index initialization warning: %s", type(exc).__name__)


async def connect_to_mongo() -> None:
    global client, database
    client = AsyncMongoClient(settings.mongodb_url)
    await client.admin.command("ping")
    database = client[settings.database_name]
    await ensure_indexes(database)
    logger.info("Connected to MongoDB successfully.")


async def close_mongo_connection() -> None:
    global client, database
    if client is not None:
        await client.close()
        client = None
        database = None
        logger.info("MongoDB connection closed.")


def get_database():
    if database is None:
        raise RuntimeError("Database is not connected.")
    return database
