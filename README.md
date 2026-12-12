# HireNexus — AI-Powered Resume Screening & Job Matching Platform

HireNexus combines a **React + Vite** recruiter workspace (`HireNexus-frontend`) with an async **FastAPI + MongoDB** screening backend (`HireNexus-backend`), hybrid NLP/semantic matching (`scikit-learn` TF-IDF + optional `sentence-transformers`), and backend-only **LLM** structured extraction and grounded candidate insights.

---

## Architecture Overview

- **`HireNexus-frontend/`**: React 19, Vite, Tailwind CSS v4, React Router, Recharts, Axios (`src/services/api.js`).
- **`HireNexus-backend/`**:
  - `app/main.py` — FastAPI app, CORS, MongoDB lifespan & index initialization.
  - `app/core/config.py` — Pydantic Settings (MongoDB, JWT, CORS, LLM API, configurable scoring weights).
  - `app/services/resume_parser.py` — Multi-page PDF (`pymupdf`) & DOCX (`python-docx`) text extraction, SHA-256 duplicate hashing, scanned-PDF detection, and optional OCR (`pytesseract`).
  - `app/services/llm_service.py` — Backend-only Gemini REST integration with prompt-injection delimiting (`<UNTRUSTED_DATA>`), timeout & rate-limit retries, and strict Pydantic response validation.
  - `app/services/candidate_extractor.py` — Hybrid LLM + deterministic extraction for contact details, location, technical/soft skills, education, qualifications, work experience, internships, projects, and certifications.
  - `app/services/job_analyzer.py` — Skill normalization and pre-screening validation of job criteria.
  - `app/services/scoring_service.py` — Centralized explainable 0–100 scoring (`50%` required skills, `15%` preferred skills, `20%` experience, `5%` education, `10%` semantic TF-IDF / Sentence Transformer relevance), unknown-component weight handling, and grounded recommendations.
  - `app/services/ranking_service.py` — Job-scoped ranking with consistent competition tie handling.

---

## Environment Variables (`HireNexus-backend/.env`)

```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=ai_resume_screening
SECRET_KEY=replace-with-a-long-random-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
FRONTEND_ORIGIN=http://localhost:3000
FRONTEND_ORIGINS=http://localhost:3000,http://localhost:5173
LLM_API_KEY=
LLM_MODEL=gemini-4-hydrogen
ENABLE_SENTENCE_TRANSFORMERS=false
WEIGHT_REQUIRED_SKILLS=0.50
WEIGHT_PREFERRED_SKILLS=0.15
WEIGHT_EXPERIENCE=0.20
WEIGHT_EDUCATION=0.05
WEIGHT_SEMANTIC=0.10
```

Frontend (`HireNexus-frontend/.env.local`):
```env
VITE_API_BASE_URL=http://localhost:8000/api
```

---

## Setup & Running Locally

### 1. Backend (FastAPI + MongoDB)
```bash
cd HireNexus-backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # set SECRET_KEY, MONGODB_URL, and optional LLM_API_KEY
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```bash
npm install
npm run dev                    # serves HireNexus-frontend on http://localhost:3000
```

---

## Key API Endpoints (`/api`)

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{job_id}`, `PUT /api/jobs/{job_id}`, `DELETE /api/jobs/{job_id}`
- `POST /api/jobs/{job_id}/resumes`, `GET /api/jobs/{job_id}/resumes`
- `POST /api/jobs/{job_id}/screen?async_mode=true` — Queue & run hybrid screening
- `GET /api/jobs/{job_id}/screening-status` — Live per-resume `queued/processing/completed/failed` status
- `GET /api/jobs/{job_id}/screening-results` & `GET /api/jobs/{job_id}/results` — Overview + ranked candidates
- `GET /api/candidates`, `GET /api/candidates/{candidate_id}`, `GET /api/candidates/{candidate_id}/match/{job_id}`
- `PATCH /api/candidates/{candidate_id}/decision` — Update `shortlisted` / `rejected` / `under_review` & notes

---

## Explainable Scoring Methodology

Default weights:
- **Required Skills Match:** 50%
- **Preferred Skills Match:** 15%
- **Experience Relevance:** 20%
- **Education Compatibility:** 5%
- **Semantic Resume-Job Relevance:** 10% (`scikit-learn` TF-IDF cosine, optionally blended with `sentence-transformers`)

If a resume omits experience dates or education credentials, those components are marked `unknown` rather than scored as `0`, and active weights are re-normalized across evaluated components while flagging the gap for recruiter verification.

---

## Running Tests

```bash
cd HireNexus-backend
pytest -v
```

---

## Known Limitations
- OCR for scanned PDFs requires the system `tesseract` binary installed alongside `pytesseract` + `Pillow`; without it, scanned PDFs are reported with an extraction limitation message.
- Enabling `ENABLE_SENTENCE_TRANSFORMERS=true` downloads embedding weights on first startup; by default `scikit-learn` TF-IDF runs with zero model download overhead.
- If `LLM_API_KEY` is unset or rate-limited, HireNexus automatically falls back to deterministic grounded extraction and insights.
