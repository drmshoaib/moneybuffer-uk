"""Explainable 0-100 financial resilience scoring using piecewise-linear curves."""

from __future__ import annotations

import numpy as np
import pandas as pd

from moneybuffer.resilience.bands import (
    assign_risk_band,
    band_cap_reason,
    cap_risk_band,
)
from moneybuffer.resilience.features import _safe_ratio, calculate_resilience_features

SUB_SCORE_COLUMNS = [
    "emergency_runway_score",
    "essential_spending_score",
    "debt_service_score",
    "surplus_score",
    "credit_dependency_score",
]

# The weight of each part in the final score. They sum to 1.
SCORE_WEIGHTS: dict[str, float] = {
    "emergency_runway_score": 0.32,
    "essential_spending_score": 0.22,
    "debt_service_score": 0.20,
    "surplus_score": 0.18,
    "credit_dependency_score": 0.08,
}

# ---------------------------------------------------------------------------
# Control-point tables
# Each table is a list of (x, y) pairs sorted by x ascending.
# Values outside the defined range clamp to the first or last y.
#
# Breakpoints are anchored to published UK statistics rather than chosen from
# scratch (see docs/scoring_rationale.md Section 3 and
# docs/synthetic_data_benchmark.md Section 4 for the full citation table):
#   - FCA Financial Lives 2024: 10% of UK adults hold no cash savings and a
#     further 21% hold less than £1,000 (~31% combined sit below roughly one
#     month of essential-spending runway); 18% (9.5m) are over-indebted; 14%
#     feel heavily burdened by bills/credit commitments.
#   - ONS Family Spending (FYE 2024/2025): housing+fuel+power average 18% of
#     household expenditure nationally (27% for the poorest income quintile);
#     combined with food (~11%), transport (~14%), and communications (~3%),
#     typical essential spending sits around 45-46% of expenditure, rising
#     well above 60% for lower-income households.
#   - MoneyHelper/StepChange: 3 months of essential spending as a minimum
#     savings buffer, 6 months as an ideal target.
# These remain MVP-level anchors (see "Known Limitations" in
# docs/scoring_rationale.md), not a fitted statistical model.
# ---------------------------------------------------------------------------

RUNWAY_POINTS: list[tuple[float, float]] = [
    (0.0, 0.0),
    (1.0, 25.0),  # ~31% of UK adults hold less than this buffer (FCA 2024)
    (3.0, 65.0),  # MoneyHelper/StepChange minimum guidance, not the ideal target
    (6.0, 100.0),  # MoneyHelper/StepChange ideal emergency-savings target
]

ESSENTIAL_SPENDING_POINTS: list[tuple[float, float]] = [
    (0.45, 100.0),  # ~ONS national average essential spending share
    (0.60, 70.0),  # above-average burden, approaching poorest-quintile territory
    (0.75, 35.0),
    (0.90, 0.0),
]

DEBT_SERVICE_POINTS: list[tuple[float, float]] = [
    (0.10, 100.0),
    (0.20, 75.0),
    (0.30, 40.0),  # near the debt-service level where UK adults self-report
    # repayments as a heavy burden (FCA 2024: 18% over-indebted, 14% heavily
    # burdened by bills/credit commitments)
    (0.50, 0.0),
]

# Surplus expressed as a ratio of monthly income (can be negative)
SURPLUS_RATIO_POINTS: list[tuple[float, float]] = [
    (-0.10, 0.0),
    (0.00, 40.0),
    (0.10, 75.0),
    (0.20, 100.0),
]

# Credit-card + overdraft balances as a multiple of monthly income
CREDIT_DEPENDENCY_POINTS: list[tuple[float, float]] = [
    (0.00, 100.0),
    (0.25, 70.0),
    (0.50, 40.0),
    (1.00, 0.0),
]


# ---------------------------------------------------------------------------
# Public piecewise-linear helper
# ---------------------------------------------------------------------------


