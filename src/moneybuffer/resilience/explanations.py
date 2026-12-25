"""Plain-English explanations for resilience scores."""

from __future__ import annotations

import math
from typing import TypedDict

import numpy as np
import pandas as pd

from moneybuffer.resilience.bands import (
    BAND_THRESHOLDS,
    RUNWAY_MINIMUM_MONTHS,
    band_label,
    part_status,
)
from moneybuffer.resilience.score import RUNWAY_POINTS, SCORE_WEIGHTS


class ScorePart(TypedDict):
    """One of the five parts of the score, described for a reader."""

    key: str
    label: str
    measure: str
    sub_score: float
    status: str
    weight: float
    points: float
    max_points: float
    meaning: str
    scale: str


def _number(row: pd.Series, key: str, default: float = 0.0) -> float:
    value = row.get(key, default)
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _share_of_income(row: pd.Series, ratio_key: str) -> str:
    if _number(row, "monthly_income") <= 0:
        return "no income entered"
    return f"{_number(row, ratio_key):.0%} of income"


def _runway_measure(row: pd.Series) -> str:
    if _number(row, "essential_spending") <= 0:
        return "no essential costs entered"
    months = _number(row, "emergency_runway_months")
    if months >= 24:
        return "more than 2 years of essential costs"
    return f"{months:.1f} months of essential costs"


def _surplus_measure(row: pd.Series) -> str:
    surplus = _number(row, "monthly_surplus")
    if surplus < 0:
        return f"£{abs(surplus):,.0f} short each month"
    return f"£{surplus:,.0f} left each month"


def _credit_measure(row: pd.Series) -> str:
    balance = _number(row, "overdraft_balance") + _number(row, "credit_card_balance")
    if balance <= 0:
        return "no overdraft or card balance"
    if _number(row, "monthly_income") <= 0:
        return f"£{balance:,.0f} owed, with no income entered"
    ratio = _number(row, "credit_dependency_ratio")
    return f"£{balance:,.0f} owed, {ratio:.0%} of a month's income"


_PARTS: tuple[tuple[str, str, str, str], ...] = (
    (
        "emergency_runway_score",
        "Emergency savings",
        "How long savings would cover essential costs if income stopped.",
        "Full marks from 6 months. MoneyHelper suggests at least 3.",
    ),
    (
        "essential_spending_score",
        "Essential costs",
        "The share of income that goes on housing, bills, food and transport.",
        "Full marks at 45% of income or less, none at 90%.",
    ),
    (
        "debt_service_score",
        "Debt repayments",
        "The share of income committed to repaying loans and cards.",
        "Full marks at 10% of income or less, none at 50%.",
    ),
    (
        "surplus_score",
        "Money left over",
        "What remains each month after all spending and repayments.",
        "Full marks when 20% of income is left, none when 10% short.",
    ),
    (
        "credit_dependency_score",
        "Overdraft and cards",
        "Short-term borrowing compared with a month's income.",
        "Full marks with no balance, none at a full month's income.",
    ),
)


def describe_score_parts(row: pd.Series) -> list[ScorePart]:
    """Describe the five parts of the score in the order they are weighted."""

    measures = {
        "emergency_runway_score": _runway_measure(row),
        "essential_spending_score": _share_of_income(row, "essential_spending_ratio"),
        "debt_service_score": _share_of_income(row, "debt_service_ratio"),
        "surplus_score": _surplus_measure(row),
        "credit_dependency_score": _credit_measure(row),
    }
    parts: list[ScorePart] = []
    for key, label, meaning, scale in _PARTS:
        sub_score = _number(row, key)
        weight = SCORE_WEIGHTS[key]
        parts.append(
            {
                "key": key,
                "label": label,
                "measure": measures[key],
                "sub_score": sub_score,
                "status": part_status(sub_score),
                "weight": weight,
                "points": weight * sub_score,
                "max_points": weight * 100.0,
                "meaning": meaning,
                "scale": scale,
            }
        )
    return parts


def explain_score(row: pd.Series) -> list[str]:
    """Return a sentence for each of the three parts that cost the most points."""

    parts = sorted(
        describe_score_parts(row),
        key=lambda part: part["max_points"] - part["points"],
        reverse=True,
    )
    return [
        f"{part['label']}: {part['measure']}. {part['meaning']} {part['scale']}"
        for part in parts[:3]
    ]


def _next_band_threshold(score: float) -> tuple[str, float] | None:
    for name, minimum in reversed(BAND_THRESHOLDS[:-1]):
        if score < minimum:
            return (name, minimum)
    return None


def _round_up(amount: float, step: float = 50.0) -> float:
    return math.ceil(amount / step) * step


def _savings_needed_for(
    row: pd.Series, target_score: float, floor_months: float
) -> float | None:
    """Return the extra savings that lift the score to a target, other parts unchanged.

    Returns ``None`` when savings alone cannot do it.
    """

    essential_spending = _number(row, "essential_spending")
    if essential_spending <= 0:
        return None
    weight = SCORE_WEIGHTS["emergency_runway_score"]
    current = _number(row, "emergency_runway_score")
    needed_part_score = (
        current + (target_score - _number(row, "resilience_score")) / weight
    )
    if needed_part_score > 100:
        return None
    months = [point[0] for point in RUNWAY_POINTS]
    scores = [point[1] for point in RUNWAY_POINTS]
    target_months = max(
        float(np.interp(needed_part_score, scores, months)), floor_months
    )
    extra = target_months * essential_spending - _number(row, "savings_balance")
    return max(0.0, extra)


def estimate_improvement_to_next_band(row: pd.Series) -> str:
    """Say what would lift the rating to the next band, all else unchanged."""

    score = _number(row, "resilience_score")
    monthly_surplus = _number(row, "monthly_surplus")
    essential_spending = _number(row, "essential_spending")
    savings = _number(row, "savings_balance")

    if monthly_surplus < 0:
        return (
            "Spending is about "
            f"£{abs(monthly_surplus):,.0f} a month more than income. Closing that "
            "gap, by spending less or bringing in more, is what would lift this "
            "rating most."
        )

    next_band = _next_band_threshold(score)
    if next_band is None:
        if str(row.get("band_cap_reason", "")):
            to_minimum = max(0.0, RUNWAY_MINIMUM_MONTHS * essential_spending - savings)
            return (
                f"About £{_round_up(to_minimum):,.0f} more in savings would cover "
                "three months of essential costs and lift the rating to Stable."
            )
        return (
            "This budget is already in the highest band. Keeping the savings, "
            "the monthly surplus and the low commitments would hold it there."
        )

    band_name, threshold = next_band
    floor_months = RUNWAY_MINIMUM_MONTHS if band_name == "Stable" else 0.0
    needed = _savings_needed_for(row, threshold, floor_months)
    if needed is not None and needed > 0:
        return (
            f"With everything else unchanged, about £{_round_up(needed):,.0f} more "
            f"in savings would lift the rating to {band_label(band_name)}."
        )

    weakest = min(describe_score_parts(row), key=lambda part: part["sub_score"])
    return (
        f"Savings alone would not lift the rating to {band_label(band_name)}. "
        f"The weakest part of this budget is {weakest['label'].lower()}: "
        f"{weakest['measure']}."
    )
