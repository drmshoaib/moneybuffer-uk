"""Overview page — hero score, key indicators, spending breakdown."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from moneybuffer.resilience.explanations import (
    estimate_improvement_to_next_band,
    explain_score,
)
from moneybuffer.ui import (
    context_strip_html,
    driver_bars_html,
    explain_bullets_html,
    hint_html,
    kpi_grid_html,
    kpi_tile_html,
    page_title,
    palette,
    ring_hero_html,
    spending_donut_chart,
    spending_rank_row_html,
    zone_label,
)
from moneybuffer.validation.input_validation import validate_household_inputs
from shared import clear_household_edit, editable_household, persist_household_edit


def _band_for(value: float, good: float, bad: float, higher_is_better: bool) -> str:
    if higher_is_better:
        if value >= good:
            return "Stable"
        if value >= bad:
            return "Watch"
        return "Vulnerable"
    if value <= good:
        return "Stable"
    if value <= bad:
        return "Watch"
    return "Vulnerable"


def render() -> None:
    label = st.session_state["mb_label"]
    scored_row = pd.Series(st.session_state["mb_scored_row_dict"])

    st.markdown(
        context_strip_html(
            label, float(scored_row["resilience_score"]), str(scored_row["risk_band"])
        ),
        unsafe_allow_html=True,
    )
    page_title(
        "Overview",
        "Educational resilience snapshot for the selected household. "
        "Not financial advice — see Learn & Disclosures.",
    )

    band = str(scored_row["risk_band"])
    runway = float(scored_row["emergency_runway_months"])
    surplus = float(scored_row["monthly_surplus"])
    dsr = float(scored_row["debt_service_ratio"])
    esr = float(scored_row["essential_spending_ratio"])
    cashflow_word = "positive" if surplus >= 0 else "negative"
    narrative = (
        f"This household's position is currently rated <strong>{band.lower()}</strong>. "
        f"Emergency savings could cover {runway:.1f} month"
        f"{'s' if runway != 1 else ''} of essential spending, and monthly cashflow "
        f"is {cashflow_word} by £{abs(surplus):,.0f} after all commitments. "
        f"Debt takes up {dsr:.0%} of income, with essentials at {esr:.0%} of spending."
    )
    st.markdown(ring_hero_html(scored_row, narrative), unsafe_allow_html=True)

    manual_edit = st.checkbox("Edit my numbers", value=False)
    household_row = editable_household(scored_row, manual_edit)
    if manual_edit:
        persist_household_edit(label, household_row)
    else:
        clear_household_edit()

    input_warnings = validate_household_inputs(scored_row)
    if input_warnings:
        with st.expander(f"Input notices ({len(input_warnings)})", expanded=False):
            for w in input_warnings:
                st.warning(w)

    zone_label("Key indicators")
    tiles = [
        kpi_tile_html(
            "Emergency runway",
            f"{runway:.1f} mo",
            "Target: 6 months",
            _band_for(runway, 6.0, 3.0, higher_is_better=True),
        ),
        kpi_tile_html(
            "Monthly surplus",
            f"£{surplus:,.0f}",
            "After all commitments",
            _band_for(surplus, 200.0, 0.0, higher_is_better=True),
        ),
        kpi_tile_html(
            "Debt service ratio",
            f"{dsr:.0%}",
            "Of monthly income",
            _band_for(dsr, 0.10, 0.30, higher_is_better=False),
        ),
        kpi_tile_html(
            "Essential spending",
            f"{esr:.0%}",
            "Recommended: under 45%",
            _band_for(esr, 0.45, 0.75, higher_is_better=False),
        ),
    ]
    st.markdown(kpi_grid_html(tiles), unsafe_allow_html=True)

    zone_label("Spending breakdown")
    col_donut, col_rank = st.columns([2, 3])
    with col_donut:
        st.plotly_chart(
            spending_donut_chart(scored_row),
            theme=None,
            config={"displayModeBar": False},
        )
    with col_rank:
        essentials = float(scored_row["essential_spending"])
        discretionary = float(scored_row["discretionary_spending"]) + float(
            scored_row["subscriptions"]
        )
        debt = float(scored_row["debt_repayments"])
        total = essentials + discretionary + debt or 1.0
        p = palette()
        rows = (
            spending_rank_row_html(
                "Essentials", essentials, essentials / total, p["ink_muted"]
            )
            + spending_rank_row_html(
                "Discretionary", discretionary, discretionary / total, p["gold"]
            )
            + spending_rank_row_html("Debt", debt, debt / total, p["critical"])
        )
        st.markdown(rows, unsafe_allow_html=True)

    zone_label("Score drivers")
    st.markdown(driver_bars_html(scored_row), unsafe_allow_html=True)
    st.markdown(explain_bullets_html(explain_score(scored_row)), unsafe_allow_html=True)
    st.markdown(
        hint_html(estimate_improvement_to_next_band(scored_row)), unsafe_allow_html=True
    )
