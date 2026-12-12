"""Configurable recommendation bands for decision-support score interpretation (Requirement 5.5).

Design guarantees:
- Default thresholds match the frontend's alignment buckets (85 / 70 / 55).
- Thresholds are configurable via Settings (``BAND_STRONG_MIN``, ``BAND_GOOD_MIN``,
  ``BAND_MODERATE_MIN``) and safely validated.
- Strictly decision-support only: never triggers automatic candidate rejection.
"""

from __future__ import annotations

from typing import Any

from app.core.config import settings

DEFAULT_STRONG_MIN = 85.0
DEFAULT_GOOD_MIN = 70.0
DEFAULT_MODERATE_MIN = 55.0


def _fmt_pct(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def get_recommendation_thresholds() -> tuple[float, float, float]:
    """Return validated descending ``(strong_min, good_min, moderate_min)`` thresholds."""
    try:
        strong = float(settings.band_strong_min)
        good = float(settings.band_good_min)
        moderate = float(settings.band_moderate_min)
    except (TypeError, ValueError):
        return DEFAULT_STRONG_MIN, DEFAULT_GOOD_MIN, DEFAULT_MODERATE_MIN

    if 0 < moderate < good < strong <= 100:
        return strong, good, moderate
    return DEFAULT_STRONG_MIN, DEFAULT_GOOD_MIN, DEFAULT_MODERATE_MIN


def get_recommendation_bands() -> list[dict[str, Any]]:
    """Return ordered recommendation band definitions from highest to lowest."""
    strong, good, moderate = get_recommendation_thresholds()
    strong_int = int(round(strong))
    good_int = int(round(good))
    moderate_int = int(round(moderate))

    return [
        {
            "key": "strong_match",
            "label": "Strong Match",
            "name": f"Strong Match ({_fmt_pct(strong)}–100%)",
            "min_score": strong,
            "max_score": 100.0,
            "color": "#0B3B2C",
            "decision_support_only": True,
        },
        {
            "key": "good_match",
            "label": "Good Match",
            "name": f"Good Match ({_fmt_pct(good)}–{strong_int - 1}%)",
            "min_score": good,
            "max_score": round(strong - 0.1, 1),
            "color": "#2D8A65",
            "decision_support_only": True,
        },
        {
            "key": "moderate_fit",
            "label": "Moderate Fit",
            "name": f"Moderate Fit ({_fmt_pct(moderate)}–{good_int - 1}%)",
            "min_score": moderate,
            "max_score": round(good - 0.1, 1),
            "color": "#84C7A6",
            "decision_support_only": True,
        },
        {
            "key": "low_fit",
            "label": "Low Fit",
            "name": f"Low Fit (<{_fmt_pct(moderate)}%)",
            "min_score": 0.0,
            "max_score": round(moderate - 0.1, 1),
            "color": "#D7E5DC",
            "decision_support_only": True,
        },
    ]


def classify_recommendation_band(score: float | None) -> dict[str, Any] | None:
    """Classify an overall match score into a configurable decision-support band."""
    if score is None:
        return None
    try:
        numeric = max(0.0, min(100.0, float(score)))
    except (TypeError, ValueError):
        return None

    bands = get_recommendation_bands()
    for band in bands[:-1]:
        if numeric >= band["min_score"]:
            return {**band, "score": round(numeric, 1)}
    return {**bands[-1], "score": round(numeric, 1)}
