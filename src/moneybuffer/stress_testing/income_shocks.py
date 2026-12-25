"""Income shock scenarios for household stress testing."""

from __future__ import annotations

import pandas as pd

from moneybuffer.stress_testing.bill_shocks import draw_on_savings


def apply_income_shock(
    df: pd.DataFrame,
    pct_drop: float,
    duration_months: int = 1,
) -> pd.DataFrame:
    """Reduce monthly income and draw the shortfall from savings for the duration.

    Once savings are used up the remaining shortfall is treated as borrowing;
    see ``draw_on_savings``.
    """

    if pct_drop < 0 or pct_drop > 1:
        raise ValueError("pct_drop must be between 0 and 1")
    if duration_months <= 0:
        raise ValueError("duration_months must be greater than 0")

    stressed = df.copy()
    original_income = stressed["monthly_income"].astype(float)
    original_savings = stressed["savings_balance"].astype(float)
    stressed["monthly_income"] = original_income * (1 - pct_drop)

    recurring_spending = (
        stressed["rent_or_mortgage"]
        + stressed["council_tax"]
        + stressed["energy_bill"]
        + stressed["water_bill"]
        + stressed["broadband_phone"]
        + stressed["groceries"]
        + stressed["transport"]
        + stressed["insurance"]
        + stressed["subscriptions"]
        + stressed["discretionary_spending"]
        + stressed["debt_repayments"]
    )
    stressed_surplus = stressed["monthly_income"] - recurring_spending
    total_drawdown = (-stressed_surplus.clip(upper=0)) * duration_months
    draw_on_savings(stressed, total_drawdown)
    stressed["pre_shock_monthly_income"] = original_income
    stressed["pre_shock_savings_balance"] = original_savings
    stressed["trajectory_start_savings_balance"] = original_savings
    stressed["shock_duration_months"] = duration_months
    return stressed
