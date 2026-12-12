
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, ConfigDict


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    company: str = Field(default="", max_length=150)
    description: str = Field(min_length=10)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience: float = Field(default=0, ge=0)
    education: str = ""


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=150)
    company: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, min_length=10)
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    min_experience: float | None = Field(default=None, ge=0)
    education: str | None = None


class JobExtractPreviewRequest(BaseModel):
    title: str = ""
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience: float = Field(default=0, ge=0)
    education: str = ""


class JobResponse(BaseModel):
    id: str
    recruiter_id: str
    title: str
    company: str = ""
    description: str
    required_skills: list[str]
    preferred_skills: list[str]
    min_experience: float
    education: str
    created_at: datetime
    extracted_suggestions: dict[str, Any] | None = None

    model_config = ConfigDict(from_attributes=True)
