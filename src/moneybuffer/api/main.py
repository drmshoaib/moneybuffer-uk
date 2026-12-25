"""Minimal FastAPI scoring backend for MoneyBuffer UK.

Exposes the same resilience-scoring and scam-risk logic used by the
Streamlit app as a small JSON API, for programmatic or headless use. This is
optional and entirely separate from the Streamlit app: nothing here is
required to run ``app/streamlit_app.py``, and running this API does not
store, log, or persist any request data.

Educational prototype only — see RESPONSIBLE_AI.md for full scope and
prohibited uses. Not financial advice, not a lending or credit-decisioning
tool, and not a guaranteed scam detector.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field

from moneybuffer import __version__
from moneybuffer.resilience.explanations import (
    estimate_improvement_to_next_band,
    explain_score,
)
from moneybuffer.resilience.score import calculate_resilience_score
from moneybuffer.scams.classifier import calculate_scam_risk_score
from moneybuffer.validation.input_validation import (
    FIELD_BOUNDS,
    validate_household_inputs,
)

app = FastAPI(
    title="MoneyBuffer UK API",
    version=__version__,
    description=(
        "Educational financial-resilience scoring and scam-risk checking. "
        "Not financial advice, not a lending or credit-decisioning tool, and "
        "not a guaranteed scam detector. See RESPONSIBLE_AI.md."
    ),
)

_SUB_SCORE_COLUMNS = [
    "emergency_runway_score",
    "essential_spending_score",
    "debt_service_score",
    "surplus_score",
    "credit_dependency_score",
]

_FEATURE_COLUMNS = [
    "essential_spending",
    "essential_spending_ratio",
    "debt_service_ratio",
    "monthly_surplus",
    "emergency_runway_months",
    "credit_dependency_ratio",
    "fixed_cost_burden",
]


def _bounded_field(name: str) -> Any:
    _, upper = FIELD_BOUNDS[name]
    return Field(0.0, ge=0.0, le=float(upper))


class HouseholdInput(BaseModel):
    """A single household's monthly budget, in whole GBP unless noted.

    Savings, overdraft, and credit-card fields are total balances, not
    monthly flows. Bounds match the same ``FIELD_BOUNDS`` used by the
    Streamlit app's manual-entry form and CSV upload.
    """

    monthly_income: float = _bounded_field("monthly_income")
    rent_or_mortgage: float = _bounded_field("rent_or_mortgage")
    council_tax: float = _bounded_field("council_tax")
    energy_bill: float = _bounded_field("energy_bill")
    water_bill: float = _bounded_field("water_bill")
    broadband_phone: float = _bounded_field("broadband_phone")
    groceries: float = _bounded_field("groceries")
    transport: float = _bounded_field("transport")
    insurance: float = _bounded_field("insurance")
    subscriptions: float = _bounded_field("subscriptions")
    discretionary_spending: float = _bounded_field("discretionary_spending")
    debt_repayments: float = _bounded_field("debt_repayments")
    savings_balance: float = _bounded_field("savings_balance")
    overdraft_balance: float = _bounded_field("overdraft_balance")
    credit_card_balance: float = _bounded_field("credit_card_balance")


class ScoreResponse(BaseModel):
    resilience_score: float
    risk_band: str
    sub_scores: dict[str, float]
    features: dict[str, float]
    explanations: list[str]
    improvement_hint: str
    warnings: list[str]


class ScamCheckRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5_000)


class ScamCheckResponse(BaseModel):
    risk_score: int
    risk_band: str
    scam_type: str
    red_flags: list[dict[str, Any]]
    recommended_action: str
    matched_any: bool
    checks_run: int


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Returns the running package version."""
    return {"status": "ok", "version": __version__}


@app.post("/score", response_model=ScoreResponse)
def score_household(payload: HouseholdInput) -> ScoreResponse:
    """Score a single household's financial resilience."""

    frame = pd.DataFrame([payload.model_dump()])
    scored = calculate_resilience_score(frame)
    row = scored.iloc[0]

    return ScoreResponse(
        resilience_score=float(row["resilience_score"]),
        risk_band=str(row["risk_band"]),
        sub_scores={col: float(row[col]) for col in _SUB_SCORE_COLUMNS},
        features={col: float(row[col]) for col in _FEATURE_COLUMNS},
        explanations=explain_score(row),
        improvement_hint=estimate_improvement_to_next_band(row),
        warnings=validate_household_inputs(row),
    )


@app.post("/scam-check", response_model=ScamCheckResponse)
def scam_check(payload: ScamCheckRequest) -> ScamCheckResponse:
    """Check a message for transparent, rule-based scam-risk red flags."""

    result = calculate_scam_risk_score(payload.message)
    return ScamCheckResponse(**result)
