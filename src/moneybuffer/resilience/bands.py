"""Bands for MoneyBuffer UK resilience scores, and the thresholds behind them.

Every page, the action plan and the report read their thresholds from here, so
that a tile, a prompt and the score cannot disagree about what counts as weak.
"""

from __future__ import annotations

# Bands in descending order with the lowest score that earns each.
BAND_THRESHOLDS: tuple[tuple[str, float], ...] = (
    ("Stable", 75.0),
    ("Watch", 55.0),
    ("Vulnerable", 35.0),
    ("Critical", 0.0),
)
RISK_BANDS: tuple[str, ...] = tuple(name for name, _ in BAND_THRESHOLDS)

# What a reader sees for each band. The internal names stay as they are for the
# API and for saved data; pages and reports show these.
BAND_LABELS: dict[str, str] = {
    "Stable": "Stable",
    "Watch": "Fair",
    "Vulnerable": "Stretched",
    "Critical": "Under strain",
}
BAND_HEADLINES: dict[str, str] = {
    "Stable": "This budget has room to absorb a shock.",
    "Watch": "This budget works month to month, with limited room for a shock.",
    "Vulnerable": "This budget would struggle to absorb a shock.",
    "Critical": "This budget is under strain now.",
}

# MoneyHelper's rule of thumb is three months of essential outgoings in
# savings you can reach at once, with six months as a fuller cushion.
RUNWAY_MINIMUM_MONTHS = 3.0
RUNWAY_TARGET_MONTHS = 6.0
RUNWAY_SOURCE_NAME = "MoneyHelper: Emergency savings, how much is enough?"
RUNWAY_SOURCE_URL = (
    "https://www.moneyhelper.org.uk/en/savings/types-of-savings/"
    "emergency-savings-how-much-is-enough"
)

# The same cut-offs grade each part of the score on its own 0-100 scale.
PART_STATUSES: tuple[tuple[str, float], ...] = (
    ("Strong", 75.0),
    ("Fair", 55.0),
    ("Weak", 35.0),
    ("Very weak", 0.0),
)
WEAK_PART_SCORE = 55.0
VERY_WEAK_PART_SCORE = 35.0


def assign_risk_band(score: float) -> str:
    """Assign a plain-English band from a 0-100 resilience score."""

    for name, minimum in BAND_THRESHOLDS:
        if score >= minimum:
            return name
    return BAND_THRESHOLDS[-1][0]


def band_label(band: str) -> str:
    """Return the wording shown to a reader for an internal band name."""

    return BAND_LABELS.get(band, band)


def part_status(sub_score: float) -> str:
    """Grade one part of the score: Strong, Fair, Weak or Very weak."""

    for name, minimum in PART_STATUSES:
        if sub_score >= minimum:
            return name
    return PART_STATUSES[-1][0]


def band_cap_reason(band: str, runway_months: float, monthly_surplus: float) -> str:
    """Say why a score in the Stable range is shown as Watch, or return ``""``.

    The weighted score lets a strong part offset a weak one. Two weaknesses are
    not offset: spending more than comes in each month, and savings below the
    three-month minimum. Either one holds the band at Watch.
    """

    if band != "Stable":
        return ""
    if monthly_surplus < 0:
        return (
            "Spending is higher than income each month, so the rating is held at Fair."
        )
    if runway_months < RUNWAY_MINIMUM_MONTHS:
        return (
            "Savings cover less than three months of essential costs, so the "
            "rating is held at Fair."
        )
    return ""


def cap_risk_band(band: str, runway_months: float, monthly_surplus: float) -> str:
    """Return the band after the two caps described in ``band_cap_reason``."""

    return "Watch" if band_cap_reason(band, runway_months, monthly_surplus) else band
