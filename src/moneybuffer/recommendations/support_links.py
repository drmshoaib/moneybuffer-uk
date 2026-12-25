"""UK support organisations and reporting routes, kept in one place.

The pages, the action plan and the PDF report all read from this module, so a
web address or phone number is written once. Checked on 25 December 2026:
Report Fraud replaced Action Fraud on 4 December 2025 and kept its phone number.
"""

from __future__ import annotations

from typing import Any, NotRequired, TypedDict

import pandas as pd

from moneybuffer.resilience.bands import WEAK_PART_SCORE, band_label
from moneybuffer.resilience.score import part_score


class SupportLink(TypedDict):
    """A UK support organisation shown for signposting."""

    name: str
    url: str
    use_case: str
    phone: NotRequired[str]
    reason: NotRequired[str]


SUPPORT_RESOURCES: tuple[SupportLink, ...] = (
    {
        "name": "MoneyHelper",
        "url": "https://www.moneyhelper.org.uk/",
        "use_case": "Free guidance on budgeting, debt, benefits and pensions.",
    },
    {
        "name": "Citizens Advice",
        "url": "https://www.citizensadvice.org.uk/",
        "use_case": "Free advice on debt, benefits, bills and consumer rights.",
    },
    {
        "name": "StepChange Debt Charity",
        "url": "https://www.stepchange.org/",
        "use_case": "Free debt advice.",
    },
    {
        "name": "National Debtline",
        "url": "https://www.nationaldebtline.org/",
        "use_case": "Free debt advice.",
    },
    {
        "name": "Report Fraud",
        "url": "https://www.reportfraud.police.uk/",
        "phone": "0300 123 2040",
        "use_case": (
            "Report fraud and cyber crime in England, Wales and Northern "
            "Ireland. In Scotland, call Police Scotland on 101."
        ),
    },
    {
        "name": "FCA ScamSmart",
        "url": "https://www.fca.org.uk/scamsmart",
        "use_case": "Check an investment or pension offer for signs of a scam.",
    },
    {
        "name": "FCA Financial Services Register",
        "url": "https://register.fca.org.uk/",
        "use_case": "Check whether a firm or person is authorised.",
    },
)

# What to do with a suspicious message, in the order to do it.
SCAM_REPORTING_STEPS: tuple[tuple[str, str], ...] = (
    (
        "Check through a route you already trust",
        "Contact the organisation or person on a number or address you had "
        "before the message arrived. Do not use a link or number in the message.",
    ),
    (
        "Call 159 if it is about your bank or a payment",
        "159 connects you to your bank's fraud team. Most UK banks take part. "
        "If yours does not, use the number on the back of your card.",
    ),
    (
        "Forward a suspicious text to 7726",
        "It is free and reports the message to your mobile provider.",
    ),
    (
        "Forward a suspicious email to report@phishing.gov.uk",
        "The National Cyber Security Centre looks at the emails it is sent.",
    ),
    (
        "Report it",
        "Report Fraud takes reports for England, Wales and Northern Ireland at "
        "reportfraud.police.uk or on 0300 123 2040. In Scotland, call Police "
        "Scotland on 101.",
    ),
    (
        "If you have already paid or shared details",
        "Tell your bank straight away, then report it.",
    ),
)

# Scam-checker bands that count as a strong enough signal to act on.
ELEVATED_SCAM_BANDS: frozenset[str] = frozenset(
    {"Several warning signs", "Strong warning signs"}
)

_RESOURCE_BY_NAME: dict[str, SupportLink] = {
    resource["name"]: resource for resource in SUPPORT_RESOURCES
}


def _row_value(row: pd.Series, key: str, default: Any = 0) -> Any:
    return row[key] if key in row else default


def _add_resource(
    resources: list[SupportLink],
    resource_name: str,
    reason: str,
) -> None:
    resource: SupportLink = {**_RESOURCE_BY_NAME[resource_name]}
    resource["reason"] = reason
    if resource["name"] not in {item["name"] for item in resources}:
        resources.append(resource)


def get_relevant_support_links(
    row: pd.Series,
    scam_result: dict[str, Any] | None = None,
) -> list[SupportLink]:
    """Return the support organisations relevant to a scored budget and scam check."""

    links: list[SupportLink] = []

    risk_band = str(_row_value(row, "risk_band", ""))
    monthly_surplus = float(_row_value(row, "monthly_surplus", 0))
    emergency_runway_months = float(_row_value(row, "emergency_runway_months", 0))
    debt_score = part_score(row, "debt_service_score")
    essentials_score = part_score(row, "essential_spending_score")

    if monthly_surplus < 0:
        reason = "Spending and commitments are higher than income each month."
        _add_resource(links, "MoneyHelper", reason)
        _add_resource(links, "Citizens Advice", reason)
        _add_resource(links, "StepChange Debt Charity", reason)

    if debt_score < WEAK_PART_SCORE:
        reason = "Debt repayments take a large share of income."
        _add_resource(links, "StepChange Debt Charity", reason)
        _add_resource(links, "National Debtline", reason)

    if emergency_runway_months < 1:
        reason = "Savings cover less than one month of essential costs."
        _add_resource(links, "MoneyHelper", reason)
        _add_resource(links, "Citizens Advice", reason)

    if essentials_score < WEAK_PART_SCORE:
        reason = "Essential costs take a large share of income."
        _add_resource(links, "MoneyHelper", reason)
        _add_resource(links, "Citizens Advice", reason)

    if risk_band in {"Vulnerable", "Critical"}:
        reason = f"The overall rating is {band_label(risk_band)}."
        _add_resource(links, "MoneyHelper", reason)
        _add_resource(links, "Citizens Advice", reason)

    if not scam_result:
        return links

    scam_risk_band = str(scam_result.get("risk_band", ""))
    scam_type = str(scam_result.get("scam_type", "")).lower()

    if scam_risk_band in ELEVATED_SCAM_BANDS:
        _add_resource(
            links,
            "Report Fraud",
            "The message you checked shows several known warning signs.",
        )

    if any(term in scam_type for term in ("investment", "pension")):
        reason = "The message looks like an investment, crypto or pension offer."
        _add_resource(links, "FCA ScamSmart", reason)
        _add_resource(links, "FCA Financial Services Register", reason)

    if "invoice" in scam_type:
        reason = "The message asks for a payment to new bank details."
        _add_resource(links, "Report Fraud", reason)
        _add_resource(links, "FCA Financial Services Register", reason)

    return links
