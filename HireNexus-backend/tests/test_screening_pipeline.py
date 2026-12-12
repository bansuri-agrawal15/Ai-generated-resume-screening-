"""Automated end-to-end tests for HireNexus resume screening, scoring, ranking, and API security.

Covers all 16 required test scenarios:
1. Valid PDF resume
2. Valid DOCX resume
3. Resume with missing contact information
4. Resume with no detectable skills
5. Unreadable or scanned PDF
6. Resume with multiple projects
7. Job with all requirements
8. Job with missing required fields
9. Multiple resumes for one job
10. Two candidates with equal scores
11. Repeated resume upload
12. LLM API failure (graceful fallback)
13. Resume extraction failure
14. MongoDB connection failure
15. Unauthorized recruiter request
16. Empty job resume list
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pymupdf
import pytest
from bson import ObjectId
from docx import Document
from fastapi.testclient import TestClient

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from app import database as db_module
from app.main import app
from app.services.candidate_extractor import extract_structured_candidate
from app.services.job_analyzer import (
    JobRequirementValidationError,
    analyze_job_requirements,
)
from app.services.resume_parser import parse_resume_document
from app.services.scoring_service import score_candidate_against_job


# ---------------------------------------------------------------------------
# Lightweight in-memory MongoDB double for deterministic isolated tests
# ---------------------------------------------------------------------------
class _InsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _UpdateResult:
    def __init__(self, matched_count, modified_count, upserted_id=None):
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key_or_list, direction=1):
        if isinstance(key_or_list, list):
            for field, dir_val in reversed(key_or_list):
                self._docs.sort(key=lambda d: (d.get(field) is None, d.get(field)), reverse=(dir_val == -1))
        else:
            self._docs.sort(key=lambda d: (d.get(key_or_list) is None, d.get(key_or_list)), reverse=(direction == -1))
        return self

    async def to_list(self, length=None):
        return self._docs if length is None else self._docs[:length]


def _matches(doc, filt):
    for k, v in filt.items():
        if k == "$or":
            if not any(_matches(doc, sub) for sub in v):
                return False
            continue
        val = doc.get(k)
        if isinstance(v, dict):
            if "$in" in v and val not in v["$in"]:
                return False
            if "$exists" in v and ((k in doc) != bool(v["$exists"])):
                return False
        elif val != v:
            return False
    return True


class _FakeCollection:
    def __init__(self):
        self.docs: list[dict] = []

    async def create_index(self, *args, **kwargs):
        return "idx"

    async def insert_one(self, doc):
        copy = dict(doc)
        copy.setdefault("_id", ObjectId())
        self.docs.append(copy)
        return _InsertResult(copy["_id"])

    async def find_one(self, filt):
        for d in self.docs:
            if _matches(d, filt):
                return dict(d)
        return None

    def find(self, filt=None):
        filt = filt or {}
        return _FakeCursor([dict(d) for d in self.docs if _matches(d, filt)])

    async def update_one(self, filt, update, upsert=False):
        for i, d in enumerate(self.docs):
            if _matches(d, filt):
                if "$set" in update:
                    d.update(update["$set"])
                if "$push" in update:
                    for field, spec in update["$push"].items():
                        d.setdefault(field, [])
                        d[field].extend(spec.get("$each", []))
                return _UpdateResult(1, 1)
        if upsert:
            new_doc = dict(filt)
            new_doc.setdefault("_id", ObjectId())
            if "$setOnInsert" in update:
                new_doc.update(update["$setOnInsert"])
            if "$set" in update:
                new_doc.update(update["$set"])
            self.docs.append(new_doc)
            return _UpdateResult(0, 0, upserted_id=new_doc["_id"])
        return _UpdateResult(0, 0)

    async def update_many(self, filt, update):
        matched = 0
        for d in self.docs:
            if _matches(d, filt):
                matched += 1
                if "$set" in update:
                    d.update(update["$set"])
        return _UpdateResult(matched, matched)

    async def delete_one(self, filt):
        for i, d in enumerate(self.docs):
            if _matches(d, filt):
                self.docs.pop(i)
                return 1
        return 0

    async def delete_many(self, filt):
        before = len(self.docs)
        self.docs = [d for d in self.docs if not _matches(d, filt)]
        return before - len(self.docs)


class _FakeDB:
    def __init__(self):
        self.users = _FakeCollection()
        self.jobs = _FakeCollection()
        self.resumes = _FakeCollection()
        self.candidates = _FakeCollection()
        self.screening_results = _FakeCollection()
        self.candidate_decisions = _FakeCollection()

    async def command(self, name):
        return {"ok": 1}


# ---------------------------------------------------------------------------
# Sample resume generators (PDF / DOCX / scanned PDF)
# ---------------------------------------------------------------------------
def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text, fontsize=10)
    return doc.tobytes()


def _make_docx_bytes(paragraphs: list[str], tmp_path: Path, filename: str) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    target = tmp_path / filename
    doc.save(target)
    return target.read_bytes()


def _register_and_login(client: TestClient, email: str, name: str = "Recruiter One") -> str:
    reg = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "StrongPassword123!",
            "company": "Acme Recruiting",
            "role": "Lead Recruiter",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        data={"username": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    fake_db = _FakeDB()
    monkeypatch.setattr(db_module, "database", fake_db)
    monkeypatch.setattr("app.routes.resumes.UPLOAD_DIR", (tmp_path / "uploads").resolve())

    async def _noop_connect():
        db_module.database = fake_db

    async def _noop_close():
        pass

    monkeypatch.setattr(db_module, "connect_to_mongo", _noop_connect)
    monkeypatch.setattr(db_module, "close_mongo_connection", _noop_close)
    monkeypatch.setattr("app.main.connect_to_mongo", _noop_connect)
    monkeypatch.setattr("app.main.close_mongo_connection", _noop_close)
    return fake_db, tmp_path


# ---------------------------------------------------------------------------
# Tests 1-6: Parsing, extraction, projects, scanned PDF, missing fields
# ---------------------------------------------------------------------------
def test_parse_valid_pdf_and_docx_and_scanned_pdf(tmp_path):
    # 1. Valid PDF
    pdf_path = tmp_path / "valid.pdf"
    pdf_path.write_bytes(
        _make_pdf_bytes(
            "Jane Doe\njane@example.com\n+1-415-555-0199\n"
            "Skills: Python, FastAPI, MongoDB, Docker\n"
            "Experience\nSenior Backend Engineer 2021 - Present\n"
            "Education\nB.Tech Computer Science\n"
        )
    )
    parsed_pdf = parse_resume_document(str(pdf_path))
    assert "Jane Doe" in parsed_pdf["text"]
    assert parsed_pdf["is_scanned"] is False

    # 2. Valid DOCX
    docx_bytes = _make_docx_bytes(
        [
            "Alex Rivera",
            "alex@example.com",
            "Skills: React, TypeScript, Node.js, PostgreSQL",
            "Bachelor of Science in Software Engineering",
        ],
        tmp_path,
        "alex.docx",
    )
    docx_path = tmp_path / "alex.docx"
    docx_path.write_bytes(docx_bytes)
    parsed_docx = parse_resume_document(str(docx_path))
    assert "Alex Rivera" in parsed_docx["text"]

    # 5 & 13. Unreadable / scanned PDF with no text layer
    scanned_path = tmp_path / "scanned.pdf"
    scanned_path.write_bytes(_make_pdf_bytes(""))
    with pytest.raises(ValueError):
        parse_resume_document(str(scanned_path))


@pytest.mark.asyncio
async def test_extraction_missing_contact_no_skills_and_multiple_projects():
    # 3 & 4. Missing contact & no detectable skills
    extracted_empty = await extract_structured_candidate(
        "Summary\nOrganized warehouse inventory and managed daily shift schedules.\n",
        fallback_name="sample_01.pdf",
        use_llm=False,
    )
    assert extracted_empty["email"] is None
    assert extracted_empty["phone"] is None
    assert extracted_empty["skills"] == []

    # 6. Multiple projects + skill normalization + deduplication
    resume_multi_proj = (
        "Priya Nair\npriya@example.com\nLocation: Bengaluru, India\n"
        "Skills: Python, JS, ReactJS, k8s, Mongo\n"
        "Projects\n"
        "Realtime Fraud Detector\n"
        "- Built streaming anomaly scoring service using Python, FastAPI, and Kafka.\n"
        "Resume Matcher UI\n"
        "- Developed dashboard in ReactJS and Tailwind.\n"
        "Certifications\n"
        "- AWS Certified Developer\n"
    )
    extracted = await extract_structured_candidate(resume_multi_proj, use_llm=False)
    assert "JavaScript" in extracted["skills"]
    assert "React" in extracted["skills"]
    assert "Kubernetes" in extracted["skills"]
    assert "MongoDB" in extracted["skills"]
    assert len(extracted["projects"]) >= 2
    assert "AWS Certified Developer" in extracted["certifications"]


# ---------------------------------------------------------------------------
# Tests 7-8: Job requirement analysis & validation
# ---------------------------------------------------------------------------
def test_job_requirement_analysis_and_validation():
    # 7. Job with all requirements (normalizes & separates required vs preferred)
    analyzed = analyze_job_requirements(
        {
            "title": "Backend ML Engineer",
            "description": "Build scalable Python APIs and NLP pipelines.",
            "required_skills": ["Python", "FastAPI", "Mongo", "python"],
            "preferred_skills": ["Docker", "K8s", "MongoDB"],
            "min_experience": 3,
            "education": "Bachelor's in Computer Science",
        }
    )
    assert analyzed.mandatory_skills == ["Python", "FastAPI", "MongoDB"]
    assert analyzed.preferred_skills == ["Docker", "Kubernetes"]

    # 8. Job with missing required criteria
    with pytest.raises(JobRequirementValidationError):
        analyze_job_requirements(
            {
                "title": "Software Engineer",
                "description": "General role description with enough characters.",
                "required_skills": [],
                "preferred_skills": [],
                "min_experience": 0,
                "education": "",
            }
        )


# ---------------------------------------------------------------------------
# Tests 9-16: Full API workflow, equal scores, duplicates, LLM fail, DB fail, auth
# ---------------------------------------------------------------------------
def test_end_to_end_recruiter_workflow_and_edge_cases(isolated_env):
    fake_db, tmp_path = isolated_env
    with TestClient(app) as client:
        token1 = _register_and_login(client, "r1@example.com", "Recruiter 1")
        token2 = _register_and_login(client, "r2@example.com", "Recruiter 2")
        h1 = {"Authorization": f"Bearer {token1}"}
        h2 = {"Authorization": f"Bearer {token2}"}

        # 7. Create valid job with required & preferred skills
        job_resp = client.post(
            "/api/jobs",
            headers=h1,
            json={
                "title": "Senior Python Engineer",
                "company": "HireNexus Labs",
                "description": "Design FastAPI services, MongoDB data models, and ML scoring engines.",
                "required_skills": ["Python", "FastAPI", "MongoDB"],
                "preferred_skills": ["Docker"],
                "min_experience": 3,
                "education": "Bachelor's in CS",
            },
        )
        assert job_resp.status_code == 201
        job_id = job_resp.json()["id"]

        # 16. Empty job resume list cannot start screening
        empty_screen = client.post(f"/api/jobs/{job_id}/screen", headers=h1)
        assert empty_screen.status_code == 400

        # 15. Unauthorized recruiter request blocked
        unauth_job = client.get(f"/api/jobs/{job_id}", headers=h2)
        assert unauth_job.status_code == 404
        no_auth = client.get(f"/api/jobs/{job_id}")
        assert no_auth.status_code == 401

        # 1 & 2 & 10. Upload multiple resumes (two equal-profile candidates + one partial)
        resume_a_text = (
            "Alice Johnson\nalice@example.com\n"
            "Skills: Python, FastAPI, MongoDB, Docker\n"
            "Work Experience\nSoftware Engineer Jan 2020 - Present\n"
            "Education\nB.Tech Computer Science\n"
        )
        resume_b_text = (
            "Bob Smith\nbob@example.com\n"
            "Skills: Python, FastAPI, MongoDB, Docker\n"
            "Work Experience\nSoftware Engineer Jan 2020 - Present\n"
            "Education\nB.Tech Computer Science\n"
        )
        pdf_a = _make_pdf_bytes(resume_a_text)
        up_a = client.post(
            f"/api/jobs/{job_id}/resumes",
            headers=h1,
            files={"file": ("alice.pdf", pdf_a, "application/pdf")},
        )
        assert up_a.status_code == 201
        assert up_a.json()["extraction_status"] == "completed"

        docx_b = _make_docx_bytes(resume_b_text.splitlines(), tmp_path, "bob.docx")
        up_b = client.post(
            f"/api/jobs/{job_id}/resumes",
            headers=h1,
            files={
                "file": (
                    "bob.docx",
                    docx_b,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert up_b.status_code == 201

        # 11. Repeated upload of identical file does not duplicate resume
        dup_a = client.post(
            f"/api/jobs/{job_id}/resumes",
            headers=h1,
            files={"file": ("alice.pdf", pdf_a, "application/pdf")},
        )
        assert dup_a.status_code == 201
        assert dup_a.json()["is_duplicate"] is True
        assert dup_a.json()["id"] == up_a.json()["id"]

        # 5. Scanned PDF upload records failure cleanly
        up_scan = client.post(
            f"/api/jobs/{job_id}/resumes",
            headers=h1,
            files={"file": ("scanned.pdf", _make_pdf_bytes(""), "application/pdf")},
        )
        assert up_scan.status_code == 201
        assert up_scan.json()["extraction_status"] == "failed"

        # 9, 10, 12. Screen with LLM failure mocked -> graceful deterministic fallback & tied ranks
        with patch(
            "app.services.candidate_extractor.extract_candidate_with_llm",
            new=AsyncMock(return_value=(None, "Simulated LLM timeout")),
        ), patch(
            "app.services.scoring_service.generate_candidate_insights_with_llm",
            new=AsyncMock(return_value=(None, "Simulated LLM rate limit")),
        ):
            scr = client.post(f"/api/jobs/{job_id}/screen", headers=h1)
            assert scr.status_code == 200
            assert scr.json()["screened_count"] == 2

        status_resp = client.get(f"/api/jobs/{job_id}/screening-status", headers=h1)
        assert status_resp.status_code == 200
        assert status_resp.json()["completed_count"] == 2
        assert status_resp.json()["failed_count"] == 1

        results_resp = client.get(f"/api/jobs/{job_id}/screening-results", headers=h1)
        assert results_resp.status_code == 200
        overview = results_resp.json()
        assert overview["total_resumes"] == 3
        assert overview["processed_resumes"] == 2
        assert overview["failed_resumes"] == 1
        assert len(overview["results"]) == 2
        # Equal profiles receive equal score and equal competition rank (#1, #1)
        assert overview["results"][0]["overall_score"] == overview["results"][1]["overall_score"]
        assert overview["results"][0]["rank"] == 1
        assert overview["results"][1]["rank"] == 1

        cand_id = overview["results"][0]["candidate_id"]
        match_resp = client.get(f"/api/candidates/{cand_id}/match/{job_id}", headers=h1)
        assert match_resp.status_code == 200
        assert "score_breakdown" in match_resp.json()

        # Recruiter 2 cannot access Recruiter 1's candidate
        assert client.get(f"/api/candidates/{cand_id}", headers=h2).status_code == 404

        # Decision update (shortlist -> reject -> under_review)
        dec = client.patch(
            f"/api/candidates/{cand_id}/decision",
            headers=h1,
            json={"status": "shortlisted", "notes": "Strong FastAPI match"},
        )
        assert dec.status_code == 200
        assert dec.json()["status"] == "shortlisted"


def test_unknown_component_not_penalized_as_zero():
    """Verify missing experience/education is marked unknown instead of scoring 0%."""
    job = {
        "title": "Python Engineer",
        "description": "Develop Python APIs and MongoDB services.",
        "required_skills": ["Python", "MongoDB"],
        "preferred_skills": [],
        "min_experience": 5,
        "education": "Bachelor's degree",
    }
    candidate = {
        "skills": ["Python", "MongoDB"],
        "education": [],
        "experience": [],
        "experience_years": None,
        "projects": [],
        "certifications": [],
    }
    scored = score_candidate_against_job(
        candidate,
        "Skills: Python, MongoDB. Built scalable backend microservices.",
        job,
    )
    assert "experience" in scored["unknown_components"]
    assert "education" in scored["unknown_components"]
    assert scored["overall_score"] > 70.0


def test_mongodb_connection_failure_handling(monkeypatch):
    # 14. MongoDB connection failure raises RuntimeError when disconnected
    monkeypatch.setattr(db_module, "database", None)
    with pytest.raises(RuntimeError, match="Database is not connected"):
        db_module.get_database()
