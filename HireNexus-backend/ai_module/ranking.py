"""Thin wrapper re-exporting candidate ranking service."""

from app.services.ranking_service import _sort_key as sort_key, recalculate_job_ranks

__all__ = [
    "recalculate_job_ranks",
    "sort_key",
]
