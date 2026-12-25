import pandas as pd

from moneybuffer.recommendations.support_links import (
    SCAM_REPORTING_STEPS,
    SUPPORT_RESOURCES,
    SupportLink,
    get_relevant_support_links,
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


def _link_names(links: list[SupportLink]) -> set[str]:
    return {link["name"] for link in links}


def test_high_debt_burden_returns_debt_support_links() -> None:
    links = get_relevant_support_links(_row(debt_service_ratio=0.36))
    names = _link_names(links)

    assert "StepChange Debt Charity" in names or "National Debtline" in names


def test_several_warning_signs_returns_report_fraud() -> None:
    links = get_relevant_support_links(
        _row(),
        {
            "risk_band": "Several warning signs",
            "scam_type": "Bank or police impersonation scam",
        },
    )

    assert "Report Fraud" in _link_names(links)


def test_unrecognised_message_returns_no_reporting_link() -> None:
    links = get_relevant_support_links(
        _row(),
        {"risk_band": "No known warning signs", "scam_type": "Not recognised"},
    )

    assert links == []


def test_report_fraud_replaces_action_fraud() -> None:
    names = {resource["name"] for resource in SUPPORT_RESOURCES}
    report_fraud = next(r for r in SUPPORT_RESOURCES if r["name"] == "Report Fraud")

    assert "Action Fraud" not in names
    assert report_fraud["url"] == "https://www.reportfraud.police.uk/"
    assert report_fraud["phone"] == "0300 123 2040"


def test_reporting_steps_name_the_uk_routes() -> None:
    text = " ".join(f"{title} {detail}" for title, detail in SCAM_REPORTING_STEPS)

    for route in ("159", "7726", "report@phishing.gov.uk", "0300 123 2040", "101"):
        assert route in text


def test_vulnerable_band_always_gets_support() -> None:
    links = get_relevant_support_links(_row(risk_band="Vulnerable"))

    assert {"MoneyHelper", "Citizens Advice"} <= _link_names(links)


def test_investment_scam_returns_fca_resources() -> None:
    links = get_relevant_support_links(
        _row(),
        {"risk_band": "Strong warning signs", "scam_type": "Investment scam"},
    )
    names = _link_names(links)

    assert "FCA ScamSmart" in names
    assert "FCA Financial Services Register" in names


def test_invoice_redirection_returns_relevant_reporting_links() -> None:
    links = get_relevant_support_links(
        _row(),
        {"risk_band": "Strong warning signs", "scam_type": "Invoice redirection scam"},
    )
    names = _link_names(links)

    assert "Report Fraud" in names
    assert "FCA Financial Services Register" in names


def test_stable_household_gets_no_excessive_support_links() -> None:
    links = get_relevant_support_links(_row())

    assert links == []
