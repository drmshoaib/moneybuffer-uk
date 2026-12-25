import pandas as pd

from moneybuffer.recommendations import (
    generate_combined_action_plan,
    generate_cross_feature_alert,
    generate_financial_actions,
    generate_scam_actions,
)


def _row(**overrides: float | str) -> pd.Series:
    data: dict[str, float | str] = {
        "risk_band": "Stable",
        "emergency_runway_months": 6.0,
        "debt_service_ratio": 0.05,
        "monthly_surplus": 500.0,
        "credit_dependency_ratio": 0.05,
        "essential_spending_ratio": 0.45,
    }
    data.update(overrides)
    return pd.Series(data)


def test_critical_band_produces_urgent_support_action() -> None:
    plan = generate_combined_action_plan(
        _row(
            risk_band="Critical",
            emergency_runway_months=0.2,
            monthly_surplus=-150.0,
        )
    )

    assert any("free debt advice" in action for action in plan["urgent_actions"])
    assert any("creditor or provider" in action for action in plan["urgent_actions"])


def test_strong_scam_signs_produce_stop_and_check_actions() -> None:
    scam_result = {
        "risk_score": 82,
        "risk_band": "Strong warning signs",
        "scam_type": "Bank or police impersonation scam",
        "red_flags": [],
    }

    actions = generate_scam_actions(scam_result)
    plan = generate_combined_action_plan(_row(), scam_result)

    assert any("Do not pay or share" in action for action in actions)
    assert any("already trust" in action for action in plan["urgent_actions"])


def test_unrecognised_message_is_never_described_as_safe() -> None:
    scam_result = {
        "risk_score": 0,
        "risk_band": "No known warning signs",
        "scam_type": "Not recognised",
    }

    actions = generate_scam_actions(scam_result)
    plan = generate_combined_action_plan(_row(), scam_result)
    text = " ".join(actions).lower()

    assert "may still be a scam" in text
    assert "safe" not in text
    assert plan["urgent_actions"] == []
    assert plan["medium_term_actions"] == []


def test_stable_household_gets_maintenance_positive_actions() -> None:
    plan = generate_combined_action_plan(_row())
    financial_actions = generate_financial_actions(_row())

    assert plan["urgent_actions"] == []
    assert plan["medium_term_actions"] == []
    assert any("three months" in action for action in plan["positive_actions"])
    assert any("Nothing in this budget" in action for action in financial_actions)


def test_negative_monthly_surplus_produces_urgent_action() -> None:
    row = _row(risk_band="Vulnerable", monthly_surplus=-50.0)

    financial_actions = generate_financial_actions(row)
    plan = generate_combined_action_plan(row)

    assert any("£50 a month more than income" in a for a in financial_actions)
    assert any("support options" in action for action in plan["urgent_actions"])


def test_financial_actions_include_household_feature_values() -> None:
    row = _row(
        emergency_runway_months=0.7,
        debt_service_ratio=0.32,
        monthly_surplus=-250.0,
        essential_spending_ratio=0.74,
    )

    actions = generate_financial_actions(row)

    assert any("0.7 months" in action for action in actions)
    assert any("32% of income" in action for action in actions)
    assert any("£250" in action for action in actions)
    assert any("74% of income" in action for action in actions)


def test_weak_parts_always_get_a_prompt() -> None:
    """A Vulnerable budget with no negative surplus used to get an empty plan."""

    row = _row(
        risk_band="Vulnerable",
        emergency_runway_months=1.2,
        debt_service_ratio=0.28,
        monthly_surplus=40.0,
        essential_spending_ratio=0.68,
    )

    plan = generate_combined_action_plan(row)
    prompts = " ".join(plan["urgent_actions"] + plan["medium_term_actions"])

    assert "1.2 months" in prompts
    assert "28% of income" in prompts
    assert "68% of income" in prompts
    assert plan["support_links"], "a Vulnerable budget should be shown support"


def test_no_income_is_called_out() -> None:
    row = _row(
        risk_band="Critical",
        monthly_income=0.0,
        essential_spending=900.0,
        monthly_surplus=-900.0,
        savings_balance=1_800.0,
    )

    plan = generate_combined_action_plan(row)

    assert any("No income is entered" in action for action in plan["urgent_actions"])
    assert any("last about 2 months" in action for action in plan["urgent_actions"])


def test_combined_plan_includes_support_links_key() -> None:
    plan = generate_combined_action_plan(_row())

    assert "support_links" in plan
    assert isinstance(plan["support_links"], list)


# ---------------------------------------------------------------------------
# Cross-feature alert tests
# ---------------------------------------------------------------------------


def _scam(risk_band: str) -> dict:
    return {
        "risk_score": 80,
        "risk_band": risk_band,
        "scam_type": "Bank or police impersonation scam",
    }


def test_vulnerable_plus_high_scam_risk_returns_alert() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Vulnerable"), _scam("Several warning signs")
    )

    assert alert is not None
    assert isinstance(alert, str)
    assert len(alert) > 0


def test_vulnerable_plus_high_scam_alert_mentions_key_advice() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Vulnerable"), _scam("Several warning signs")
    )

    assert alert is not None
    text = alert.lower()
    assert "pause" in text
    assert "already trust" in text
    assert "bank" in text


def test_critical_plus_severe_scam_risk_returns_alert() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Critical"), _scam("Strong warning signs")
    )

    assert alert is not None
    assert isinstance(alert, str)


def test_stable_plus_high_scam_risk_returns_none() -> None:
    # Financial position is fine — no combined vulnerability alert warranted.
    alert = generate_cross_feature_alert(
        _row(risk_band="Stable"), _scam("Several warning signs")
    )

    assert alert is None


def test_watch_plus_severe_scam_risk_returns_none() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Watch"), _scam("Strong warning signs")
    )

    assert alert is None


def test_vulnerable_plus_low_scam_risk_returns_none() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Vulnerable"), _scam("No known warning signs")
    )

    assert alert is None


def test_vulnerable_plus_medium_scam_risk_returns_none() -> None:
    alert = generate_cross_feature_alert(
        _row(risk_band="Vulnerable"), _scam("Some warning signs")
    )

    assert alert is None


def test_no_scam_result_returns_none() -> None:
    alert = generate_cross_feature_alert(_row(risk_band="Critical"), None)

    assert alert is None


def test_cross_feature_alert_does_not_raise_on_missing_keys() -> None:
    # Minimal scam dict with only risk_band — should not crash.
    alert = generate_cross_feature_alert(
        _row(risk_band="Vulnerable"),
        {"risk_band": "Strong warning signs"},
    )
    assert isinstance(alert, str)
