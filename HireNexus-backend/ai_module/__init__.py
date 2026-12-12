"""Thin wrapper package matching Requirement 5.7 module layout."""

import importlib

__all__ = [
    "extract_text",
    "resume_parser",
    "job_parser",
    "skill_normalizer",
    "semantic_matcher",
    "scoring",
    "ranking",
    "schemas",
]


def __getattr__(name: str):
    if name in __all__:
        return importlib.import_module(f"ai_module.{name}")
    raise AttributeError(f"module 'ai_module' has no attribute {name!r}")
