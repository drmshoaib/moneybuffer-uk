"""Bill and one-off expense shock scenarios."""

from __future__ import annotations

import pandas as pd


def draw_on_savings(df: pd.DataFrame, amount: pd.Series | float) -> pd.DataFrame:
    """Take an amount out of savings in place, borrowing whatever savings cannot cover.

    A cost does not disappear when savings run out. The part savings cannot
    meet is recorded in ``unfunded_shortfall`` and added to the credit card
    balance, on the assumption that it is borrowed.
    """

    savings = df["savings_balance"].astype(float)
    shortfall = (amount - savings).clip(lower=0)
    df["savings_balance"] = (savings - amount).clip(lower=0)
    df["credit_card_balance"] = df["credit_card_balance"].astype(float) + shortfall
    earlier = df["unfunded_shortfall"] if "unfunded_shortfall" in df.columns else 0.0
    df["unfunded_shortfall"] = earlier + shortfall
    return df


def apply_bill_shock(
    df: pd.DataFrame,
    column: str,
    pct_increase: float | None = None,
    amount_increase: float | None = None,
) -> pd.DataFrame:
    """Increase a recurring household bill by percentage, amount, or both."""

    if column not in df.columns:
        raise ValueError(f"Column not found in household dataframe: {column}")
    if pct_increase is None and amount_increase is None:
        raise ValueError("Provide pct_increase, amount_increase, or both")
    if pct_increase is not None and pct_increase < 0:
        raise ValueError("pct_increase must be non-negative")
    if amount_increase is not None and amount_increase < 0:
        raise ValueError("amount_increase must be non-negative")

    stressed = df.copy()
    if pct_increase is not None:
        stressed[column] = stressed[column] * (1 + pct_increase)
    if amount_increase is not None:
        stressed[column] = stressed[column] + amount_increase
    return stressed


def apply_unexpected_expense(df: pd.DataFrame, amount: float) -> pd.DataFrame:
    """Apply a one-off expense to savings, borrowing any part they cannot cover."""

    if amount < 0:
        raise ValueError("amount must be non-negative")

    return draw_on_savings(df.copy(), float(amount))
