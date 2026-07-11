"""Shared data, formatting, and input helpers used across every page."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from moneybuffer.data_generation.households import generate_households  # noqa: E402
from moneybuffer.data_generation.scam_messages import (  # noqa: E402
    generate_scam_messages,
)
from moneybuffer.resilience.features import (  # noqa: E402
    calculate_resilience_features,
)
from moneybuffer.resilience.score import calculate_resilience_score  # noqa: E402
from moneybuffer.scams.ml_model import (  # noqa: E402
    predict_scam_ml,
    train_scam_classifier,
)
from moneybuffer.validation.input_validation import (  # noqa: E402
    FIELD_BOUNDS,
    household_csv_template,
    parse_household_csv,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

HOUSEHOLD_TYPES = [
    "Stable Household",
    "Payday Pressure",
    "High Debt Burden",
    "Irregular Income Worker",
    "Low Savings Renter",
    "Mortgage Rate Shock Household",
]

FIELD_LABELS = {
    "monthly_income": "Monthly income",
    "rent_or_mortgage": "Rent or mortgage",
    "council_tax": "Council tax",
    "energy_bill": "Energy bill",
    "water_bill": "Water bill",
    "broadband_phone": "Broadband and phone",
    "groceries": "Groceries",
    "transport": "Transport",
    "insurance": "Insurance",
    "subscriptions": "Subscriptions",
    "discretionary_spending": "Discretionary spending",
    "debt_repayments": "Debt repayments",
    "savings_balance": "Savings balance",
    "overdraft_balance": "Overdraft balance",
    "credit_card_balance": "Credit card balance",
}

_INPUT_GROUPS: list[tuple[str, list[str]]] = [
    ("Income", ["monthly_income"]),
    (
        "Housing & bills",
        [
            "rent_or_mortgage",
            "council_tax",
            "energy_bill",
            "water_bill",
            "broadband_phone",
        ],
    ),
    (
        "Living costs",
        [
            "groceries",
            "transport",
            "insurance",
            "subscriptions",
            "discretionary_spending",
        ],
    ),
    (
        "Debts & savings",
        [
            "debt_repayments",
            "savings_balance",
            "overdraft_balance",
            "credit_card_balance",
        ],
    ),
]

DISCLAIMER_BODY = (
    "MoneyBuffer UK does not provide regulated financial advice, "
    "debt advice, investment advice, credit broking, insurance advice, "
    "or personalised product recommendations. It is not a lending tool "
    "and not a guaranteed scam detector."
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


@st.cache_data
def load_demo_households() -> pd.DataFrame:
    """Load one deterministic demo household for each archetype."""
    synthetic_dir = PROJECT_ROOT / "data" / "synthetic"
    households_path = synthetic_dir / "households.csv"
    scam_messages_path = synthetic_dir / "scam_messages.csv"

    synthetic_dir.mkdir(parents=True, exist_ok=True)
    if not households_path.exists():
        generate_households(n=120, seed=42).to_csv(households_path, index=False)
    if not scam_messages_path.exists():
        generate_scam_messages().to_csv(scam_messages_path, index=False)

    households = pd.read_csv(households_path)
    return (
        households.sort_values("household_id")
        .groupby("household_type", as_index=False)
        .first()
    )


@st.cache_resource
def load_scam_ml_model():
    """Train the optional experimental scam classifier once per session."""
    return train_scam_classifier()


def try_predict_scam_ml(message: str) -> tuple[dict[str, Any] | None, str | None]:
    """Return optional ML output without blocking the rule-based check."""
    try:
        return predict_scam_ml(message, load_scam_ml_model()), None
    except Exception as exc:  # pragma: no cover
        return None, str(exc)


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def money(value: float) -> str:
    return f"£{value:,.0f}"


def percent(value: float) -> str:
    return f"{value:.0%}"


# ---------------------------------------------------------------------------
# Household input helpers
# ---------------------------------------------------------------------------


def selected_household_row(households: pd.DataFrame, household_type: str) -> pd.Series:
    return households.loc[households["household_type"] == household_type].iloc[0].copy()


def uploaded_household_row() -> pd.Series | None:
    """Render the CSV upload UI and return a parsed household row, if any.

    Returns ``None`` when no file has been uploaded, or when the uploaded
    file could not be parsed (in which case errors are already shown).
    """
    with st.expander("Upload your own budget (optional)", expanded=False):
        st.caption(
            "Upload your own monthly budget as a CSV instead of using a demo "
            "household. The file is processed only for this session and is "
            "never stored."
        )
        st.download_button(
            "Download CSV template",
            household_csv_template(),
            file_name="moneybuffer_budget_template.csv",
            mime="text/csv",
        )
        uploaded_file = st.file_uploader(
            "Upload budget CSV",
            type=["csv"],
            label_visibility="collapsed",
        )
        if uploaded_file is None:
            return None

        row, messages = parse_household_csv(uploaded_file)
        if row is None:
            for message in messages:
                st.error(message)
            return None

        st.success("Your budget was loaded from the uploaded CSV.")
        for message in messages:
            st.warning(message)
        row["household_type"] = "Your uploaded household"
        return row


def editable_household(row: pd.Series, enabled: bool) -> pd.Series:
    """Return edited household row using inline grouped inputs."""
    if not enabled:
        return row

    edited = row.copy()
    with st.expander("Edit my numbers", expanded=True):
        for group_label, fields in _INPUT_GROUPS:
            st.caption(group_label)
            cols = st.columns(len(fields))
            for i, field in enumerate(fields):
                _, field_max = FIELD_BOUNDS[field]
                with cols[i]:
                    edited[field] = st.number_input(
                        FIELD_LABELS[field],
                        min_value=0.0,
                        max_value=float(field_max),
                        value=min(float(row[field]), float(field_max)),
                        step=25.0,
                        format="%.2f",
                        key=f"edit_{field}",
                    )
    return edited


def row_to_frame(row: pd.Series) -> pd.DataFrame:
    return pd.DataFrame([row.to_dict()])


# ---------------------------------------------------------------------------
# Household context — resolved once per rerun, shared across every page via
# st.session_state so editing on the Overview page carries through to the
# other pages without needing to thread arguments through st.Page callables.
# ---------------------------------------------------------------------------


def resolve_household_selection() -> tuple[str, bool, pd.Series]:
    """Render the sidebar household selector/upload and return the base row.

    Returns ``(label, is_uploaded, base_row)``. ``base_row`` is the raw
    (unscored, unedited) household — the Overview page applies any manual
    edits on top of this via ``editable_household`` and persists the result
    to session state for other pages to pick up.
    """
    demo_households = load_demo_households()
    custom_row = uploaded_household_row()
    if custom_row is not None:
        return "Your uploaded household", True, custom_row

    selected_type = st.selectbox(
        "Household", HOUSEHOLD_TYPES, label_visibility="collapsed"
    )
    return selected_type, False, selected_household_row(demo_households, selected_type)


def current_scored_row(base_row: pd.Series, label: str) -> pd.Series:
    """Return the scored row, applying any persisted manual edits.

    A manual edit made on the Overview page is only applied here if it was
    made for the *same* household selection — switching households resets
    to that household's defaults rather than silently reapplying stale
    edited values from a different profile.
    """
    override = st.session_state.get("mb_household_override")
    if override is not None and override.get("label") == label:
        row = pd.Series(override["values"])
    else:
        row = base_row
    scored_df = calculate_resilience_score(
        calculate_resilience_features(row_to_frame(row))
    )
    return scored_df.iloc[0]


def persist_household_edit(label: str, row: pd.Series) -> None:
    """Persist a manual edit so other pages pick it up for this household."""
    st.session_state["mb_household_override"] = {
        "label": label,
        "values": row.to_dict(),
    }


def clear_household_edit() -> None:
    st.session_state.pop("mb_household_override", None)


# ---------------------------------------------------------------------------
# Text report builder
# ---------------------------------------------------------------------------


def build_text_report(
    scored_row: pd.Series,
    action_plan: dict[str, Any],
    scam_result: dict[str, Any] | None,
    stress_test_result: dict[str, Any] | None = None,
) -> str:
    """Return a plain-text summary report for download."""
    lines = [
        "MoneyBuffer UK educational prototype report",
        "",
        DISCLAIMER_BODY,
        "",
        "Financial health snapshot",
        f"- Resilience score: {scored_row['resilience_score']:.1f}/100",
        f"- Risk band: {scored_row['risk_band']}",
        f"- Emergency runway: {scored_row['emergency_runway_months']:.1f} months",
        f"- Monthly surplus: {money(float(scored_row['monthly_surplus']))}",
    ]
    if stress_test_result:
        lines += [
            "",
            "Stress test snapshot",
            f"- Scenario: {stress_test_result['scenario_label']}",
            f"- Score change: {stress_test_result['score_change']:+.1f} pts",
            f"- Surplus change: {money(stress_test_result['surplus_change'])}",
            f"- Runway change: {stress_test_result['runway_change']:+.1f} months",
        ]
    lines += [
        "",
        "Urgent actions",
        *[f"- {a}" for a in action_plan["urgent_actions"]],
        "",
        "Medium-term actions",
        *[f"- {a}" for a in action_plan["medium_term_actions"]],
        "",
        "Positive actions",
        *[f"- {a}" for a in action_plan["positive_actions"]],
    ]
    support_links = action_plan.get("support_links", [])
    if support_links:
        lines += ["", "Official support resources"] + [
            f"- {lnk['name']}: {lnk['url']} ({lnk['use_case']})"
            for lnk in support_links
        ]
    if scam_result:
        lines += [
            "",
            "Scam checker snapshot",
            f"- Risk score: {scam_result['risk_score']}/100",
            f"- Risk band: {scam_result['risk_band']}",
            f"- Scam type: {scam_result['scam_type']}",
            f"- Recommended action: {scam_result['recommended_action']}",
        ]
    return "\n".join(lines)
