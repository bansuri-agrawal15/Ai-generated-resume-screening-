"""Centralized hybrid matching, explainable scoring, and grounded insights service."""

from __future__ import annotations

import logging
import re
from typing import Any

from app.core.config import settings
from app.services.job_analyzer import AnalyzedJobRequirements, analyze_job_requirements
from app.services.llm_service import generate_candidate_insights_with_llm
from app.services.screening_engine import (
    _cosine,
    _education_level,
    _term_vector,
    build_relevant_resume_text,
    candidate_has_skill,
)

logger = logging.getLogger(__name__)

_sentence_model = None
_sentence_model_attempted = False


def _compute_tfidf_similarity(job_doc: str, resume_doc: str) -> tuple[float, str]:
    """Compute TF-IDF cosine similarity via scikit-learn with pure-Python fallback."""
    if not (job_doc or "").strip() or not (resume_doc or "").strip():
        return 0.0, "empty_text"
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vec = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=4000,
        )
        matrix = vec.fit_transform([job_doc, resume_doc])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, sim)), "sklearn_tfidf"
    except Exception:
        sim = _cosine(_term_vector(job_doc), _term_vector(resume_doc))
        return max(0.0, min(1.0, sim)), "python_tf_cosine"


def _compute_embedding_similarity(job_doc: str, resume_doc: str) -> float | None:
    """Optional Sentence Transformers semantic similarity when enabled and available."""
    global _sentence_model, _sentence_model_attempted
    if not settings.enable_sentence_transformers:
        return None
    if not _sentence_model_attempted:
        _sentence_model_attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            _sentence_model = SentenceTransformer(settings.sentence_transformer_model)
        except Exception as exc:
            logger.info("SentenceTransformer unavailable (%s); using TF-IDF.", type(exc).__name__)
            _sentence_model = None
    if _sentence_model is None:
        return None
    try:
        from sklearn.metrics.pairwise import cosine_similarity

        embs = _sentence_model.encode([job_doc[:4000], resume_doc[:4000]], normalize_embeddings=True)
        sim = float(cosine_similarity([embs[0]], [embs[1]])[0][0])
        return max(0.0, min(1.0, sim))
    except Exception:
        return None


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def _detect_needs_evidence(candidate: dict, matched_skills: list[str]) -> list[str]:
    """Skills listed on the resume without explicit supporting project/experience text."""
    evidence_blob = " ".join(
        [
            *(candidate.get("experience") or []),
            *(candidate.get("internships") or []),
            *[
                f"{p.get('name', '')} {p.get('summary', '')} {' '.join(p.get('tech', []))}"
                for p in (candidate.get("projects") or [])
                if isinstance(p, dict)
            ],
        ]
    ).lower()
    if not evidence_blob.strip():
        return matched_skills[:5]
    return [s for s in matched_skills if s.lower() not in evidence_blob][:6]


