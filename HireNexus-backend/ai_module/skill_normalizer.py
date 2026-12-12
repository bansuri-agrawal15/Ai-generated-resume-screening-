"""Thin wrapper re-exporting skill dictionary & normalization helpers."""

from app.services.screening_engine import (
    SKILL_ALIASES,
    SKILL_VOCAB,
    SOFT_SKILL_VOCAB,
    candidate_has_skill,
    find_skills,
    find_soft_skills,
    normalize_skill,
    normalize_skill_list,
)

__all__ = [
    "SKILL_ALIASES",
    "SKILL_VOCAB",
    "SOFT_SKILL_VOCAB",
    "candidate_has_skill",
    "find_skills",
    "find_soft_skills",
    "normalize_skill",
    "normalize_skill_list",
]
