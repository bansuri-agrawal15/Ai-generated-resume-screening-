"""Verify ai_module/ thin wrappers expose existing services cleanly."""

from __future__ import annotations

import os

os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("DATABASE_NAME", "hirenexus_test")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-32-chars-minimum")

from ai_module import (
    extract_text,
    job_parser,
    ranking,
    resume_parser,
    schemas,
    scoring,
    semantic_matcher,
    skill_normalizer,
)
from app.services import (
    candidate_extractor,
    jd_extractor,
    job_analyzer,
    ranking_service,
    recommendation_bands,
    resume_parser as app_resume_parser,
    scoring_service,
    screening_engine,
)


def test_ai_module_wrappers_point_to_underlying_services():
    assert extract_text.parse_resume_document is app_resume_parser.parse_resume_document
    assert resume_parser.extract_structured_candidate is candidate_extractor.extract_structured_candidate
    assert job_parser.analyze_job_requirements is job_analyzer.analyze_job_requirements
    assert job_parser.extract_job_requirements_from_text is jd_extractor.extract_job_requirements_from_text
    assert skill_normalizer.normalize_skill_list is screening_engine.normalize_skill_list
    assert semantic_matcher.compute_tfidf_similarity is scoring_service._compute_tfidf_similarity
    assert scoring.score_candidate_against_job is scoring_service.score_candidate_against_job
    assert scoring.classify_recommendation_band is recommendation_bands.classify_recommendation_band
    assert ranking.recalculate_job_ranks is ranking_service.recalculate_job_ranks
    assert schemas.ExtractedCandidateSchema is candidate_extractor.ExtractedCandidateSchema
