"""Rule-based scam warning-sign scoring and scam-type classification.

The score is the sum of the weights of the rules that fired, capped at 100.
It measures how closely a message matches a fixed list of known scam
patterns. A score of 0 means that nothing on the list matched. It does not
mean that the message is genuine, and no band or string produced here says so.
"""

from __future__ import annotations

from typing import Any

from moneybuffer.scams.rules import RULE_COUNT, analyse_message

# The four bands in ascending order. The first is used only when no rule
# matched at all.
RISK_BANDS: tuple[str, str, str, str] = (
    "No known warning signs",
    "Some warning signs",
    "Several warning signs",
    "Strong warning signs",
)

# Lowest score for the second, third and fourth band. A score below the first
# threshold (that is, 0) is "No known warning signs".
RISK_BAND_THRESHOLDS: tuple[int, int, int] = (1, 35, 65)

NOT_RECOGNISED_TYPE = "Not recognised"
UNSPECIFIED_TYPE = "Scam type not identified"

TYPE_LABELS: dict[str, str] = {
    "family_impersonation": "Family or friend impersonation scam",
    "bank_impersonation": "Bank or police impersonation scam",
    "otp_request": "Passcode or PIN request scam",
    "account_verification": "Account suspension or verification scam",
    "official_refund_fine": "Official refund or fine scam",
    "delivery_scam": "Delivery scam",
    "penalty_charge": "Toll, parking or penalty charge scam",
    "investment_scam": "Investment scam",
    "pig_butchering_crypto": "Pig-butchering crypto investment scam",
    "romance_scam": "Romance scam",
    "tech_support": "Tech support or remote access scam",
    "marketplace_scam": "Marketplace, ticket or rental scam",
    "fake_job_task": "Job or task scam",
    "advance_fee_loan": "Advance-fee loan scam",
    "prize_lottery": "Prize or lottery scam",
    "payment_method": "Gift card or crypto payment scam",
    "invoice_redirection": "Invoice redirection scam",
}

# Account-suspension and login lures are a method, not a sender. When the
# message also names a bank, an official body or a courier, the weight of
# those rules is counted towards that family instead. The first family whose
# context is present wins.
_LURE_FAMILY = "account_verification"
_FAMILY_CONTEXT: dict[str, tuple[str, ...]] = {
    "bank_impersonation": ("org_bank", "bank_generic", "fraud_team", "org_police"),
    "official_refund_fine": ("org_official", "official_generic"),
    "delivery_scam": ("org_delivery", "parcel_context"),
}

RECOMMENDED_ACTIONS: dict[str, str] = {
    RISK_BANDS[0]: (
        "This checker looks for a fixed list of known scam patterns and found "
        "none of them in this message. That is not evidence that the message "
        "is genuine, because many scams use wording the list does not cover. "
        "Before you pay or share anything, check with the person or "
        "organisation through a contact route you already trust."
    ),
    RISK_BANDS[1]: (
        "This message shows a pattern that also appears in scam messages. "
        "Some ordinary messages match it too. Before you pay, open a link "
        "or share any details, check with the person or organisation through "
        "a contact route you already trust. Do not use the contact details "
        "given in the message."
    ),
    RISK_BANDS[2]: (
        "This message matches several patterns seen in scam messages. Do not "
        "pay, open links or share codes or details because of this message. "
        "Check with the person or organisation through a contact route you "
        "already trust, and ask whether they sent it."
    ),
    RISK_BANDS[3]: (
        "This message closely matches known scam patterns. Do not send money, "
        "share codes or passwords, install software or open links from it. "
        "Stop replying to the sender. Check with the real person or "
        "organisation through a contact route you already trust. If you have "
        "already paid or shared details, tell your bank straight away and "
        "report the message."
    ),
}


def risk_band_for_score(score: int, matched_any: bool = True) -> str:
    """Return the band for a score.

    ``matched_any`` is False when no rule fired. That case always maps to
    ``RISK_BANDS[0]``, whatever the score argument is.
    """

    if not matched_any or score < RISK_BAND_THRESHOLDS[0]:
        return RISK_BANDS[0]
    if score < RISK_BAND_THRESHOLDS[1]:
        return RISK_BANDS[1]
    if score < RISK_BAND_THRESHOLDS[2]:
        return RISK_BANDS[2]
    return RISK_BANDS[3]


def _scam_type_from_flags(
    red_flags: list[dict[str, Any]], signals: dict[str, list[str]]
) -> str:
    if not red_flags:
        return NOT_RECOGNISED_TYPE

    family_scores: dict[str, int] = {}
    for flag in red_flags:
        family = flag.get("family")
        if family is not None:
            family_scores[family] = family_scores.get(family, 0) + int(flag["weight"])

    if not family_scores:
        return UNSPECIFIED_TYPE

    if _LURE_FAMILY in family_scores:
        for family, context_signals in _FAMILY_CONTEXT.items():
            if any(signal in signals for signal in context_signals):
                lure_score = family_scores.pop(_LURE_FAMILY)
                family_scores[family] = family_scores.get(family, 0) + lure_score
                break

    # Ties go to the family listed first in TYPE_LABELS, which keeps the
    # result deterministic.
    order = {family: position for position, family in enumerate(TYPE_LABELS)}
    best_family = max(
        family_scores,
        key=lambda family: (family_scores[family], -order.get(family, len(order))),
    )
    return TYPE_LABELS.get(best_family, UNSPECIFIED_TYPE)


def classify_scam_type(message: str) -> str:
    """Name the scam family whose rules account for most of the score.

    Returns ``"Not recognised"`` when no rule matched, and ``"Scam type not
    identified"`` when only generic warning signs matched.
    """

    return _scam_type_from_flags(*analyse_message(message))


def _recommended_action(risk_band: str) -> str:
    return RECOMMENDED_ACTIONS.get(risk_band, RECOMMENDED_ACTIONS[RISK_BANDS[0]])


def calculate_scam_risk_score(message: str) -> dict[str, Any]:
    """Score a message from 0 to 100 against the known scam patterns.

    The result keeps the original keys (``risk_score``, ``risk_band``,
    ``scam_type``, ``red_flags``, ``recommended_action``) and adds
    ``matched_any`` (False when no rule fired) and ``checks_run`` (the number
    of rules evaluated). When ``matched_any`` is False the band is
    ``"No known warning signs"`` and the type is ``"Not recognised"``.
    """

    red_flags, signals = analyse_message(message)
    matched_any = bool(red_flags)
    risk_score = min(100, sum(int(flag["weight"]) for flag in red_flags))
    risk_band = risk_band_for_score(risk_score, matched_any)

    return {
        "risk_score": risk_score,
        "risk_band": risk_band,
        "scam_type": _scam_type_from_flags(red_flags, signals),
        "red_flags": red_flags,
        "recommended_action": _recommended_action(risk_band),
        "matched_any": matched_any,
        "checks_run": RULE_COUNT,
    }
