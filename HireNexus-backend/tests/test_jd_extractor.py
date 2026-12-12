"""Tests for free-text job description extraction (Requirement 5.3)."""

from __future__ import annotations

import os

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from app.services.jd_extractor import build_jd_suggestions, extract_job_requirements_from_text


def test_jd_extractor_empty_input():
    result = extract_job_requirements_from_text("", "")
    assert result["required_skills"] == []
    assert result["preferred_skills"] == []
    assert result["min_experience"] is None
    assert result["education"] == ""
    assert result["responsibilities"] == []


def test_jd_extractor_extracts_normalized_skills_exp_edu_and_responsibilities():
    jd_text = (
        "Responsibilities\n"
        "- Design scalable FastAPI microservices and Mongo pipelines.\n"
        "- Lead code reviews and mentor backend engineers.\n"
        "Required Skills\n"
        "- 4+ years of experience with Python, FastAPI, Mongo, and JS\n"
        "- Bachelor's degree in Computer Science\n"
        "Preferred Skills\n"
        "- Experience with k8s, Docker, and AWS\n"
    )
    extracted = extract_job_requirements_from_text(jd_text, title="Senior Backend Engineer")

    assert "Python" in extracted["required_skills"]
    assert "FastAPI" in extracted["required_skills"]
    assert "MongoDB" in extracted["required_skills"]
    assert "JavaScript" in extracted["required_skills"]
    assert "Kubernetes" in extracted["preferred_skills"]
    assert "Docker" in extracted["preferred_skills"]
    assert "AWS" in extracted["preferred_skills"]
    assert extracted["min_experience"] == 4.0
    assert "Computer Science" in extracted["education"]
    assert len(extracted["responsibilities"]) >= 2


def test_build_jd_suggestions_prioritizes_recruiter_entered_fields():
    job = {
        "title": "Platform Engineer",
        "description": (
            "Responsibilities\n"
            "- Build Kubernetes deployment tooling.\n"
            "Required Skills: Python, FastAPI, Docker\n"
            "Preferred: Terraform, AWS\n"
            "Minimum 5 years experience. Master's degree in CS.\n"
        ),
        "required_skills": ["Python"],
        "preferred_skills": [],
        "min_experience": 3,
        "education": "Bachelor's in CS",
    }
    suggestions = build_jd_suggestions(job)

    # Recruiter-entered fields take priority and are marked as overridden
    assert "Python" not in suggestions["suggested_required_skills"]
    assert "FastAPI" in suggestions["suggested_required_skills"]
    assert "Terraform" in suggestions["suggested_preferred_skills"]
    assert suggestions["suggested_min_experience"] is None  # recruiter set 3
    assert suggestions["suggested_education"] == ""  # recruiter set Bachelor's
    assert "required_skills" in suggestions["recruiter_override_fields"]
    assert "min_experience" in suggestions["recruiter_override_fields"]
    assert "education" in suggestions["recruiter_override_fields"]
    assert suggestions["requires_recruiter_save"] is True