def score_candidate_against_job(
    candidate: dict,
    resume_text: str,
    job: dict | AnalyzedJobRequirements,
) -> dict[str, Any]:
    """Centralized hybrid matching + explainable scoring formula (0-100).

    Methodology:
    - Configured weights default to: required_skills=50%, preferred_skills=15%,
      experience=20%, education=5%, semantic=10% (normalized safely).
    - Components where the job has no requirement are marked 'not_required' and excluded
      from the active denominator so missing criteria neither inflate nor penalize.
    - Components where the job requires a qualification (e.g. experience/education)
      but the resume did not yield detectable data are marked 'unknown' rather than
      assuming the candidate lacks the qualification; their weight is redistributed
      across evaluated components and explicitly flagged for recruiter verification.
    """
    analyzed = job if isinstance(job, AnalyzedJobRequirements) else analyze_job_requirements(job)
    weights = settings.scoring_weights
    cand_skills = candidate.get("skills") or []

    # 1. Required & Preferred skill matching
    req_hits = [s for s in analyzed.mandatory_skills if candidate_has_skill(cand_skills, resume_text, s)]
    req_missing = [s for s in analyzed.mandatory_skills if s not in req_hits]
    pref_hits = [s for s in analyzed.preferred_skills if candidate_has_skill(cand_skills, resume_text, s)]
    pref_missing = [s for s in analyzed.preferred_skills if s not in pref_hits]

    components: dict[str, dict[str, Any]] = {}

    if analyzed.mandatory_skills:
        req_score = _clamp(100.0 * len(req_hits) / len(analyzed.mandatory_skills))
        components["required_skills"] = {
            "score": round(req_score, 1),
            "configured_weight": round(weights["required_skills"], 4),
            "status": "evaluated",
            "detail": f"Matched {len(req_hits)} of {len(analyzed.mandatory_skills)} required skills.",
        }
    else:
        components["required_skills"] = {
            "score": None,
            "configured_weight": round(weights["required_skills"], 4),
            "status": "not_required",
            "detail": "No mandatory skills specified in job posting.",
        }

    if analyzed.preferred_skills:
        pref_score = _clamp(100.0 * len(pref_hits) / len(analyzed.preferred_skills))
        components["preferred_skills"] = {
            "score": round(pref_score, 1),
            "configured_weight": round(weights["preferred_skills"], 4),
            "status": "evaluated",
            "detail": f"Matched {len(pref_hits)} of {len(analyzed.preferred_skills)} preferred skills.",
        }
    else:
        components["preferred_skills"] = {
            "score": None,
            "configured_weight": round(weights["preferred_skills"], 4),
            "status": "not_required",
            "detail": "No preferred skills specified in job posting.",
        }

    # Combined skill score for legacy fields
    if analyzed.mandatory_skills and analyzed.preferred_skills:
        combined_skill_score = _clamp(
            (weights["required_skills"] * (components["required_skills"]["score"] or 0.0)
             + weights["preferred_skills"] * (components["preferred_skills"]["score"] or 0.0))
            / max(weights["required_skills"] + weights["preferred_skills"], 1e-9)
        )
    elif analyzed.mandatory_skills:
        combined_skill_score = float(components["required_skills"]["score"] or 0.0)
    elif analyzed.preferred_skills:
        combined_skill_score = float(components["preferred_skills"]["score"] or 0.0)
    else:
        combined_skill_score = 0.0

    # 2. Experience relevance (never silently penalize unknown as 0)
    min_exp = analyzed.min_experience
    years = candidate.get("experience_years")
    if min_exp <= 0:
        components["experience"] = {
            "score": None,
            "configured_weight": round(weights["experience"], 4),
            "status": "not_required",
            "detail": "No minimum years of experience specified.",
        }
        exp_score_display = 100.0
    elif years is None:
        components["experience"] = {
            "score": None,
            "configured_weight": round(weights["experience"], 4),
            "status": "unknown",
            "detail": f"Years of experience could not be extracted (role asks for {min_exp:g}+ yrs); requires verification.",
        }
        exp_score_display = 0.0
    else:
        exp_val = _clamp(100.0 * min(float(years) / min_exp, 1.0))
        components["experience"] = {
            "score": round(exp_val, 1),
            "configured_weight": round(weights["experience"], 4),
            "status": "evaluated",
            "detail": f"Detected ~{years:g} yrs experience vs {min_exp:g} yrs required.",
        }
        exp_score_display = round(exp_val, 1)

    # 3. Education compatibility
    req_edu_level = _education_level(analyzed.education_requirement)
    edu_lines = candidate.get("education") or []
    cand_edu_level = max([_education_level(line) for line in edu_lines] or [0])

    if req_edu_level == 0 and not analyzed.education_requirement:
        components["education"] = {
            "score": None,
            "configured_weight": round(weights["education"], 4),
            "status": "not_required",
            "detail": "No formal education requirement specified.",
        }
        edu_score_display = 100.0
    elif req_edu_level == 0 and analyzed.education_requirement:
        # Free-text education requirement without standard degree keyword
        if edu_lines:
            overlap = _compute_tfidf_similarity(analyzed.education_requirement, " ".join(edu_lines))[0]
            edu_val = _clamp(max(50.0, overlap * 200.0))
            components["education"] = {
                "score": round(edu_val, 1),
                "configured_weight": round(weights["education"], 4),
                "status": "evaluated",
                "detail": "Education history detected; verify alignment with role requirement.",
            }
            edu_score_display = round(edu_val, 1)
        else:
            components["education"] = {
                "score": None,
                "configured_weight": round(weights["education"], 4),
                "status": "unknown",
                "detail": "Education details were not detected on resume; requires verification.",
            }
            edu_score_display = 0.0
    elif cand_edu_level == 0:
        components["education"] = {
            "score": None,
            "configured_weight": round(weights["education"], 4),
            "status": "unknown",
            "detail": "Education credentials could not be verified from resume text.",
        }
        edu_score_display = 0.0
    else:
        edu_val = _clamp(100.0 * min(cand_edu_level / req_edu_level, 1.0))
        components["education"] = {
            "score": round(edu_val, 1),
            "configured_weight": round(weights["education"], 4),
            "status": "evaluated",
            "detail": "Candidate education meets or approaches stated degree level.",
        }
        edu_score_display = round(edu_val, 1)

    # 4. Semantic relevance (focused resume sections vs job text)
    job_doc = " ".join(
        [
            analyzed.title,
            analyzed.description,
            " ".join(analyzed.mandatory_skills),
            " ".join(analyzed.preferred_skills),
        ]
    )
    focused_resume = build_relevant_resume_text(candidate, resume_text)
    tfidf_sim, semantic_method = _compute_tfidf_similarity(job_doc, focused_resume)
    emb_sim = _compute_embedding_similarity(job_doc, focused_resume)
    if emb_sim is not None:
        blended_sim = 0.45 * tfidf_sim + 0.55 * emb_sim
        semantic_method = "tfidf+sentence_transformers"
    else:
        blended_sim = tfidf_sim

    # Calibrate cosine similarity (0.35+ TF-IDF or 0.70+ embedding maps smoothly to 100)
    scale = 150.0 if emb_sim is not None else 285.0
    semantic_score = round(_clamp(blended_sim * scale), 1)
    components["semantic"] = {
        "score": semantic_score,
        "configured_weight": round(weights["semantic"], 4),
        "status": "evaluated",
        "detail": f"Semantic content similarity via {semantic_method} ({blended_sim:.2f} cosine).",
    }

    # Combine evaluated components without dividing by zero
    evaluated_items = [
        (key, comp)
        for key, comp in components.items()
        if comp["status"] == "evaluated" and comp["score"] is not None
    ]
    unknown_components = [
        key for key, comp in components.items() if comp["status"] == "unknown"
    ]
    active_weight_sum = sum(weights[key] for key, _ in evaluated_items)

    if active_weight_sum > 0:
        overall = sum(
            (weights[key] / active_weight_sum) * float(comp["score"])
            for key, comp in evaluated_items
        )
        for key, comp in components.items():
            if comp["status"] == "evaluated":
                comp["effective_weight"] = round(weights[key] / active_weight_sum, 4)
            else:
                comp["effective_weight"] = 0.0
    else:
        overall = 0.0
        for comp in components.values():
            comp["effective_weight"] = 0.0

    overall = round(_clamp(overall), 1)
    matched = req_hits + pref_hits
    missing = req_missing + pref_missing

    explanation_parts = []
    if analyzed.mandatory_skills:
        explanation_parts.append(
            f"Matches {len(req_hits)}/{len(analyzed.mandatory_skills)} required skills."
        )
    if analyzed.preferred_skills:
        explanation_parts.append(
            f"Matches {len(pref_hits)}/{len(analyzed.preferred_skills)} preferred skills."
        )
    if years is not None:
        explanation_parts.append(
            f"Detected ~{years:g} yrs experience"
            + (f" (role requires {min_exp:g}+ yrs)." if min_exp > 0 else ".")
        )
    elif min_exp > 0:
        explanation_parts.append(
            f"Experience duration is unknown from resume (role asks for {min_exp:g}+ yrs)."
        )
    if unknown_components:
        explanation_parts.append(
            "Unknown components (" + ", ".join(unknown_components) + ") were excluded from penalties and require verification."
        )

    score_breakdown = {
        "weights": weights,
        "components": components,
        "unknown_components": unknown_components,
        "semantic_method": semantic_method,
        "unknown_weight_policy": (
            "Components marked 'unknown' or 'not_required' are excluded from active weight denominator "
            "so unavailable resume fields are not penalized as missing qualifications."
        ),
        "decision_support_note": (
            "Match score is a quantitative decision-support signal derived from resume text and job criteria, "
            "not an absolute measure of candidate quality."
        ),
    }

    return {
        "skill_score": round(combined_skill_score, 1),
        "required_skill_score": components["required_skills"]["score"],
        "preferred_skill_score": components["preferred_skills"]["score"],
        "experience_score": round(exp_score_display, 1),
        "education_score": round(edu_score_display, 1),
        "semantic_score": semantic_score,
        "overall_score": overall,
        "match_score": overall,
        "matched_skills": matched,
        "missing_skills": missing,
        "matched_required_skills": req_hits,
        "missing_required_skills": req_missing,
        "matched_preferred_skills": pref_hits,
        "missing_preferred_skills": pref_missing,
        "unknown_components": unknown_components,
        "score_breakdown": score_breakdown,
        "explanation": " ".join(explanation_parts) or "Evaluated against job criteria.",
    }


