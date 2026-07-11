"""Stress Test page — bill shock simulator and savings runway projection."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from moneybuffer.resilience.features import calculate_resilience_features
from moneybuffer.resilience.score import calculate_resilience_score
from moneybuffer.stress_testing.scenario_engine import (
    apply_compound_scenario,
    compare_baseline_vs_stress,
    months_until_savings_depleted,
    run_scenario,
    simulate_runway_over_time,
)
from moneybuffer.ui import (
    band_comparison_html,
    comparison_cards_html,
    context_strip_html,
    page_title,
    runway_benchmark_chart,
    stress_dumbbell_chart,
    zone_label,
)
from shared import money, row_to_frame


def _scenario_controls(household_df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    scenario = st.selectbox(
        "Scenario",
        [
            "Income drop",
            "Rent/mortgage increase",
            "Energy bill increase",
            "Unexpected expense",
            "Debt/mortgage payment increase",
            "Compound Scenario",
        ],
    )

    if scenario == "Income drop":
        pct_drop = st.selectbox(
            "Income drop", [20, 40, 100], format_func=lambda x: f"{x}%"
        )
        duration_months = st.selectbox(
            "Shock duration",
            [1, 3, 6, 12],
            format_func=(lambda x: f"{x} month" if x == 1 else f"{x} months"),
        )
        return (
            run_scenario(
                household_df,
                "income_drop_pct",
                pct_drop=pct_drop / 100,
                duration_months=duration_months,
            ),
            f"Income drop of {pct_drop}% for {duration_months} month(s)",
        )

    if scenario == "Rent/mortgage increase":
        pct_increase = st.selectbox(
            "Rent or mortgage increase", [5, 10, 15], format_func=lambda x: f"{x}%"
        )
        return (
            run_scenario(
                household_df,
                "rent_or_mortgage_increase_pct",
                pct_increase=pct_increase / 100,
            ),
            f"Rent or mortgage increase of {pct_increase}%",
        )

    if scenario == "Energy bill increase":
        amount = st.selectbox("Monthly energy bill increase", [50, 100, 150])
        return (
            run_scenario(
                household_df, "energy_bill_increase_amount", amount_increase=amount
            ),
            f"Energy bill increase of {money(amount)}",
        )

    if scenario == "Unexpected expense":
        amount = st.selectbox(
            "One-off unexpected expense", [300, 500, 1000, 1500, 2000, 3000]
        )
        return (
            run_scenario(household_df, "unexpected_expense_amount", amount=amount),
            f"Unexpected expense of {money(amount)}",
        )

    if scenario == "Compound Scenario":
        st.caption(
            "Compound scenarios apply multiple shocks at once. "
            "Educational modelling only — not a forecast."
        )
        income_drop_pct = st.selectbox(
            "Income drop %", [0, 20, 40, 100], format_func=lambda x: f"{x}%"
        )
        rent_increase_pct = st.selectbox(
            "Rent/mortgage increase %", [0, 5, 10, 15], format_func=lambda x: f"{x}%"
        )
        energy_increase = st.selectbox("Energy bill increase", [0, 50, 100, 150])
        unexpected_expense = st.selectbox(
            "Unexpected expense", [0, 300, 500, 1000, 1500, 2000, 3000]
        )
        payment_increase = st.number_input(
            "Debt/mortgage payment increase", min_value=0.0, value=0.0, step=25.0
        )
        stressed = apply_compound_scenario(
            household_df,
            income_drop_pct=income_drop_pct / 100,
            rent_or_mortgage_increase_pct=rent_increase_pct / 100,
            energy_bill_increase_amount=energy_increase,
            unexpected_expense_amount=unexpected_expense,
            debt_payment_increase_amount=payment_increase,
        )
        return (
            stressed,
            (
                f"Compound: income -{income_drop_pct}%, rent +{rent_increase_pct}%, "
                f"energy +{money(energy_increase)}, "
                f"expense {money(unexpected_expense)}, "
                f"payments +{money(payment_increase)}"
            ),
        )

    amount = st.number_input(
        "Payment increase amount", min_value=0.0, value=150.0, step=25.0
    )
    target_label = st.radio(
        "Apply increase to",
        ["Debt repayments", "Mortgage/rent payment"],
        horizontal=True,
    )
    target = (
        "rent_or_mortgage"
        if target_label == "Mortgage/rent payment"
        else "debt_repayments"
    )
    return (
        run_scenario(
            household_df,
            "interest_rate_payment_increase_amount",
            amount_increase=amount,
            target=target,
        ),
        f"{target_label} increase of {money(amount)}",
    )


def render() -> None:
    label = st.session_state["mb_label"]
    scored_row = pd.Series(st.session_state["mb_scored_row_dict"])
    household_df = row_to_frame(scored_row)

    st.markdown(
        context_strip_html(
            label, float(scored_row["resilience_score"]), str(scored_row["risk_band"])
        ),
        unsafe_allow_html=True,
    )
    page_title(
        "Stress Test",
        "Apply a stress scenario and compare outcomes. Simplified educational "
        "modelling — not a forecast.",
    )

    col_controls, col_chart = st.columns([1, 2])
    with col_controls:
        stressed_df, scenario_label = _scenario_controls(household_df)
    comparison = compare_baseline_vs_stress(household_df, stressed_df).iloc[0]

    st.caption(f"Scenario: {scenario_label}")
    st.markdown(comparison_cards_html(comparison), unsafe_allow_html=True)
    st.markdown(
        band_comparison_html(
            str(comparison["baseline_band"]), str(comparison["stressed_band"])
        ),
        unsafe_allow_html=True,
    )

    with col_chart:
        chart_title = (
            "Baseline → Compound Scenario"
            if scenario_label.startswith("Compound")
            else "Baseline → Stressed"
        )
        st.plotly_chart(
            stress_dumbbell_chart(comparison, title=chart_title),
            theme=None,
            config={"displayModeBar": False},
        )

    stressed_scored_row = calculate_resilience_score(
        calculate_resilience_features(stressed_df)
    ).iloc[0]
    st.session_state["mb_stress_test_result"] = {
        "scenario_label": scenario_label,
        "baseline_score": float(comparison["baseline_score"]),
        "stressed_score": float(comparison["stressed_score"]),
        "score_change": float(comparison["score_change"]),
        "surplus_change": float(
            comparison["stressed_monthly_surplus"]
            - comparison["baseline_monthly_surplus"]
        ),
        "runway_change": float(
            comparison["stressed_runway_months"] - comparison["baseline_runway_months"]
        ),
    }

    zone_label("Savings runway projection")
    trajectory = simulate_runway_over_time(stressed_scored_row, duration_months=12)
    depletion_month = months_until_savings_depleted(stressed_scored_row, max_months=12)

    if depletion_month is None:
        st.success("Savings not depleted within 12 months in this scenario.")
    else:
        st.error(f"Savings depleted after {depletion_month} month(s).")

    st.plotly_chart(
        runway_benchmark_chart(
            trajectory, benchmark_months=6.0, depletion_month=depletion_month
        ),
        theme=None,
        config={"displayModeBar": False},
    )
