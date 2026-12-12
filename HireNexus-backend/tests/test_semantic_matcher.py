"""Tests for Sentence Transformers semantic matching & TF-IDF fallback (Requirement 5.4)."""

from __future__ import annotations

import os
from unittest.mock import patch

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from app.core.config import settings
from app.services import scoring_service
from app.services.scoring_service import (
    _compute_embedding_similarity,
    _compute_tfidf_similarity,
    score_candidate_against_job,
)


def _reset_st_cache() -> None:
    scoring_service._sentence_model = None
    scoring_service._sentence_model_attempted = False


def test_sentence_transformers_off_by_default_uses_tfidf():
    assert settings.enable_sentence_transformers is False
    candidate = {
        "name": "Dev One",
        "skills": ["Python", "FastAPI"],
        "education": ["B.Tech CS"],
        "experience": ["Backend Engineer 2021 - 2024"],
        "experience_years": 3.0,
    }
    job = {
        "title": "Backend Engineer",
        "description": "Build Python FastAPI services and REST APIs.",
        "required_skills": ["Python", "FastAPI"],
        "preferred_skills": [],
        "min_experience": 2,
        "education": "Bachelor's",
    }
    scored = score_candidate_against_job(
        candidate, "Python FastAPI developer with 3 years experience", job
    )
    assert scored["score_breakdown"]["semantic_method"] == "sklearn_tfidf"
    assert 0.0 <= scored["semantic_score"] <= 100.0


def test_sentence_transformers_enabled_works_end_to_end():
    _reset_st_cache()
    candidate = {
        "name": "Dev Two",
        "skills": ["Python", "FastAPI"],
        "education": ["B.Tech CS"],
        "experience": ["Backend Engineer 2021 - 2024"],
        "experience_years": 3.0,
    }
    job = {
        "title": "Backend Engineer",
        "description": "Design Python FastAPI microservices and distributed APIs.",
        "required_skills": ["Python", "FastAPI"],
        "preferred_skills": [],
        "min_experience": 2,
        "education": "Bachelor's",
    }
    try:
        with patch.object(settings, "enable_sentence_transformers", True):
            scored = score_candidate_against_job(
                candidate,
                "Built Python FastAPI microservices and scalable backend APIs.",
                job,
            )
            assert scored["score_breakdown"]["semantic_method"] == "tfidf+sentence_transformers"
            assert 0.0 <= scored["semantic_score"] <= 100.0
    finally:
        _reset_st_cache()


def test_sentence_transformers_missing_model_falls_back_to_tfidf():
    _reset_st_cache()
    candidate = {
        "name": "Dev Three",
        "skills": ["Python"],
        "education": [],
        "experience": ["Software Developer 2022 - 2024"],
        "experience_years": 2.0,
    }
    job = {
        "title": "Python Engineer",
        "description": "Develop Python backend APIs.",
        "required_skills": ["Python"],
        "preferred_skills": [],
        "min_experience": 1,
        "education": "",
    }
    try:
        with patch.object(settings, "enable_sentence_transformers", True), patch(
            "sentence_transformers.SentenceTransformer",
            side_effect=OSError("Model unavailable offline"),
        ):
            assert _compute_embedding_similarity("job", "resume") is None
            scored = score_candidate_against_job(candidate, "Develop Python backend APIs.", job)
            assert scored["score_breakdown"]["semantic_method"] == "sklearn_tfidf"
            assert 0.0 <= scored["semantic_score"] <= 100.0
    finally:
        _reset_st_cache()


def test_tfidf_empty_input_returns_zero():
    sim, method = _compute_tfidf_similarity("", "   ")
    assert sim == 0.0
    assert method == "empty_text"
