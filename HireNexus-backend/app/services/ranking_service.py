"""Job-scoped candidate ranking with consistent tie handling."""

from __future__ import annotations

from datetime import datetime, timezone


def _sort_key(item: dict) -> tuple:
    req_matched = len(item.get("matched_required_skills") or [])
    req_total = req_matched + len(item.get("missing_required_skills") or [])
    req_ratio = (req_matched / req_total) if req_total > 0 else 0.0
    return (
        -float(item.get("overall_score") or 0.0),
        -req_ratio,
        -float(item.get("experience_years") or 0.0),
        -float(item.get("semantic_score") or 0.0),
        str(item.get("candidate_name") or "").lower(),
        str(item.get("candidate_id") or ""),
    )


async def recalculate_job_ranks(db, job_id: str, recruiter_id: str) -> list[dict]:
    """Recalculate and persist ranks for all completed screening results of one job.

    Equal overall scores receive the same competition rank (e.g. 1, 1, 3) and are
    ordered deterministically by required-skill ratio, experience, semantic score, and name.
    Candidates are never compared across unrelated job postings.
    """
    results = await db.screening_results.find(
        {"job_id": job_id, "recruiter_id": recruiter_id, "processing_status": "completed"}
    ).to_list(length=None)

    if not results:
        return []

    candidate_ids = [r.get("candidate_id") for r in results if r.get("candidate_id")]
    candidates = await db.candidates.find(
        {"recruiter_id": recruiter_id, "job_id": job_id}
    ).to_list(length=None)
    cand_by_id = {str(c["_id"]): c for c in candidates if str(c["_id"]) in set(candidate_ids)}

    enriched: list[dict] = []
    for res in results:
        cid = str(res.get("candidate_id") or "")
        cand = cand_by_id.get(cid, {})
        enriched.append(
            {
                **res,
                "candidate_name": cand.get("name") or "",
                "experience_years": cand.get("experience_years"),
            }
        )

    enriched.sort(key=_sort_key)

    score_counts: dict[float, int] = {}
    for row in enriched:
        s = round(float(row.get("overall_score") or 0.0), 1)
        score_counts[s] = score_counts.get(s, 0) + 1

    now = datetime.now(timezone.utc)
    prev_score: float | None = None
    current_rank = 0
    for idx, row in enumerate(enriched, start=1):
        score = round(float(row.get("overall_score") or 0.0), 1)
        if prev_score is None or score != prev_score:
            current_rank = idx
            prev_score = score
        is_tied = score_counts.get(score, 0) > 1
        row["rank"] = current_rank
        row["is_tied"] = is_tied
        await db.screening_results.update_one(
            {"_id": row["_id"]},
            {"$set": {"rank": current_rank, "is_tied": is_tied, "updated_at": now}},
        )

    return enriched
