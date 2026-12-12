"""Tests for Task 3: JD extraction toggle, recruiter review & override, and score stability."""

from __future__ import annotations

import os
from unittest.mock import patch

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services.scoring_service import score_candidate_against_job
from tests.test_screening_pipeline import _register_and_login, isolated_env  # noqa: F401


def test_jd_extraction_setting_is_off_by_default():
    assert settings.enable_jd_extraction is False


def test_jd_suggestions_do_not_affect_scoring_until_recruiter_saves(isolated_env):  # noqa: F811
    resume_text = (
        "Neha Verma\nneha@example.com\n"
        "Skills: Python, FastAPI, Kubernetes, Terraform\n"
        "Work Experience\nSoftware Engineer Jan 2021 - Present\n"
        "Education\nB.Tech Computer Science\n"
    )
    candidate = {
        "name": "Neha Verma",
        "skills": ["Python", "FastAPI", "Kubernetes", "Terraform"],
        "education": ["B.Tech Computer Science"],
        "experience": ["Software Engineer Jan 2021 - Present"],
        "experience_years": 3.0,
    }

    with TestClient(app) as client:
        token = _register_and_login(client, "jd_rev@example.com", "JD Reviewer")
        headers = {"Authorization": f"Bearer {token}"}

        payload = {
            "title": "Backend Engineer",
            "company": "HireNexus",
            "description": (
                "Required Skills: Python, FastAPI, Docker, MongoDB\n"
                "Preferred Skills: Kubernetes, Terraform\n"
                "Minimum 3 years experience. Bachelor's degree in CS."
            ),
            "required_skills": ["Python", "FastAPI"],
            "preferred_skills": [],
            "min_experience": 2,
            "education": "Bachelor's in CS",
        }

        # 1. Default OFF: extracted_suggestions is None
        res_off = client.post("/api/jobs", headers=headers, json=payload)
        assert res_off.status_code == 201
        assert res_off.json()["extracted_suggestions"] is None
        score_when_off = score_candidate_against_job(candidate, resume_text, res_off.json())["overall_score"]

        # 2. Enabled ON: extracted_suggestions returned separately; job fields unchanged
        with patch.object(settings, "enable_jd_extraction", True):
            res_on = client.post("/api/jobs", headers=headers, json=payload)
            assert res_on.status_code == 201
            body_on = res_on.json()
            assert body_on["required_skills"] == ["Python", "FastAPI"]
            assert body_on["min_experience"] == 2.0
            sug = body_on["extracted_suggestions"]
            assert sug is not None
            assert "Docker" in sug["suggested_required_skills"]
            assert "Kubernetes" in sug["suggested_preferred_skills"]
            assert sug["requires_recruiter_save"] is True

            # Score BEFORE recruiter saves extracted fields must remain identical!
            score_before_save = score_candidate_against_job(candidate, resume_text, body_on)["overall_score"]
            assert score_before_save == score_when_off

            # Preview endpoint returns suggestions without modifying any job
            preview = client.post(
                "/api/jobs/extract-requirements",
                headers=headers,
                json=payload,
            )
            assert preview.status_code == 200
            assert preview.json()["enabled"] is True
            assert "Docker" in preview.json()["suggestions"]["suggested_required_skills"]

            # 3. After recruiter explicitly saves reviewed skills, scoring reflects them
            updated = client.put(
                f"/api/jobs/{body_on['id']}",
                headers=headers,
                json={"required_skills": ["Python", "FastAPI", "Docker", "MongoDB"]},
            )
            assert updated.status_code == 200
            score_after_save = score_candidate_against_job(
                candidate, resume_text, updated.json()
            )["overall_score"]
            assert score_after_save < score_before_save
