"""Regression test for the scam checker against the 38-message validation set.

IN-SAMPLE. The rules in ``scams/rules.py`` were rewritten with this set in
view, so the figures below show that the rules cover these messages. They do
not estimate accuracy on messages the rules have never seen. For that, see
``tests/test_scam_unseen.py``.

Measured on this set after the rewrite: 18 of 18 scams show a warning (14
"Strong", 4 "Several"), 0 of 18 scams score 0, and 0 of 20 ordinary messages
show any warning. Before the rewrite: 4 of 18 scams flagged, 11 of 18 scored
0 and were labelled "Low", and 2 of 20 ordinary messages were flagged.

A message counts as flagged when at least one rule fired, that is when its
band is anything other than "No known warning signs".
"""

from __future__ import annotations

from typing import Any

from moneybuffer.scams.classifier import (
    NOT_RECOGNISED_TYPE,
    RISK_BANDS,
    calculate_scam_risk_score,
)
from moneybuffer.scams.validation_set import VALIDATION_MESSAGES

FLAGGED_BANDS = set(RISK_BANDS[1:])
UPPER_BANDS = set(RISK_BANDS[2:])

# Floors and ceilings sit a little inside the measured in-sample figures so
# that one incidental rule change does not fail the suite.
MIN_SCAM_RECALL = 0.85
MIN_SCAM_UPPER_BAND_RATE = 0.75
MAX_FALSE_POSITIVE_RATE = 0.10


def _results(is_scam: bool) -> list[dict[str, Any]]:
    return [
        calculate_scam_risk_score(message)
        for message, label, _ in VALIDATION_MESSAGES
        if label is is_scam
    ]


def test_validation_set_has_both_classes() -> None:
    scam_count = sum(1 for _, is_scam, _ in VALIDATION_MESSAGES if is_scam)
    legit_count = len(VALIDATION_MESSAGES) - scam_count
    assert scam_count >= 15
    assert legit_count >= 15


def test_scam_recall_on_validation_set() -> None:
    results = _results(is_scam=True)
    flagged = sum(1 for result in results if result["risk_band"] in FLAGGED_BANDS)
    recall = flagged / len(results)

    assert recall >= MIN_SCAM_RECALL, (
        f"In-sample recall fell to {recall:.0%} ({flagged}/{len(results)}). "
        "It was 100% when the rules were written."
    )


def test_most_scams_reach_the_upper_bands() -> None:
    results = _results(is_scam=True)
    upper = sum(1 for result in results if result["risk_band"] in UPPER_BANDS)

    assert upper / len(results) >= MIN_SCAM_UPPER_BAND_RATE


def test_false_positive_rate_on_validation_set() -> None:
    results = _results(is_scam=False)
    flagged = sum(1 for result in results if result["risk_band"] in FLAGGED_BANDS)
    false_positive_rate = flagged / len(results)

    assert false_positive_rate <= MAX_FALSE_POSITIVE_RATE, (
        f"{flagged}/{len(results)} ordinary messages now show a warning. "
        "It was 0 when the rules were written."
    )


def test_a_zero_score_is_never_presented_as_reassurance() -> None:
    """Whatever the label, a message that matched nothing must say only that
    nothing on the list matched."""

    for message, _, _ in VALIDATION_MESSAGES:
        result = calculate_scam_risk_score(message)
        assert result["risk_band"] in RISK_BANDS

        if result["risk_score"] == 0:
            assert result["matched_any"] is False
            assert result["risk_band"] == "No known warning signs"
            assert result["scam_type"] == NOT_RECOGNISED_TYPE
            assert "not evidence" in result["recommended_action"]
        else:
            assert result["matched_any"] is True
            assert result["risk_band"] in FLAGGED_BANDS
            assert result["red_flags"]
