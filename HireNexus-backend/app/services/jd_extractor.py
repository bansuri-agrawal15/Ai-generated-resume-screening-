"""Free-text Job Description (JD) extraction and recruiter-override suggestion builder.

Design guarantees (Requirements 5.3 & review safety):
- Runs deterministically in pure Python without requiring an LLM key or model.
- Normalizes extracted skills with ``normalize_skill_list()`` (shared dictionary).
- Extracts required skills, preferred skills, minimum experience, education, and
  responsibilities from unstructured JD text.
- Never overwrites recruiter-entered fields and never modifies scoring directly;
  extracted values are returned as review suggestions until the recruiter saves them.
"""

from __future__ import annotations

import re
from typing import Any

from app.services.screening_engine import (
    _EDU_CASED,
    _EDU_SAFE,
    find_skills,
    normalize_skill_list,
    _canonical,
)

_JD_SECTION_HEADERS = {
    "required": re.compile(
        r"^(?:required(?:\s+skills|\s+qualifications)?|must[\s\-]+have|minimum\s+qualifications|"
        r"basic\s+qualifications|requirements|what\s+you\s+bring)\s*:?$",
        re.IGNORECASE,
    ),
    "preferred": re.compile(
        r"^(?:preferred(?:\s+skills|\s+qualifications)?|nice[\s\-]+to[\s\-]+have|"
        r"bonus(?:\s+skills)?|good\s+to\s+have|plus)\s*:?$",
        re.IGNORECASE,
    ),
    "responsibilities": re.compile(
        r"^(?:responsibilities|key\s+responsibilities|role\s+responsibilities|"
        r"what\s+you(?:'ll|\s+will)\s+do|duties|day\s+to\s+day|your\s+impact)\s*:?$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education(?:\s+requirements?)?|academic\s+qualifications?)\s*:?$",
        re.IGNORECASE,
    ),
}

_INLINE_PREFERRED_RE = re.compile(
    r"(?:preferred(?:\s+skills|\s+qualifications)?|nice[\s\-]+to[\s\-]+have|bonus(?:\s+skills)?|plus)\s*[:\-]\s*(.+)",
    re.IGNORECASE,
)
_INLINE_REQUIRED_RE = re.compile(
    r"(?:required(?:\s+skills|\s+qualifications)?|must[\s\-]+have|requirements?)\s*[:\-]\s*(.+)",
    re.IGNORECASE,
)

_JD_EXP_PATTERNS = [
    re.compile(
        r"(?:minimum|min\.?|at\s+least)\s+(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(\d{1,2}(?:\.\d)?)\s*(?:\+|to|\-|–)?\s*(?:\d{1,2}(?:\.\d)?)?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:[A-Za-z/&\-]+\s+){0,4}experience",
        re.IGNORECASE,
    ),
    re.compile(
        r"experience\s*[:\-]?\s*(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)",
        re.IGNORECASE,
    ),
]

_RESP_VERB_RE = re.compile(
    r"^(?:design|build|develop|architect|lead|maintain|collaborate|implement|own|"
    r"deploy|optimize|mentor|manage|create|drive|deliver|write|review|scale)\b",
    re.IGNORECASE,
)


def _split_jd_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"_general": []}
    current = "_general"
    for raw in (text or "").splitlines():
        cleaned = re.sub(r"\s+", " ", raw).strip()
        if not cleaned:
            continue
        header_candidate = cleaned.strip("•-*– \t")
        matched = None
        if len(header_candidate) <= 55:
            for name, rx in _JD_SECTION_HEADERS.items():
                if rx.match(header_candidate):
                    matched = name
                    break
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(cleaned)
    return sections


def _extract_jd_experience(text: str) -> float | None:
    years: float | None = None
    for rx in _JD_EXP_PATTERNS:
        for match in rx.finditer(text or ""):
            try:
                val = float(match.group(1))
            except (TypeError, ValueError):
                continue
            if 0 < val <= 40:
                years = val if years is None else max(years, val)
    return round(years, 1) if years is not None else None


