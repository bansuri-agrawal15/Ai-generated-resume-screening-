from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import connect_to_mongo, close_mongo_connection

from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.routes.jobs import router as jobs_router
from app.routes.resumes import router as resumes_router
from app.routes.screening import router as screening_router
from app.routes.results import router as results_router
from app.routes.candidates import router as candidates_router
from app.routes.decisions import router as decisions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title="AI Resume Screening API",
    description="Backend APIs for the HireNexus Platform.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(resumes_router, prefix="/api")
app.include_router(screening_router, prefix="/api")
app.include_router(results_router, prefix="/api")
app.include_router(candidates_router, prefix="/api")
app.include_router(decisions_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "message": "Welcome to the HireNexus API",
        "docs": "/docs"
    }