def build_deterministic_insights(
    candidate: dict,
    job: dict | AnalyzedJobRequirements,
    match_data: dict,
) -> dict[str, Any]:
    """Strictly grounded fallback insights when LLM API is unavailable or fails."""
    analyzed = job if isinstance(job, AnalyzedJobRequirements) else analyze_job_requirements(job)
    matched_req = match_data.get("matched_required_skills", [])
    missing_req = match_data.get("missing_required_skills", [])
    matched_pref = match_data.get("matched_preferred_skills", [])
    missing_pref = match_data.get("missing_preferred_skills", [])
    matched_all = match_data.get("matched_skills", [])

    projects = [
        f"{p.get('name', '')}: {p.get('summary', '')}".strip(": ")
        for p in (candidate.get("projects") or [])
        if isinstance(p, dict) and p.get("name")
    ][:4]
    exp_evidence = (candidate.get("experience") or [])[:4]
    certs = (candidate.get("certifications") or [])[:4]
    needs_evidence = _detect_needs_evidence(candidate, matched_all)

    tech_to_learn = missing_req[:5] + [s for s in missing_pref[:3] if s not in missing_req]
    project_ideas = [
        f"Build a focused project demonstrating {skill} integrated with {', '.join(matched_req[:2]) or analyzed.title}."
        for skill in tech_to_learn[:3]
    ]
    concepts = [
        f"Core architecture, testing, and production trade-offs for {skill}"
        for skill in tech_to_learn[:3]
    ]
    resume_improvements = []
    if needs_evidence:
        resume_improvements.append(
            f"Add concrete project or work bullet points showing measurable results for: {', '.join(needs_evidence[:4])}."
        )
    if candidate.get("experience_years") is None and analyzed.min_experience > 0:
        resume_improvements.append(
            "Include clear month/year date ranges on work roles so total experience duration can be verified."
        )
    if not projects:
        resume_improvements.append(
            "Add a dedicated Projects section detailing tech stack, architecture, and outcomes."
        )

    areas_to_verify = []
    for comp in match_data.get("unknown_components", []):
        areas_to_verify.append(f"Verify {comp} directly (could not be confirmed from resume text).")
    if needs_evidence:
        areas_to_verify.append(f"Probe hands-on depth for: {', '.join(needs_evidence[:4])}.")

    profile_summary = (
        f"{candidate.get('name') or 'Candidate'} matched {len(matched_req)}/{len(analyzed.mandatory_skills)} "
        f"required skills for {analyzed.title} (overall alignment {match_data.get('overall_score', 0)}%)."
    )

    return {
        "strengths": {
            "technical_skills": matched_req + matched_pref,
            "projects": projects,
            "experience": exp_evidence,
            "certifications": certs,
        },
        "skill_gaps": {
            "missing_required": missing_req,
            "missing_preferred": missing_pref,
            "needs_evidence": needs_evidence,
        },
        "recommendations": {
            "technologies_to_learn": tech_to_learn,
            "project_ideas": project_ideas,
            "concepts_to_study": concepts,
            "resume_improvements": resume_improvements,
        },
        "recruiter_summary": {
            "candidate_profile": profile_summary,
            "job_strengths": [
                *(
                    [f"Verified required skills: {', '.join(matched_req)}"]
                    if matched_req
                    else []
                ),
                *(
                    [f"Relevant project evidence: {projects[0]}"]
                    if projects
                    else []
                ),
                *(
                    [f"Relevant work history: {exp_evidence[0]}"]
                    if exp_evidence
                    else []
                ),
            ],
            "missing_requirements": [
                *(
                    [f"Missing required skills: {', '.join(missing_req)}"]
                    if missing_req
                    else []
                ),
                *(
                    [f"Missing preferred skills: {', '.join(missing_pref)}"]
                    if missing_pref
                    else []
                ),
            ],
            "resume_evidence": (exp_evidence[:2] + projects[:2] + certs[:1]),
            "areas_to_verify": areas_to_verify,
        },
        "insights_source": "deterministic_fallback",
        "insights_notice": None,
    }