def _extract_jd_education(text: str, sections: dict[str, list[str]]) -> str:
    edu_patterns = [rx for _, rx in (_EDU_SAFE + _EDU_CASED)]
    candidates: list[str] = []
    for line in sections.get("education", []):
        cleaned = line.strip(" •-*–\t")
        if cleaned:
            candidates.append(cleaned)
    for raw in (text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip(" •-*–\t")
        if not line or len(line) > 160:
            continue
        if any(rx.search(line) for rx in edu_patterns):
            candidates.append(line)
    if not candidates:
        return ""
    # Prefer concise degree phrases
    for c in candidates:
        if len(c) <= 120:
            return c
    return candidates[0][:120]


def _extract_jd_responsibilities(text: str, sections: dict[str, list[str]]) -> list[str]:
    items: list[str] = []
    seen: set[str] = set()

    for raw in sections.get("responsibilities", []):
        line = re.sub(r"\s+", " ", raw).strip(" •-*–\t")
        if 12 <= len(line) <= 220 and line.lower() not in seen:
            seen.add(line.lower())
            items.append(line)
        if len(items) >= 10:
            return items

    for raw in (text or "").splitlines():
        stripped = raw.strip()
        is_bullet = stripped.startswith(("-", "*", "•", "–"))
        line = re.sub(r"\s+", " ", stripped).strip(" •-*–\t")
        if not line or len(line) < 15 or len(line) > 220:
            continue
        if (is_bullet and _RESP_VERB_RE.search(line)) or _RESP_VERB_RE.search(line):
            if line.lower() not in seen:
                seen.add(line.lower())
                items.append(line)
        if len(items) >= 8:
            break
    return items


def extract_job_requirements_from_text(
    description: str,
    title: str = "",
) -> dict[str, Any]:
    """Extract normalized skills, min experience, education, and responsibilities from JD prose."""
    desc = (description or "").strip()
    full_text = f"{(title or '').strip()}\n{desc}".strip()
    if not full_text:
        return {
            "required_skills": [],
            "preferred_skills": [],
            "min_experience": None,
            "education": "",
            "responsibilities": [],
            "extraction_source": "deterministic_jd_parser",
        }

    sections = _split_jd_sections(desc)

    req_chunks: list[str] = list(sections.get("required", []))
    pref_chunks: list[str] = list(sections.get("preferred", []))
    for line in desc.splitlines():
        if m_pref := _INLINE_PREFERRED_RE.search(line):
            pref_chunks.append(m_pref.group(1))
        if m_req := _INLINE_REQUIRED_RE.search(line):
            req_chunks.append(m_req.group(1))

    pref_skills = normalize_skill_list(find_skills("\n".join(pref_chunks))) if pref_chunks else []
    pref_canon = {_canonical(s) for s in pref_skills}

    if req_chunks:
        req_skills_raw = find_skills("\n".join(req_chunks))
    else:
        # Without an explicit Required section, gather skills outside Preferred lines
        non_pref_lines = [
            ln for ln in full_text.splitlines() if not _INLINE_PREFERRED_RE.search(ln)
        ]
        req_skills_raw = find_skills("\n".join(non_pref_lines))

    required_skills = [
        s for s in normalize_skill_list(req_skills_raw) if _canonical(s) not in pref_canon
    ]
    req_canon = {_canonical(s) for s in required_skills}
    preferred_skills = [s for s in pref_skills if _canonical(s) not in req_canon]

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "min_experience": _extract_jd_experience(full_text),
        "education": _extract_jd_education(desc, sections),
        "responsibilities": _extract_jd_responsibilities(desc, sections),
        "extraction_source": "deterministic_jd_parser",
    }


def build_jd_suggestions(job: dict[str, Any]) -> dict[str, Any]:
    """Build non-destructive JD extraction suggestions with recruiter priority metadata.

    Recruiter-entered values always take priority and are never overwritten.
    Extracted fields are returned separately for recruiter review.
    """
    if not isinstance(job, dict):
        return {
            "suggested_required_skills": [],
            "suggested_preferred_skills": [],
            "suggested_min_experience": None,
            "suggested_education": "",
            "responsibilities": [],
            "extracted_fields": [],
            "recruiter_override_fields": [],
            "extraction_source": "deterministic_jd_parser",
            "requires_recruiter_save": True,
        }

    extracted = extract_job_requirements_from_text(
        str(job.get("description") or ""),
        title=str(job.get("title") or ""),
    )

    recruiter_req = normalize_skill_list(job.get("required_skills") or [])
    recruiter_pref = normalize_skill_list(job.get("preferred_skills") or [])
    try:
        recruiter_exp = float(job.get("min_experience") or 0.0)
    except (TypeError, ValueError):
        recruiter_exp = 0.0
    recruiter_edu = str(job.get("education") or "").strip()

    recruiter_req_canon = {_canonical(s) for s in recruiter_req}
    recruiter_pref_canon = {_canonical(s) for s in recruiter_pref}
    recruiter_all_canon = recruiter_req_canon | recruiter_pref_canon

    suggested_req = [
        s for s in extracted["required_skills"] if _canonical(s) not in recruiter_all_canon
    ]
    suggested_pref = [
        s for s in extracted["preferred_skills"] if _canonical(s) not in recruiter_all_canon
    ]
    suggested_exp = (
        extracted["min_experience"]
        if recruiter_exp <= 0 and extracted["min_experience"] is not None
        else None
    )
    suggested_edu = extracted["education"] if not recruiter_edu and extracted["education"] else ""

    extracted_fields: list[str] = []
    if suggested_req:
        extracted_fields.append("required_skills")
    if suggested_pref:
        extracted_fields.append("preferred_skills")
    if suggested_exp is not None:
        extracted_fields.append("min_experience")
    if suggested_edu:
        extracted_fields.append("education")
    if extracted["responsibilities"]:
        extracted_fields.append("responsibilities")

    recruiter_override_fields: list[str] = []
    if recruiter_req:
        recruiter_override_fields.append("required_skills")
    if recruiter_pref:
        recruiter_override_fields.append("preferred_skills")
    if recruiter_exp > 0:
        recruiter_override_fields.append("min_experience")
    if recruiter_edu:
        recruiter_override_fields.append("education")

    return {
        "suggested_required_skills": suggested_req,
        "suggested_preferred_skills": suggested_pref,
        "suggested_min_experience": suggested_exp,
        "suggested_education": suggested_edu,
        "responsibilities": extracted["responsibilities"],
        "extracted_fields": extracted_fields,
        "recruiter_override_fields": recruiter_override_fields,
        "extraction_source": extracted["extraction_source"],
        "requires_recruiter_save": True,
    }
