"""Plain-text summary of a MoneyBuffer UK result, for download."""

from __future__ import annotations

from typing import Any

import pandas as pd

from moneybuffer.recommendations.support_links import (
    ELEVATED_SCAM_BANDS,
    SCAM_REPORTING_STEPS,
)
from moneybuffer.resilience.bands import band_label
from moneybuffer.resilience.explanations import describe_score_parts

DISCLAIMER = (
    "MoneyBuffer UK is an educational tool. It does not give regulated financial "
    "advice, debt advice or investment advice, it is not a credit score, and its "
    "message check cannot confirm that a message is genuine."
)


def _section(title: str, lines: list[str]) -> list[str]:
    return ["", title, *[f"- {line}" for line in lines]] if lines else []


def build_text_report(
    scored_row: pd.Series,
    action_plan: dict[str, Any],
    scam_result: dict[str, Any] | None = None,
    stress_summary: dict[str, Any] | None = None,
) -> str:
    """Return a plain-text summary of the score, stress test and next steps."""

    lines = [
        "MoneyBuffer UK: your money resilience summary",
        "",
        DISCLAIMER,
        "",
        "Your result",
        f"- Resilience score: {float(scored_row['resilience_score']):.0f} out of 100",
        f"- Rating: {band_label(str(scored_row['risk_band']))}",
    ]
    cap_reason = str(scored_row.get("band_cap_reason", ""))
    if cap_reason:
        lines.append(f"- {cap_reason}")

    lines += _section(
        "What is behind the score",
        [
            f"{part['label']}: {part['measure']} ({part['status']}, "
            f"{part['points']:.0f} of {part['max_points']:.0f} points)"
            for part in describe_score_parts(scored_row)
        ],
    )

    if stress_summary:
        stress_lines = [
            f"Scenario: {stress_summary['label']}",
            f"Score: {stress_summary['baseline_score']:.0f} now, "
            f"{stress_summary['stressed_score']:.0f} in the scenario",
            f"Rating: {band_label(stress_summary['baseline_band'])} now, "
            f"{band_label(stress_summary['stressed_band'])} in the scenario",
        ]
        shortfall = float(stress_summary.get("unfunded_shortfall", 0.0))
        if shortfall > 0:
            stress_lines.append(
                f"Savings would not cover it: about £{shortfall:,.0f} would have "
                "to be borrowed or left unpaid"
            )
        lines += _section("Stress test", stress_lines)

    lines += _section("Look at first", list(action_plan.get("urgent_actions", [])))
    lines += _section(
        "Worth doing soon", list(action_plan.get("medium_term_actions", []))
    )
    lines += _section("Going well", list(action_plan.get("positive_actions", [])))

    if scam_result:
        scam_lines = [
            f"Result: {scam_result.get('risk_band', 'Unknown')}",
            f"Looks like: {scam_result.get('scam_type', 'Not recognised')}",
            f"What to do: {scam_result.get('recommended_action', '')}",
        ]
        lines += _section("Message check", scam_lines)
        if str(scam_result.get("risk_band", "")) in ELEVATED_SCAM_BANDS:
            lines += _section(
                "How to check and report it",
                [f"{title}. {detail}" for title, detail in SCAM_REPORTING_STEPS],
            )

    lines += _section(
        "Free UK help",
        [
            f"{link['name']}: {link['url']}"
            + (f" or {link['phone']}" if "phone" in link else "")
            + f" ({link['use_case']})"
            for link in action_plan.get("support_links", [])
        ],
    )
    return "\n".join(lines) + "\n"
