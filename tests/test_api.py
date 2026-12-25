"""Tests for the optional FastAPI scoring backend.

Skips entirely if the ``api`` optional dependency group is not installed
(``pip install -e ".[dev,api]"``), so ``pytest`` still passes with only the
``dev`` extras installed, matching how the rest of the project keeps runtime
and optional dependencies separate.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from moneybuffer.api.main import app  # noqa: E402

client = TestClient(app)

_STABLE_HOUSEHOLD = {
    "monthly_income": 4_000,
    "rent_or_mortgage": 900,
    "council_tax": 160,
    "energy_bill": 160,
    "water_bill": 40,
    "broadband_phone": 45,
    "groceries": 420,
    "transport": 180,
    "insurance": 90,
    "subscriptions": 40,
    "discretionary_spending": 250,
    "debt_repayments": 100,
    "savings_balance": 18_000,
    "overdraft_balance": 0,
    "credit_card_balance": 200,
}


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body


def test_score_endpoint_scores_stable_household() -> None:
    response = client.post("/score", json=_STABLE_HOUSEHOLD)
    assert response.status_code == 200
    body = response.json()
    assert body["risk_band"] == "Stable"
    assert body["resilience_score"] >= 75
    assert len(body["explanations"]) == 3
    assert set(body["sub_scores"].keys()) == {
        "emergency_runway_score",
        "essential_spending_score",
        "debt_service_score",
        "surplus_score",
        "credit_dependency_score",
    }


def test_score_endpoint_rejects_negative_values() -> None:
    payload = dict(_STABLE_HOUSEHOLD, monthly_income=-100)
    response = client.post("/score", json=payload)
    assert response.status_code == 422


def test_score_endpoint_clips_out_of_range_via_validation_error() -> None:
    payload = dict(_STABLE_HOUSEHOLD, monthly_income=999_999)
    response = client.post("/score", json=payload)
    assert response.status_code == 422


def test_score_endpoint_flags_distressed_household() -> None:
    payload = dict(
        _STABLE_HOUSEHOLD,
        monthly_income=1_000,
        rent_or_mortgage=1_200,
        debt_repayments=500,
        savings_balance=0,
    )
    response = client.post("/score", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["risk_band"] in {"Vulnerable", "Critical"}
    assert len(body["warnings"]) >= 2


def test_scam_check_endpoint_flags_invoice_redirection() -> None:
    response = client.post(
        "/scam-check",
        json={"message": "We have new bank details, pay this account instead."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["risk_score"] > 0
    assert body["risk_band"] != "No known warning signs"
    assert len(body["red_flags"]) >= 1


def test_scam_check_endpoint_low_risk_for_ordinary_message() -> None:
    response = client.post(
        "/scam-check",
        json={"message": "Your prescription is ready for collection at the pharmacy."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["risk_band"] == "No known warning signs"


def test_scam_check_endpoint_rejects_empty_message() -> None:
    response = client.post("/scam-check", json={"message": ""})
    assert response.status_code == 422