async def generate_grounded_insights(
    candidate: dict,
    job: dict | AnalyzedJobRequirements,
    match_data: dict,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Generate structured candidate insights using LLM API with deterministic fallback."""
    fallback = build_deterministic_insights(candidate, job, match_data)
    if not use_llm:
        return fallback

    analyzed = job if isinstance(job, AnalyzedJobRequirements) else analyze_job_requirements(job)
    job_dict = {
        "title": analyzed.title,
        "description": analyzed.description,
        "required_skills": analyzed.mandatory_skills,
        "preferred_skills": analyzed.preferred_skills,
        "min_experience": analyzed.min_experience,
        "education": analyzed.education_requirement,
    }

    llm_insights, err = await generate_candidate_insights_with_llm(candidate, job_dict, match_data)
    if llm_insights is None:
        fallback["insights_notice"] = err
        return fallback

    dumped = llm_insights.model_dump()
    # Enforce deterministic ground truth on missing required/preferred skills
    dumped["skill_gaps"]["missing_required"] = match_data.get("missing_required_skills", [])
    dumped["skill_gaps"]["missing_preferred"] = match_data.get("missing_preferred_skills", [])
    if not dumped["strengths"]["technical_skills"]:
        dumped["strengths"]["technical_skills"] = match_data.get("matched_skills", [])
    dumped["insights_source"] = "llm"
    dumped["insights_notice"] = None
    return dumped