def piecewise_score(value: float, points: list[tuple[float, float]]) -> float:
    """Map a scalar to a 0–100 score via piecewise-linear interpolation.

    `points` is a list of (x, y) pairs sorted by x ascending.  Values below
    the first x clamp to the first y; values above the last x clamp to the
    last y.  The result is always clipped to [0, 100].
    """
    if value <= points[0][0]:
        return float(np.clip(points[0][1], 0.0, 100.0))
    if value >= points[-1][0]:
        return float(np.clip(points[-1][1], 0.0, 100.0))
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        if x0 <= value <= x1:
            t = (value - x0) / (x1 - x0)
            return float(np.clip(y0 + t * (y1 - y0), 0.0, 100.0))
    return 0.0  # unreachable for well-formed points


def _apply_piecewise(series: pd.Series, points: list[tuple[float, float]]) -> pd.Series:
    """Apply piecewise_score element-wise to a pd.Series."""
    fn = np.vectorize(lambda v: piecewise_score(float(v), points))
    return pd.Series(fn(series.to_numpy(dtype=float)), index=series.index)


_MEASURE_FOR_PART: dict[str, tuple[str, list[tuple[float, float]]]] = {
    "emergency_runway_score": ("emergency_runway_months", RUNWAY_POINTS),
    "essential_spending_score": ("essential_spending_ratio", ESSENTIAL_SPENDING_POINTS),
    "debt_service_score": ("debt_service_ratio", DEBT_SERVICE_POINTS),
    "credit_dependency_score": ("credit_dependency_ratio", CREDIT_DEPENDENCY_POINTS),
}


def part_score(row: pd.Series, score_key: str) -> float:
    """Return one part's 0-100 score from a row, scored or not.

    A scored row carries the sub-score. For a row that has only the underlying
    measure, the sub-score is worked out from the same curve; with neither, the
    part is treated as full marks so that it triggers nothing.
    """

    if score_key in row:
        return float(row[score_key])
    measure, points = _MEASURE_FOR_PART.get(score_key, ("", []))
    if measure and measure in row:
        return piecewise_score(float(row[measure]), points)
    return 100.0


# ---------------------------------------------------------------------------
# Sub-score functions
# ---------------------------------------------------------------------------


def _runway_score(runway_months: pd.Series) -> pd.Series:
    # inf → natural clamp to 100 inside piecewise_score; -inf → 0
    return _apply_piecewise(runway_months, RUNWAY_POINTS)


def _surplus_score(monthly_surplus: pd.Series, monthly_income: pd.Series) -> pd.Series:
    # With no income any shortfall sits at the ratio floor, which scores zero.
    surplus_ratio = _safe_ratio(monthly_surplus, monthly_income)
    return _apply_piecewise(surplus_ratio, SURPLUS_RATIO_POINTS)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def calculate_resilience_score(df: pd.DataFrame | pd.Series) -> pd.DataFrame:
    """Calculate resilience features, sub-scores, final score, and risk band."""

    scored = calculate_resilience_features(df)

    scored["emergency_runway_score"] = _runway_score(scored["emergency_runway_months"])
    scored["essential_spending_score"] = _apply_piecewise(
        scored["essential_spending_ratio"], ESSENTIAL_SPENDING_POINTS
    )
    scored["debt_service_score"] = _apply_piecewise(
        scored["debt_service_ratio"], DEBT_SERVICE_POINTS
    )
    scored["surplus_score"] = _surplus_score(
        scored["monthly_surplus"], scored["monthly_income"]
    )
    scored["credit_dependency_score"] = _apply_piecewise(
        scored["credit_dependency_ratio"], CREDIT_DEPENDENCY_POINTS
    )

    weighted = pd.Series(0.0, index=scored.index)
    for column, weight in SCORE_WEIGHTS.items():
        weighted = weighted + weight * scored[column]
    scored["resilience_score"] = weighted.clip(lower=0, upper=100).round(1)
    scored["score_band"] = scored["resilience_score"].apply(assign_risk_band)
    scored["band_cap_reason"] = [
        band_cap_reason(band, runway, surplus)
        for band, runway, surplus in zip(
            scored["score_band"],
            scored["emergency_runway_months"],
            scored["monthly_surplus"],
            strict=True,
        )
    ]
    scored["risk_band"] = [
        cap_risk_band(band, runway, surplus)
        for band, runway, surplus in zip(
            scored["score_band"],
            scored["emergency_runway_months"],
            scored["monthly_surplus"],
            strict=True,
        )
    ]

    return scored
