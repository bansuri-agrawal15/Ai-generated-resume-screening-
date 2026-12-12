"""Tests for configurable recommendation bands & no auto-rejection (Requirement 5.5)."""

from __future__ import annotations

import os
from unittest.mock import AsyncMock, patch

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.recommendation_bands import (
    classify_recommendation_band,
    get_recommendation_thresholds,
)
from tests.test_screening_pipeline import (
    _make_pdf_bytes,
    _register_and_login,
    isolated_env,  # noqa: F401
)


def test_recommendation_band_boundaries():
    assert classify_recommendation_band(None) is None
    assert classify_recommendation_band(100.0)["key"] == "strong_match"
    assert classify_recommendation_band(85.0)["key"] == "strong_match"
    assert classify_recommendation_band(84.9)["key"] == "good_match"
    assert classify_recommendation_band(70.0)["key"] == "good_match"
    assert classify_recommendation_band(69.9)["key"] == "moderate_fit"
    assert classify_recommendation_band(55.0)["key"] == "moderate_fit"
    assert classify_recommendation_band(54.9)["key"] == "low_fit"
    assert classify_recommendation_band(0.0)["key"] == "low_fit"
    assert classify_recommendation_band(85.0)["name"] == "Strong Match (85–100%)"
    assert classify_recommendation_band(70.0)["name"] == "Good Match (70–84%)"
    assert classify_recommendation_band(55.0)["name"] == "Moderate Fit (55–69%)"
    assert classify_recommendation_band(30.0)["name"] == "Low Fit (<55%)"
    assert classify_recommendation_band(30.0)["decision_support_only"] is True


def test_recommendation_band_configurable_and_invalid_threshold_fallback():
    with patch.object(settings, "band_strong_min", 90.0), patch.object(
        settings, "band_good_min", 75.0
    ), patch.object(settings, "band_moderate_min", 60.0):
        assert get_recommendation_thresholds() == (90.0, 75.0, 60.0)
        assert classify_recommendation_band(88.0)["key"] == "good_match"
        assert classify_recommendation_band(90.0)["key"] == "strong_match"

    # Invalid ordering falls back safely to (85, 70, 55)
    with patch.object(settings, "band_strong_min", 50.0), patch.object(
        settings, "band_good_min", 80.0
    ), patch.object(settings, "band_moderate_min", 60.0):
        assert get_recommendation_thresholds() == (85.0, 70.0, 55.0)


def test_low_score_candidate_is_never_auto_rejected(isolated_env):  # noqa: F811
    with TestClient(app) as client:
        token = _register_and_login(client, "band_test@example.com", "Band Tester")
        headers = {"Authorization": f"Bearer {token}"}

        job = client.post(
            "/api/jobs",
            headers=headers,
            json={
                "title": "Principal Rust Systems Engineer",
                "company": "HireNexus",
                "description": "Build low-latency Rust networking and Kubernetes operators.",
                "required_skills": ["Rust", "Kubernetes", "Docker", "PostgreSQL"],
                "preferred_skills": ["GraphQL"],
                "min_experience": 6,
                "education": "Master's in CS",
            },
        )
        assert job.status_code == 201
        job_id = job.json()["id"]

        resume = client.post(
            f"/api/jobs/{job_id}/resumes",
            headers=headers,
            files={
                "file": (
                    "junior.pdf",
                    _make_pdf_bytes(
                        "Sam Patel\nsam@example.com\n"
                        "Summary: Entry-level retail coordinator.\n"
                    ),
                    "application/pdf",
                )
            },
        )
        assert resume.status_code == 201

        with patch(
            "app.services.candidate_extractor.extract_candidate_with_llm",
            new=AsyncMock(return_value=(None, "No LLM key")),
        ), patch(
            "app.services.scoring_service.generate_candidate_insights_with_llm",
            new=AsyncMock(return_value=(None, "No LLM key")),
        ):
            screened = client.post(f"/api/jobs/{job_id}/screen", headers=headers)
            assert screened.status_code == 200

        results = client.get(f"/api/jobs/{job_id}/results", headers=headers)
        assert results.status_code == 200
        row = results.json()[0]
        assert row["recommendation_band"]["key"] == "low_fit"
        assert row["recommendation_band"]["decision_support_only"] is True
        assert row["decision_status"] == "under_review"  # Never auto-rejected
