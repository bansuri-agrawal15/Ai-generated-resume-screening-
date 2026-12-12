"""Thin wrapper re-exporting semantic similarity matchers (Sentence Transformers & TF-IDF)."""

from app.services.scoring_service import (
    _compute_embedding_similarity as compute_embedding_similarity,
    _compute_tfidf_similarity as compute_tfidf_similarity,
)
from app.services.screening_engine import build_relevant_resume_text

__all__ = [
    "build_relevant_resume_text",
    "compute_embedding_similarity",
    "compute_tfidf_similarity",
]
