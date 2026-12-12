"""Thin wrapper re-exporting scoring, grounded insights, and recommendation bands."""

from app.services.recommendation_bands import (
    classify_recommendation_band,
    get_recommendation_bands,
    get_recommendation_thresholds,
)
from app.services.scoring_service import (
    build_deterministic_insights,
    generate_grounded_insights,
    score_candidate_against_job,
)

__all__ = [
    "build_deterministic_insights",
    "classify_recommendation_band",
    "generate_grounded_insights",
    "get_recommendation_bands",
    "get_recommendation_thresholds",
    "score_candidate_against_job",
]
