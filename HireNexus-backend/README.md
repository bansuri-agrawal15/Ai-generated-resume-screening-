# HireNexus Backend (FastAPI + MongoDB + Hybrid AI Screening)

## Overview
Backend API for **HireNexus**, providing JWT recruiter authentication, job requirement analysis, multi-page PDF/DOCX parsing (with scanned-PDF detection and optional OCR), LLM-powered + deterministic structured extraction, hybrid TF-IDF / Sentence Transformer matching, explainable 0–100 scoring, job-scoped ranking, and grounded candidate insights.

## Environment Variables (`.env`)
See `.env.example`:
- `MONGODB_URL` — MongoDB connection URI
- `DATABASE_NAME` — MongoDB database name (default: `ai_resume_screening`)
- `SECRET_KEY` — JWT signing secret
- `FRONTEND_ORIGIN` / `FRONTEND_ORIGINS` — Allowed CORS origins
- `LLM_API_KEY` — Backend-only Gemini API key (never exposed to frontend)
- `LLM_MODEL` — Model name (default: `gemini-4-hydrogen`)
- `ENABLE_SENTENCE_TRANSFORMERS` — Optional embedding model toggle (`false` by default; uses TF-IDF cosine similarity fallback when `false` or if the model cannot load)
- `SENTENCE_TRANSFORMER_MODEL` — HuggingFace Sentence Transformers model name (default: `all-MiniLM-L6-v2`)
- `ENABLE_SPACY_EXTRACTION` — Optional spaCy NLP supplementation toggle (`false` by default; if enabled, run `python -m spacy download en_core_web_sm`)
- `ENABLE_JD_EXTRACTION` — Optional JD extraction review suggestions toggle (`false` by default; never affects scoring until recruiter saves)
- `WEIGHT_REQUIRED_SKILLS`, `WEIGHT_PREFERRED_SKILLS`, `WEIGHT_EXPERIENCE`, `WEIGHT_EDUCATION`, `WEIGHT_SEMANTIC` — Configurable scoring weights (`0.50 / 0.15 / 0.20 / 0.05 / 0.10`)

### Enabling Sentence Transformers (Semantic Similarity)
1. Install dependencies from `requirements.txt` (`sentence-transformers>=3.0.0`).
2. Set `ENABLE_SENTENCE_TRANSFORMERS=true` (and optionally `SENTENCE_TRANSFORMER_MODEL=all-MiniLM-L6-v2`) in `.env`.
3. Restart the backend; on first screening it loads the embedding model and falls back to TF-IDF cosine similarity if the model is unavailable offline.

## Startup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Automated Tests
```bash
pytest -v
```
