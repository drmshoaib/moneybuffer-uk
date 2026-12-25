"""Educational action-plan generation for MoneyBuffer UK.

Every prompt is triggered by the same sub-scores and bands that the score uses
(see ``moneybuffer.resilience.bands``), so a budget rated weak on one part
always gets a prompt about that part.
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict

import pandas as pd

from moneybuffer.recommendations.support_links import (
    ELEVATED_SCAM_BANDS,
    SupportLink,
    get_relevant_support_links,
)
from moneybuffer.resilience.bands import (
    RUNWAY_MINIMUM_MONTHS,
    VERY_WEAK_PART_SCORE,
    WEAK_PART_SCORE,
)
from moneybuffer.resilience.score import part_score

Urgency = Literal["urgent", "medium"]


class ActionPlan(TypedDict):
    """Grouped educational action plan returned by the action engine."""

    urgent_actions: list[str]
    medium_term_actions: list[str]
    positive_actions: list[str]
    support_links: list[SupportLink]
    disclaimer: str


DISCLAIMER = (
    "MoneyBuffer UK is an educational tool only and does not provide regulated "
    "financial advice, debt advice, investment advice, credit broking, insurance "
    "advice, or personalised product recommendations."
)

_MAINTAIN = (
    "Nothing in this budget stands out as weak. A check every few months, and "
    "after any change in income or rent, keeps it that way."
)


def _value(row: pd.Series, key: str, default: Any = 0) -> Any:
    return row[key] if key in row else default


def _graded_financial_actions(row: pd.Series) -> list[tuple[Urgency, str]]:
    """Return every prompt the budget triggers, each marked urgent or medium."""

    actions: list[tuple[Urgency, str]] = []
    risk_band = str(_value(row, "risk_band", ""))
    income = float(_value(row, "monthly_income", 0))
    essential_spending = float(_value(row, "essential_spending", 0))
    savings = float(_value(row, "savings_balance", 0))
    runway_months = float(_value(row, "emergency_runway_months", 0))
    monthly_surplus = float(_value(row, "monthly_surplus", 0))
    debt_ratio = float(_value(row, "debt_service_ratio", 0))
    essentials_ratio = float(_value(row, "essential_spending_ratio", 0))
    credit_balance = float(_value(row, "overdraft_balance", 0)) + float(
        _value(row, "credit_card_balance", 0)
    )
    debt_score = part_score(row, "debt_service_score")
    essentials_score = part_score(row, "essential_spending_score")
    credit_score = part_score(row, "credit_dependency_score")
    # A row without an income figure is taken to have one.
    has_income = income > 0 or "monthly_income" not in row

    if not has_income and (essential_spending > 0 or monthly_surplus < 0):
        actions.append(
            (
                "urgent",
                "No income is entered. If that is your position, you may want to "
                "check what support you can claim; Citizens Advice and "
                "MoneyHelper both have free benefits checkers.",
            )
        )

    if monthly_surplus < 0:
        shortfall = abs(monthly_surplus)
        if savings > 0:
            lasts = (
                f" At that rate savings of £{savings:,.0f} would last about "
                f"{savings / shortfall:.0f} months."
            )
        else:
            lasts = " There are no savings to cover the gap."
        actions.append(
            (
                "urgent",
                "Spending and commitments are about "
                f"£{shortfall:,.0f} a month more than income.{lasts} You may "
                "want to look at the largest costs first and at the free "
                "support options below.",
            )
        )

    if risk_band == "Critical":
        actions.append(
            (
                "urgent",
                "If a payment is likely to be missed, it usually helps to "
                "contact the creditor or provider before it happens. A free "
                "debt advice charity can talk through the options with you.",
            )
        )

    if has_income and debt_score < WEAK_PART_SCORE:
        actions.append(
            (
                "urgent" if debt_score < VERY_WEAK_PART_SCORE else "medium",
                f"Debt repayments take about {debt_ratio:.0%} of income. That "
                "leaves little room if a bill rises or income falls. You may "
                "want to look at the most expensive borrowing first, and free "
                "debt advice is available if repayments are a strain.",
            )
        )

    if runway_months < RUNWAY_MINIMUM_MONTHS:
        text = (
            f"Savings cover about {runway_months:.1f} months of essential "
            "costs. MoneyHelper suggests three months as a starting point"
        )
        if essential_spending > 0:
            target = RUNWAY_MINIMUM_MONTHS * essential_spending
            text += (
                f", which for this budget is £{target:,.0f}, or "
                f"£{max(0.0, target - savings):,.0f} more than now"
            )
        actions.append(("medium", text + "."))

    if has_income and essentials_score < WEAK_PART_SCORE:
        actions.append(
            (
                "medium",
                f"Essential costs take about {essentials_ratio:.0%} of income, "
                "which leaves little to absorb a rise in any of them. It may be "
                "worth checking tariffs, council tax band and any support "
                "schemes you qualify for.",
            )
        )

    if credit_balance > 0 and credit_score < WEAK_PART_SCORE:
        actions.append(
            (
                "medium",
                f"Overdraft and card balances come to £{credit_balance:,.0f}. "
                "Balances of this size cost interest every month and are hard "
                "to clear if income falls, so you may want a plan to bring "
                "them down.",
            )
        )

    return actions


def generate_financial_actions(row: pd.Series) -> list[str]:
    """Generate cautious educational prompts from a scored household row."""

    actions = [text for _, text in _graded_financial_actions(row)]
    return actions or [_MAINTAIN]


def generate_scam_actions(scam_result: dict[str, Any]) -> list[str]:
    """Generate cautious educational prompts from a scam-check result."""

    scam_risk_band = str(scam_result.get("risk_band", ""))
    if scam_risk_band not in ELEVATED_SCAM_BANDS:
        return [
            "The checker looks for a fixed list of known patterns, so a message "
            "it does not flag may still be a scam. Check any unexpected payment "
            "request through a route you already trust."
        ]

    return [
        "Do not pay or share personal details until you have checked the "
        "request through a route you already trust.",
        "Do not use a link or phone number from the message to check it.",
        "If you have already paid or shared details, tell your bank straight away.",
        "Report the message through the routes listed below.",
    ]


_CROSS_FEATURE_ALERT = (
    "This budget has little room for a loss, and the message you checked shows "
    "several known warning signs. A mistaken payment would be hard to absorb. "
    "Pause before sending money, check through a route you already trust, and "
    "tell your bank straight away if money has already been sent."
)


def generate_cross_feature_alert(
    row: pd.Series,
    scam_result: dict[str, Any] | None,
) -> str | None:
    """Return a combined alert when financial vulnerability meets a likely scam.

    Returns ``None`` when either condition is absent, so callers can show the
    alert only when both signals are present at once.
    """
    financial_risk_band = str(_value(row, "risk_band", ""))
    scam_risk_band = str(scam_result.get("risk_band", "")) if scam_result else ""

    if (
        financial_risk_band in {"Vulnerable", "Critical"}
        and scam_risk_band in ELEVATED_SCAM_BANDS
    ):
        return _CROSS_FEATURE_ALERT

    return None


def generate_combined_action_plan(
    row: pd.Series,
    scam_result: dict[str, Any] | None = None,
) -> ActionPlan:
    """Create a grouped educational action plan from budget and scam-check signals."""

    graded = _graded_financial_actions(row)
    urgent_actions = [text for urgency, text in graded if urgency == "urgent"]
    medium_term_actions = [text for urgency, text in graded if urgency == "medium"]
    positive_actions: list[str] = []

    scam_risk_band = str(scam_result.get("risk_band", "")) if scam_result else ""
    # A message with few or no warning signs adds nothing to the budget plan;
    # the message check carries its own caution.
    if scam_result and scam_risk_band in ELEVATED_SCAM_BANDS:
        urgent_actions.extend(generate_scam_actions(scam_result))

    runway_months = float(_value(row, "emergency_runway_months", 0))
    monthly_surplus = float(_value(row, "monthly_surplus", 0))
    debt_score = part_score(row, "debt_service_score")
    has_income = (
        float(_value(row, "monthly_income", 0)) > 0 or "monthly_income" not in row
    )

    if runway_months >= RUNWAY_MINIMUM_MONTHS:
        positive_actions.append(
            f"Savings cover about {min(runway_months, 24):.1f} months of "
            "essential costs, above the three months MoneyHelper suggests as a "
            "starting point."
        )
    if monthly_surplus > 0:
        positive_actions.append(
            f"About £{monthly_surplus:,.0f} is left each month after all "
            "spending and repayments."
        )
    if debt_score >= 75 and has_income:
        positive_actions.append("Debt repayments take a small share of income.")
    if not graded:
        positive_actions.append(_MAINTAIN)

    return {
        "urgent_actions": urgent_actions,
        "medium_term_actions": medium_term_actions,
        "positive_actions": positive_actions,
        "support_links": get_relevant_support_links(row, scam_result),
        "disclaimer": DISCLAIMER,
    }
