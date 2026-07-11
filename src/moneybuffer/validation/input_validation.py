"""Household input validation for MoneyBuffer UK.

Provides sensible field bounds and a function that returns plain-English
warning strings for inputs that may produce misleading outputs.  Warnings
are advisory only — callers should display them but not block execution.
"""

from __future__ import annotations

from typing import IO

import pandas as pd

# ---------------------------------------------------------------------------
# Field bounds — (min, max) in whole GBP per month unless noted.
# Savings and credit balances are totals, not monthly flows.
# ---------------------------------------------------------------------------

FIELD_BOUNDS: dict[str, tuple[int, int]] = {
    "monthly_income": (0, 20_000),
    "rent_or_mortgage": (0, 10_000),
    "council_tax": (0, 1_000),
    "energy_bill": (0, 1_000),
    "water_bill": (0, 500),
    "broadband_phone": (0, 500),
    "groceries": (0, 3_000),
    "transport": (0, 2_000),
    "insurance": (0, 2_000),
    "subscriptions": (0, 1_000),
    "discretionary_spending": (0, 5_000),
    "debt_repayments": (0, 10_000),
    "savings_balance": (0, 250_000),
    "overdraft_balance": (0, 10_000),
    "credit_card_balance": (0, 50_000),
}

_ESSENTIAL_FIELDS = (
    "rent_or_mortgage",
    "council_tax",
    "energy_bill",
    "water_bill",
    "broadband_phone",
    "groceries",
    "transport",
    "insurance",
)


def _get(row: pd.Series, key: str, default: float = 0.0) -> float:
    """Return a float from a Series, falling back to *default* if absent."""
    return float(row[key]) if key in row.index else default


def validate_household_inputs(row: pd.Series) -> list[str]:
    """Return a list of plain-English warnings for inputs that may mislead.

    Works on both raw household rows and scored rows (which already carry
    derived features such as ``essential_spending`` and ``monthly_surplus``).
    Pre-computed values are preferred where available so warnings stay
    consistent with the metrics shown in the app.

    Returns an empty list when no concerns are identified.
    """
    warnings: list[str] = []

    income = _get(row, "monthly_income")
    savings = _get(row, "savings_balance")
    debt_repayments = _get(row, "debt_repayments")

    # Use pre-computed derived values when present (scored row), otherwise
    # compute inline so the validation module has no scoring dependency.
    if "essential_spending" in row.index:
        essential_spending = _get(row, "essential_spending")
    else:
        essential_spending = sum(_get(row, f) for f in _ESSENTIAL_FIELDS)

    if "monthly_surplus" in row.index:
        monthly_surplus = _get(row, "monthly_surplus")
    else:
        subs = _get(row, "subscriptions")
        discr = _get(row, "discretionary_spending")
        monthly_surplus = income - essential_spending - subs - discr - debt_repayments

    if "debt_service_ratio" in row.index and income > 0:
        debt_service_ratio = _get(row, "debt_service_ratio")
    else:
        debt_service_ratio = debt_repayments / income if income > 0 else 0.0

    # --- Warning checks ---

    if income == 0:
        warnings.append(
            "Monthly income is zero. Ratio-based metrics such as the debt service "
            "ratio and essential spending ratio will not be meaningful."
        )

    if income > 0 and essential_spending > income:
        warnings.append(
            f"Essential spending (GBP {essential_spending:,.0f}) exceeds monthly "
            f"income (GBP {income:,.0f}). This implies a deficit on essential costs "
            "alone, before discretionary spending or debt repayments are counted."
        )

    if income > 0 and debt_service_ratio > 0.40:
        warnings.append(
            f"Debt repayments are approximately {debt_service_ratio:.0%} of monthly "
            "income. This is above the 40% threshold commonly used to indicate "
            "significant debt pressure."
        )

    if savings == 0:
        warnings.append(
            "Savings balance is zero. Emergency runway is zero, leaving no buffer "
            "for an unexpected bill or income disruption."
        )

    if monthly_surplus < 0:
        warnings.append(
            f"Current inputs imply a negative monthly cashflow of approximately "
            f"GBP {abs(monthly_surplus):,.0f}. Total spending and commitments "
            "exceed income in this scenario."
        )

    return warnings


# ---------------------------------------------------------------------------
# CSV upload — lets a user bring their own monthly budget instead of picking
# a demo archetype. Kept dependency-free of resilience/scoring modules so
# validation stays a standalone, easily-testable layer.
# ---------------------------------------------------------------------------

_TEMPLATE_EXAMPLE_VALUES: dict[str, float] = {
    "monthly_income": 2_800,
    "rent_or_mortgage": 950,
    "council_tax": 150,
    "energy_bill": 140,
    "water_bill": 35,
    "broadband_phone": 45,
    "groceries": 380,
    "transport": 150,
    "insurance": 70,
    "subscriptions": 30,
    "discretionary_spending": 220,
    "debt_repayments": 150,
    "savings_balance": 1_200,
    "overdraft_balance": 0,
    "credit_card_balance": 400,
}


def household_csv_template() -> str:
    """Return an example one-row CSV (as text) in the expected upload format."""
    return pd.DataFrame([_TEMPLATE_EXAMPLE_VALUES]).to_csv(index=False)


def parse_household_csv(
    file_obj: IO[bytes] | IO[str] | str,
) -> tuple[pd.Series | None, list[str]]:
    """Parse an uploaded household budget CSV into a single validated row.

    Expects one data row with columns matching the ``FIELD_BOUNDS`` keys
    (plain monthly GBP amounts, or a total balance for savings, overdraft,
    and credit card fields). Only the first data row is used.

    Returns ``(row, messages)``. ``row`` is ``None`` when the file could not
    be parsed at all, in which case every entry in ``messages`` is a blocking
    error. When ``row`` is not ``None``, ``messages`` holds non-blocking
    notices (e.g. values clipped to expected bounds, extra rows ignored) and
    may be empty. Values are always numeric and clipped to ``FIELD_BOUNDS``
    in the returned row.
    """
    try:
        frame = pd.read_csv(file_obj)
    except Exception as exc:  # noqa: BLE001 - surface any parse failure to the caller
        return None, [f"Could not read the file as CSV: {exc}"]

    if frame.empty:
        return None, ["The uploaded CSV has no data rows."]

    missing = [field for field in FIELD_BOUNDS if field not in frame.columns]
    if missing:
        return None, [
            "The uploaded CSV is missing required column(s): "
            + ", ".join(missing)
            + ". Download the template for the expected format."
        ]

    notices: list[str] = []
    if len(frame) > 1:
        notices.append(
            f"The uploaded CSV has {len(frame)} rows; only the first row is used."
        )

    raw_row = frame.iloc[0]
    parsed: dict[str, float] = {}
    for field, (field_min, field_max) in FIELD_BOUNDS.items():
        try:
            value = float(raw_row[field])
        except (TypeError, ValueError):
            return None, [
                f"Column '{field}' must be numeric (found {raw_row[field]!r})."
            ]
        if value != value:  # NaN check (NaN is the only float that != itself)
            return None, [f"Column '{field}' is missing a value in the first row."]
        clipped = min(max(value, float(field_min)), float(field_max))
        if clipped != value:
            notices.append(
                f"'{field}' value {value:,.0f} was outside the expected range "
                f"({field_min:,}-{field_max:,}) and has been clipped to "
                f"{clipped:,.0f}."
            )
        parsed[field] = clipped

    return pd.Series(parsed), notices


__all__ = [
    "FIELD_BOUNDS",
    "household_csv_template",
    "parse_household_csv",
    "validate_household_inputs",
]
