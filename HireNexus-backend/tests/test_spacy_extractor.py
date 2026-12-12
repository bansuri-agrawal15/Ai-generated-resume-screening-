"""Tests for optional spaCy candidate supplementation (Requirement 5.2)."""

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import patch

import pytest

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from app.core.config import settings
from app.services.candidate_extractor import extract_structured_candidate
from app.services.scoring_service import score_candidate_against_job
from app.services.spacy_extractor import extract_with_spacy, reset_spacy_cache


def test_spacy_setting_is_off_by_default():
    assert settings.enable_spacy_extraction is False


def test_spacy_empty_input_leaves_fields_blank():
    data, notes = extract_with_spacy("   \n  ")
    assert data["name"] is None
    assert data["location"] is None
    assert data["skills"] == []
    assert data["education"] == []
    assert data["experience"] == []
    assert data["certifications"] == []
    assert data["evidence"] == {}
    assert notes == []


def test_spacy_missing_model_fallback_is_safe():
    reset_spacy_cache()
    with patch("app.services.spacy_extractor._get_nlp", return_value=None):
        data, notes = extract_with_spacy("Jane Doe\nPython developer in Austin")
    assert data["name"] is None
    assert data["skills"] == []
    assert len(notes) == 1
    assert "unavailable" in notes[0].lower()


def test_spacy_preserves_evidence_and_leaves_unknowns_blank():
    fake_doc = SimpleNamespace(
        ents=[
            SimpleNamespace(text="Aarav Mehta", label_="PERSON", sent=SimpleNamespace(text="Aarav Mehta")),
            SimpleNamespace(text="Bengaluru", label_="GPE", sent=SimpleNamespace(text="Based in Bengaluru")),
            SimpleNamespace(text="Acme Cloud", label_="ORG", sent=SimpleNamespace(text="Senior Engineer at Acme Cloud (2021 - 2024)")),
            SimpleNamespace(text="2021 - 2024", label_="DATE", sent=SimpleNamespace(text="Senior Engineer at Acme Cloud (2021 - 2024)")),
        ],
        noun_chunks=[
            SimpleNamespace(text="Python"),
            SimpleNamespace(text="k8s"),
        ],
    )
    fake_nlp = lambda _txt: fake_doc
    resume_text = (
        "Aarav Mehta\n"
        "Based in Bengaluru\n"
        "Skills: Python, k8s\n"
        "Senior Engineer at Acme Cloud (2021 - 2024)\n"
    )
    data, notes = extract_with_spacy(resume_text, nlp_override=fake_nlp)
    assert notes == []
    assert data["name"] == "Aarav Mehta"
    assert data["location"] == "Bengaluru"
    assert "Python" in data["skills"]
    assert "Kubernetes" in data["skills"]
    assert data["education"] == []  # unknown stays blank
    assert data["certifications"] == []  # unknown stays blank
    assert "Aarav Mehta" in data["evidence"]["name"]
    assert any("Acme Cloud" in line for line in data["evidence"]["experience"])


@pytest.mark.asyncio
async def test_spacy_supplements_without_overwriting_and_default_scores_identical():
    resume_text = (
        "Rohan Kapoor\n"
        "rohan@example.com\n"
        "Skills: Python, FastAPI\n"
        "Work Experience\n"
        "Backend Engineer Jan 2021 - Present\n"
        "Education\n"
        "B.Tech in Computer Science\n"
    )
    job = {
        "title": "Backend Engineer",
        "description": "Build Python FastAPI services.",
        "required_skills": ["Python", "FastAPI"],
        "preferred_skills": ["Docker"],
        "min_experience": 2,
        "education": "Bachelor's degree",
    }

    default_extracted = await extract_structured_candidate(resume_text, use_llm=False)
    explicit_off = await extract_structured_candidate(resume_text, use_llm=False, use_spacy=False)
    assert default_extracted == explicit_off
    assert default_extracted["spacy_evidence"] == {}

    score_default = score_candidate_against_job(default_extracted, resume_text, job)
    score_off = score_candidate_against_job(explicit_off, resume_text, job)
    assert score_default["overall_score"] == score_off["overall_score"]

    # When enabled, spaCy supplements missing location without overwriting regex name
    spacy_patch = (
        {
            "name": "Different Name Should Not Overwrite",
            "location": "Pune",
            "skills": ["Docker"],
            "education": [],
            "experience": [],
            "certifications": ["AWS Certified Developer"],
            "evidence": {"location": ["Pune"], "certifications": ["AWS Certified Developer"]},
        },
        [],
    )
    with patch("app.services.candidate_extractor.extract_with_spacy", return_value=spacy_patch):
        supplemented = await extract_structured_candidate(resume_text, use_llm=False, use_spacy=True)

    assert supplemented["name"] == "Rohan Kapoor"  # regex preserved
    assert supplemented["location"] == "Pune"  # missing field filled
    assert "AWS Certified Developer" in supplemented["certifications"]
    assert "spacy" in supplemented["extraction_method"]
    assert supplemented["spacy_evidence"]["location"] == ["Pune"]
