"""Tests for the plain-text summary."""

from __future__ import annotations

import pandas as pd

from moneybuffer.recommendations import generate_combined_action_plan
from moneybuffer.reporting.text_report import build_text_report
from moneybuffer.resilience import calculate_resilience_score


def _scored(**overrides: float) -> pd.Series:
    data: dict[str, float] = {
        "monthly_income": 1_900.0,
        "rent_or_mortgage": 780.0,
        "council_tax": 120.0,
        "energy_bill": 120.0,
        "water_bill": 35.0,
        "broadband_phone": 40.0,
        "groceries": 290.0,
        "transport": 110.0,
        "insurance": 40.0,
        "subscriptions": 25.0,
        "discretionary_spending": 120.0,
        "debt_repayments": 420.0,
        "savings_balance": 300.0,
        "overdraft_balance": 650.0,
        "credit_card_balance": 3_200.0,
    }
    data.update(overrides)
    return calculate_resilience_score(pd.DataFrame([data])).iloc[0]


def test_report_uses_reader_facing_rating_and_lists_the_parts() -> None:
    row = _scored()
    report = build_text_report(row, generate_combined_action_plan(row))

    assert "Rating: Under strain" in report
    assert "Critical" not in report
    for label in ("Emergency savings", "Essential costs", "Debt repayments"):
        assert label in report
    assert "Look at first" in report
    assert "MoneyHelper" in report


def test_report_includes_stress_shortfall_and_reporting_routes() -> None:
    row = _scored()
    scam = {
        "risk_score": 80,
        "risk_band": "Strong warning signs",
        "scam_type": "Bank or police impersonation scam",
        "recommended_action": "Do not pay.",
    }
    stress = {
        "label": "A one-off cost of £1,500",
        "baseline_score": 20.0,
        "stressed_score": 18.0,
        "baseline_band": "Critical",
        "stressed_band": "Critical",
        "unfunded_shortfall": 1_200.0,
    }
    report = build_text_report(
        row, generate_combined_action_plan(row, scam), scam, stress
    )

    assert "about £1,200 would have to be borrowed" in report
    assert "159" in report and "7726" in report
    assert "Report Fraud" in report
