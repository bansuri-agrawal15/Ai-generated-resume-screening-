"""Optional spaCy-based NLP supplementation for candidate resume extraction.

Design guarantees:
- Disabled by default (``settings.enable_spacy_extraction = False``) so baseline
  scores and ranks stay identical unless explicitly opted in.
- Purely additive: supplements missing fields and never overwrites regex or LLM
  extraction results.
- Preserves original source text snippets as evidence and leaves unknown or
  ambiguous fields blank instead of inventing candidate data.
- Gracefully falls back when spaCy or its language model is not installed.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from app.core.config import settings
from app.services.screening_engine import (
    _CERT_LINE_RE,
    _EDU_SAFE,
    _EDU_CASED,
    find_skills,
    normalize_skill_list,
)

logger = logging.getLogger(__name__)

_nlp_model = None
_nlp_load_attempted = False
_nlp_load_error: str | None = None

_DEGREE_OR_SCHOOL_RE = re.compile(
    r"\b(?:university|college|institute|school|academy|b\.?tech|m\.?tech|bachelor|master|ph\.?d|mba|b\.?sc|m\.?sc)\b",
    re.IGNORECASE,
)
_EXP_LINE_RE = re.compile(
    r"\b(?:engineer|developer|architect|analyst|manager|intern|consultant|scientist|lead|specialist|director)\b",
    re.IGNORECASE,
)
_DATE_OR_DURATION_RE = re.compile(
    r"\b(?:(?:19|20)\d{2}|present|current|years?|yrs?|months?)\b",
    re.IGNORECASE,
)


def reset_spacy_cache() -> None:
    """Reset cached spaCy model state (useful for unit tests)."""
    global _nlp_model, _nlp_load_attempted, _nlp_load_error
    _nlp_model = None
    _nlp_load_attempted = False
    _nlp_load_error = None


def _get_nlp(model_name: str | None = None):
    """Lazy-load spaCy model, returning None cleanly when unavailable."""
    global _nlp_model, _nlp_load_attempted, _nlp_load_error
    if _nlp_load_attempted:
        return _nlp_model
    _nlp_load_attempted = True
    target_model = (model_name or settings.spacy_model or "en_core_web_sm").strip()
    try:
        import spacy

        _nlp_model = spacy.load(target_model)
        _nlp_load_error = None
    except Exception as exc:
        logger.info("spaCy model '%s' unavailable (%s); skipping spaCy extraction.", target_model, type(exc).__name__)
        _nlp_model = None
        _nlp_load_error = f"spaCy model '{target_model}' unavailable ({type(exc).__name__}); using existing extraction."
    return _nlp_model


def _empty_spacy_result() -> dict[str, Any]:
    return {
        "name": None,
        "location": None,
        "skills": [],
        "education": [],
        "experience": [],
        "certifications": [],
        "evidence": {},
    }


def extract_with_spacy(
    text: str,
    job_skills: list[str] | None = None,
    nlp_override: Any = None,
) -> tuple[dict[str, Any], list[str]]:
    """Run spaCy NER/noun-chunk extraction to supplement candidate fields.

    Returns ``(extracted_dict, notes)``. Unknown fields remain ``None`` or ``[]``.
    """
    raw_text = (text or "").strip()
    if not raw_text:
        return _empty_spacy_result(), []

    nlp = nlp_override if nlp_override is not None else _get_nlp()
    if nlp is None:
        notes = [_nlp_load_error] if _nlp_load_error else ["spaCy model unavailable; using existing extraction."]
        return _empty_spacy_result(), notes

    doc = nlp(raw_text[:20000])
    evidence: dict[str, list[str]] = {}

    def _add_evidence(field: str, snippet: str) -> None:
        cleaned = re.sub(r"\s+", " ", snippet or "").strip()
        if not cleaned:
            return
        bucket = evidence.setdefault(field, [])
        if cleaned not in bucket and len(bucket) < 8:
            bucket.append(cleaned[:220])

    # Name & location from top entities (only when unambiguous)
    name: str | None = None
    location: str | None = None
    orgs: list[str] = []
    dates: list[str] = []

    for ent in getattr(doc, "ents", []):
        ent_text = re.sub(r"\s+", " ", getattr(ent, "text", "")).strip()
        label = getattr(ent, "label_", "")
        if not ent_text:
            continue
        if label == "PERSON" and name is None and 2 <= len(ent_text.split()) <= 4 and "@" not in ent_text:
            if not any(ch.isdigit() for ch in ent_text):
                name = ent_text
                _add_evidence("name", getattr(getattr(ent, "sent", None), "text", ent_text))
        elif label in {"GPE", "LOC"} and location is None and 2 <= len(ent_text) <= 60:
            location = ent_text
            _add_evidence("location", getattr(getattr(ent, "sent", None), "text", ent_text))
        elif label == "ORG":
            orgs.append(ent_text)
        elif label == "DATE":
            dates.append(ent_text)

    # Skills grounded via noun chunks / entity spans + shared skill dictionary
    candidate_chunks: list[str] = []
    for chunk in getattr(doc, "noun_chunks", []):
        chunk_txt = re.sub(r"\s+", " ", getattr(chunk, "text", "")).strip()
        if chunk_txt:
            candidate_chunks.append(chunk_txt)
    chunk_blob = "\n".join(candidate_chunks) if candidate_chunks else raw_text
    skills = normalize_skill_list(find_skills(chunk_blob, extra_skills=job_skills))
    if skills:
        for line in raw_text.splitlines():
            low = line.lower()
            if any(s.lower() in low for s in skills[:6]):
                _add_evidence("skills", line)

    # Line-level education, experience, and certifications assisted by spaCy ORG/DATE entities
    education: list[str] = []
    experience: list[str] = []
    certifications: list[str] = []
    seen_edu: set[str] = set()
    seen_exp: set[str] = set()
    seen_cert: set[str] = set()

    edu_patterns = [rx for _, rx in (_EDU_SAFE + _EDU_CASED)]
    for raw_line in raw_text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip(" •-–\t")
        if not line or len(line) > 200:
            continue
        low = line.lower()

        has_org = any(o.lower() in low for o in orgs)
        has_date = any(d.lower() in low for d in dates) or bool(_DATE_OR_DURATION_RE.search(line))

        if (_DEGREE_OR_SCHOOL_RE.search(line) or any(rx.search(line) for rx in edu_patterns)) and (
            has_org or any(rx.search(line) for rx in edu_patterns)
        ):
            if low not in seen_edu and len(education) < 8:
                seen_edu.add(low)
                education.append(line)
                _add_evidence("education", line)
            continue

        if _CERT_LINE_RE.search(line) and (has_org or "certified" in low or "certificate" in low):
            if low not in seen_cert and len(certifications) < 8:
                seen_cert.add(low)
                certifications.append(line)
                _add_evidence("certifications", line)
            continue

        if _EXP_LINE_RE.search(line) and (has_org or has_date):
            if low not in seen_exp and len(experience) < 10:
                seen_exp.add(low)
                experience.append(line)
                _add_evidence("experience", line)

    return (
        {
            "name": name,
            "location": location,
            "skills": skills,
            "education": education,
            "experience": experience,
            "certifications": certifications,
            "evidence": evidence,
        },
        [],
    )
