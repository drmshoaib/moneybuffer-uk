"""Regression test for the scam checker against the independent validation set.

See docs/scam_checker_validation.md for the full methodology and findings.
The bar asserted here is the *measured baseline* (recall is genuinely low),
not an aspirational target — this test exists to catch regressions in either
direction, not to claim the checker is more accurate than it is.
"""

from __future__ import annotations

from moneybuffer.scams.classifier import calculate_scam_risk_score
from moneybuffer.scams.validation_set import VALIDATION_MESSAGES

FLAGGED_BANDS = {"Medium", "High", "Severe"}


def _score(message: str) -> str:
    return str(calculate_scam_risk_score(message)["risk_band"])


def test_validation_set_has_both_classes() -> None:
    scam_count = sum(1 for _, is_scam, _ in VALIDATION_MESSAGES if is_scam)
    legit_count = len(VALIDATION_MESSAGES) - scam_count
    assert scam_count >= 15
    assert legit_count >= 15


def test_recall_matches_measured_baseline() -> None:
    scam_messages = [m for m, is_scam, _ in VALIDATION_MESSAGES if is_scam]
    flagged = sum(1 for m in scam_messages if _score(m) in FLAGGED_BANDS)
    recall = flagged / len(scam_messages)

    # Measured baseline is ~22%. Allow a little headroom either side so a
    # single incidental rule tweak doesn't flake the suite, but a large drop
    # (regression) or a large unexplained jump (likely overfit to this exact
    # set) should be investigated and docs/scam_checker_validation.md updated.
    assert 0.15 <= recall <= 0.60, (
        f"Recall {recall:.2%} moved well outside the documented baseline "
        "(~22%) — update docs/scam_checker_validation.md if this is an "
        "intentional rule change."
    )


def test_false_positive_rate_matches_measured_baseline() -> None:
    legit_messages = [m for m, is_scam, _ in VALIDATION_MESSAGES if not is_scam]
    flagged = sum(1 for m in legit_messages if _score(m) in FLAGGED_BANDS)
    false_positive_rate = flagged / len(legit_messages)

    assert false_positive_rate <= 0.25, (
        f"False-positive rate {false_positive_rate:.2%} exceeds the "
        "documented baseline (~10%) by a wide margin — investigate before "
        "shipping."
    )


def test_no_scam_message_is_scored_as_high_confidence_legitimate() -> None:
    """Sanity check: scam messages should never receive a risk_score of 0
    silently mislabelled as clearly safe with no red flags recorded at all
    for every category — a total blank slate across the whole set would
    indicate the rule engine failed to load rather than a coverage gap."""
    scam_messages = [m for m, is_scam, _ in VALIDATION_MESSAGES if is_scam]
    any_flag_detected = any(
        calculate_scam_risk_score(m)["red_flags"] for m in scam_messages
    )
    assert any_flag_detected
