"""Behaviour tests for the rule-based scam checker.

The checker matches a fixed list of known scam patterns. These tests pin
three things: what a non-match is allowed to say, that each scam family is
caught from a combination of signals, and that ordinary messages containing
the same words are left alone.
"""

from __future__ import annotations

import re

import pytest

from moneybuffer.data_generation.scam_messages import generate_scam_messages
from moneybuffer.scams import (
    calculate_scam_risk_score,
    classify_scam_type,
    detect_red_flags,
    explain_scam_risk,
)
from moneybuffer.scams.classifier import (
    NOT_RECOGNISED_TYPE,
    RECOMMENDED_ACTIONS,
    RISK_BAND_THRESHOLDS,
    RISK_BANDS,
    TYPE_LABELS,
    UNSPECIFIED_TYPE,
    risk_band_for_score,
)
from moneybuffer.scams.explanations import (
    EXPLANATION_TEMPLATES,
    NO_MATCH_EXPLANATION,
)
from moneybuffer.scams.rules import SCAM_RULES, normalise_message

WARNING_BANDS = set(RISK_BANDS[1:])
UPPER_BANDS = set(RISK_BANDS[2:])


def _categories(message: str) -> set[str]:
    return {str(flag["category"]) for flag in detect_red_flags(message)}


# ---------------------------------------------------------------------------
# Output semantics
# ---------------------------------------------------------------------------


def test_bands_and_thresholds_are_exported_in_ascending_order() -> None:
    assert RISK_BANDS == (
        "No known warning signs",
        "Some warning signs",
        "Several warning signs",
        "Strong warning signs",
    )
    assert list(RISK_BAND_THRESHOLDS) == sorted(RISK_BAND_THRESHOLDS)
    assert len(RISK_BAND_THRESHOLDS) == len(RISK_BANDS) - 1

    low, middle, high = RISK_BAND_THRESHOLDS
    assert risk_band_for_score(0) == RISK_BANDS[0]
    assert risk_band_for_score(low) == RISK_BANDS[1]
    assert risk_band_for_score(middle - 1) == RISK_BANDS[1]
    assert risk_band_for_score(middle) == RISK_BANDS[2]
    assert risk_band_for_score(high - 1) == RISK_BANDS[2]
    assert risk_band_for_score(high) == RISK_BANDS[3]
    assert risk_band_for_score(100) == RISK_BANDS[3]
    assert risk_band_for_score(50, matched_any=False) == RISK_BANDS[0]


@pytest.mark.parametrize(
    "message",
    [
        "Reminder: your GP appointment is tomorrow at 9:15.",
        "Lunch is at 12:30.",
        "",
        "   ",
    ],
)
def test_unmatched_message_is_not_recognised_and_never_reassured(
    message: str,
) -> None:
    result = calculate_scam_risk_score(message)

    assert result["risk_score"] == 0
    assert result["matched_any"] is False
    assert result["red_flags"] == []
    assert result["risk_band"] == "No known warning signs"
    assert result["scam_type"] == "Not recognised"
    assert result["checks_run"] == len(SCAM_RULES)

    action = result["recommended_action"].lower()
    assert "fixed list of known scam patterns" in action
    assert "not evidence that the message is genuine" in action
    assert "contact route you already trust" in action
    assert "before you pay or share anything" in action


def test_result_keeps_existing_keys_and_adds_matched_any_and_checks_run() -> None:
    result = calculate_scam_risk_score(
        "Hi mum, I dropped my phone, this is my new number. "
        "Can you send me 300 pounds today?"
    )

    assert {
        "risk_score",
        "risk_band",
        "scam_type",
        "red_flags",
        "recommended_action",
        "matched_any",
        "checks_run",
    } == set(result)
    assert result["matched_any"] is True
    assert isinstance(result["checks_run"], int)
    assert result["checks_run"] == len(SCAM_RULES) > 40
    assert 0 < result["risk_score"] <= 100
    assert result["risk_band"] in WARNING_BANDS


def test_matched_any_agrees_with_band_and_type() -> None:
    messages = generate_scam_messages()["message"].tolist()
    for message in messages:
        result = calculate_scam_risk_score(message)
        assert result["risk_band"] in RISK_BANDS
        if result["matched_any"]:
            assert result["risk_score"] >= RISK_BAND_THRESHOLDS[0]
            assert result["risk_band"] != RISK_BANDS[0]
            assert result["scam_type"] != NOT_RECOGNISED_TYPE
        else:
            assert result["risk_score"] == 0
            assert result["risk_band"] == RISK_BANDS[0]
            assert result["scam_type"] == NOT_RECOGNISED_TYPE


def _user_facing_strings() -> list[str]:
    strings = [*RISK_BANDS, NOT_RECOGNISED_TYPE, UNSPECIFIED_TYPE]
    strings += list(TYPE_LABELS.values())
    strings += list(RECOMMENDED_ACTIONS.values())
    strings += list(EXPLANATION_TEMPLATES.values())
    strings.append(NO_MATCH_EXPLANATION)
    strings += [rule.label for rule in SCAM_RULES]
    return strings


def test_user_facing_strings_never_reassure_or_carry_contact_details() -> None:
    forbidden_words = re.compile(
        r"\b(?:low|lower|safe|safely|unsafe|legitimate|legit|harmless)\b",
        re.IGNORECASE,
    )
    web_address = re.compile(
        r"https?:|www\.|\.(?:com|co\.uk|org|uk|net)\b", re.IGNORECASE
    )
    phone_number = re.compile(r"\d{3,}")

    for text in _user_facing_strings():
        assert not forbidden_words.search(text), text
        assert not web_address.search(text), text
        assert not phone_number.search(text), text
        assert "!" not in text, text
        assert "\u2014" not in text and "\u2013" not in text, text


def test_every_rule_has_a_unique_category_label_and_explanation() -> None:
    categories = [rule.category for rule in SCAM_RULES]
    assert len(categories) == len(set(categories))
    assert set(categories) == set(EXPLANATION_TEMPLATES)
    for rule in SCAM_RULES:
        assert rule.label
        assert rule.weight > 0
        assert rule.all_of
        assert rule.family is None or rule.family in TYPE_LABELS


def test_red_flags_report_rule_label_explanation_and_matched_text() -> None:
    message = "Pay the redelivery fee for your parcel at http://bit.ly/parcel-check"
    flags = detect_red_flags(message)

    assert flags
    for flag in flags:
        assert {"category", "label", "explanation", "matches", "weight"} <= set(flag)
        assert flag["explanation"] == EXPLANATION_TEMPLATES[flag["category"]]
        assert flag["matches"], flag["category"]
        for snippet in flag["matches"]:
            assert snippet in normalise_message(message)

    link_flag = next(flag for flag in flags if flag["category"] == "shortened_link")
    assert "http://bit.ly/parcel-check" in link_flag["matches"]


def test_explanations_follow_the_fired_rules() -> None:
    message = "Keep this private and pay by gift card immediately."
    explanations = explain_scam_risk(message)

    assert len(explanations) >= 2
    assert set(explanations) == {
        flag["explanation"] for flag in detect_red_flags(message)
    }
    assert explain_scam_risk("Lunch is at 12:30.") == []


def test_scoring_is_deterministic() -> None:
    message = "HMRC: you are due a tax refund. Claim it now at bit.ly/hmrc-claim"
    assert calculate_scam_risk_score(message) == calculate_scam_risk_score(message)


def test_score_is_capped_at_100() -> None:
    result = calculate_scam_risk_score(
        "URGENT: Your Barclays account will be suspended today. Please transfer "
        "your funds immediately via bank transfer to a safe account. Do not "
        "tell anyone about this. Verify now: http://bit.ly/secure-barclays"
    )
    assert result["risk_score"] == 100
    assert result["risk_band"] == "Strong warning signs"


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------


def test_normalisation_folds_case_spacing_quotes_and_hidden_characters() -> None:
    assert normalise_message("  DON\u2019T   Delay  ") == "don't delay"
    assert normalise_message("ver\u200bify\u00a0now") == "verify now"
    assert normalise_message("\u201cacc0unt\u201d") == '"account"'
    assert normalise_message("hxxp://example[.]com/a") == "http://example.com/a"
    # Cyrillic look-alike letters are folded to Latin ones.
    assert normalise_message("v\u0435rify n\u043ew") == "verify now"


def test_obfuscated_message_matches_like_the_plain_one() -> None:
    plain = (
        "Your NatWest account has been suspended. Verify now at "
        "http://natwest-secure.help/login"
    )
    obfuscated = (
        "Y\u200bour N\u200batWest acc0unt has been su\u200bspended. V\u0435rify "
        "n\u043ew at hxxp://natwest-secure[.]help/login"
    )

    assert _categories(obfuscated) == _categories(plain)
    assert "lookalike_link" in _categories(obfuscated)


def test_curly_apostrophe_paraphrase_matches() -> None:
    straight = "Please don't mention this to the bank. Transfer the money today."
    curly = "Please don\u2019t mention this to the bank. Transfer the money today."
    assert _categories(curly) == _categories(straight)
    assert "bank_secrecy" in _categories(curly)


@pytest.mark.parametrize(
    "message",
    [
        # Words that used to fire a rule on their own.
        "My mentor at work says hi.",
        "Looking forward to seeing friends and family at Christmas.",
        "Can you pay me by friends and family?",
        "Family dinner is at 7. I can bank transfer my share afterwards.",
        "Quick urgent ask - can you pick up milk on your way home, we're out.",
        "Urgent reminder: bins go out tonight.",
        # Substrings inside other words must not match.
        "We walked along the embankment and pinned the map.",
        "The otpimal route is via the bypass.",
        "She is a trustworthy investigator and a risk-averse planner.",
        # Ordinary uses of scam vocabulary.
        "Got you an Amazon gift card for your birthday, hope you like it.",
        "I got a parking ticket today, so annoyed.",
        "Can you send me the door code for the flat?",
        "Got a new phone today, same number though.",
        "Your loan application has been approved. Funds arrive tomorrow.",
        "Congratulations on winning the school raffle. Collect your prize "
        "from reception.",
        "The recruiter from Hays called about the role, it pays £25 per hour.",
        "Don't tell dad, it's a surprise party for his 60th on Saturday.",
        "Bitcoin is down 5% today, glad I didn't buy.",
    ],
)
def test_ordinary_messages_match_nothing(message: str) -> None:
    result = calculate_scam_risk_score(message)
    assert result["matched_any"] is False, result["red_flags"]
    assert result["risk_band"] == "No known warning signs"


def test_supporting_signs_do_not_fire_on_their_own() -> None:
    assert detect_red_flags("Urgent: call me on 07700 900123 now.") == []

    flags = _categories(
        "Urgent: your parcel is held, pay the redelivery fee now on 07700 900123."
    )
    assert {"parcel_fee", "urgency", "contact_request"} <= flags


# ---------------------------------------------------------------------------
# Organisations and links
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "Royal Mail: we tried to deliver your parcel today. Rebook at "
        "https://www.royalmail.com/redelivery",
        "DPD: your parcel will be delivered today between 10:15 and 11:15. "
        "Track at https://www.dpd.co.uk/track",
        "Evri: your parcel has been delivered. See photo: evri.com/track/abc123",
        "HMRC: your Self Assessment tax return is due by 31 January. File "
        "online at www.gov.uk/self-assessment-tax-returns",
        "Your driving licence is due for renewal. Renew online at "
        "www.gov.uk/renew-driving-licence",
    ],
)
def test_named_organisation_on_its_real_domain_does_not_score(message: str) -> None:
    result = calculate_scam_risk_score(message)
    assert result["risk_score"] == 0
    assert result["matched_any"] is False


def test_royal_mail_message_on_another_domain_scores() -> None:
    result = calculate_scam_risk_score(
        "Royal Mail: we tried to deliver your parcel today. Rebook at "
        "https://parcel-rebook.top/redelivery"
    )
    assert result["matched_any"] is True
    assert "mismatched_org_link" in {f["category"] for f in result["red_flags"]}
    assert result["scam_type"] == "Delivery scam"


def test_hmrc_message_not_on_gov_uk_scores() -> None:
    result = calculate_scam_risk_score(
        "HMRC: you are due a tax refund of £276.44. Claim now at "
        "https://hmrc-refunds.claims-portal.com/start"
    )
    assert result["risk_band"] == "Strong warning signs"
    assert result["scam_type"] == "Official refund or fine scam"
    assert "lookalike_link" in {f["category"] for f in result["red_flags"]}


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("Confirm your delivery at http://bit.ly/parcel-check", "shortened_link"),
        (
            "Your account needs urgent verification: http://192.168.10.4/verify",
            "raw_ip_link",
        ),
        ("Log in at https://paypa1-secure.com/login", "lookalike_link"),
        ("Track it at royalmail.com.parcel-fees.info", "lookalike_link"),
    ],
)
def test_link_signals(message: str, category: str) -> None:
    assert category in _categories(message)


# ---------------------------------------------------------------------------
# Scam families
# ---------------------------------------------------------------------------

FAMILY_EXAMPLES: list[tuple[str, str, str]] = [
    (
        "Hi mum, I dropped my phone, this is my new number. Can you send me "
        "300 pounds today?",
        "new_number_money",
        "Family or friend impersonation scam",
    ),
    (
        "This is the fraud team at your bank. Your account is compromised. "
        "Move your money to a safe account now.",
        "safe_account",
        "Bank or police impersonation scam",
    ),
    (
        "This is DC Harris from the police. Withdraw £5,000 in cash and a "
        "courier will collect it as evidence.",
        "cash_handover",
        "Bank or police impersonation scam",
    ),
    (
        "To stop the payment please read out the 6 digit code we just texted you.",
        "code_share_request",
        "Passcode or PIN request scam",
    ),
    (
        "Your Netflix account has been suspended. Update your billing details "
        "here: netflix-billing-help.com",
        "account_lure_link",
        "Account suspension or verification scam",
    ),
    (
        "DWP: you are eligible for a cost of living payment of £326. Register "
        "your bank details here to receive it: col-payment-claims.com",
        "official_refund",
        "Official refund or fine scam",
    ),
    (
        "This is HMRC. Failure to settle the outstanding amount today will "
        "result in legal proceedings. Call this number now.",
        "official_fine",
        "Official refund or fine scam",
    ),
    (
        "Your parcel is held at our depot due to an unpaid shipping fee of "
        "£1.45. Pay now: parcel-release-fee.com/pay",
        "parcel_fee",
        "Delivery scam",
    ),
    (
        "PCN notice: your parking fine remains unpaid. Failure to pay within "
        "24 hours will result in enforcement action. Pay at pay-my-pcn.co",
        "penalty_charge_demand",
        "Toll, parking or penalty charge scam",
    ),
    (
        "Send bitcoin for guaranteed returns and double your money.",
        "investment_guaranteed",
        "Investment scam",
    ),
    (
        "My mentor found a crypto opportunity on a trading platform. You must "
        "pay a withdrawal fee first to release your profits.",
        "withdrawal_fee",
        "Pig-butchering crypto investment scam",
    ),
    (
        "I love you and can't wait to meet you. My account is frozen, can you "
        "send £500 for my flight?",
        "romance_hardship_money",
        "Romance scam",
    ),
    (
        "This is BT. Your router has been hacked. Please download AnyDesk so "
        "our engineer can secure your line.",
        "remote_access_pretext",
        "Tech support or remote access scam",
    ),
    (
        "Saw your listing on Vinted. Can we pay by PayPal friends and family "
        "to avoid the fees?",
        "ff_payment",
        "Marketplace, ticket or rental scam",
    ),
    (
        "The landlord is abroad so cannot do viewings. Send the £800 deposit "
        "by bank transfer to secure the flat.",
        "purchase_transfer",
        "Marketplace, ticket or rental scam",
    ),
    (
        "WhatsApp recruiter here. Earn money from home with a simple task, "
        "pay a deposit, then unlock commission.",
        "job_upfront_fee",
        "Job or task scam",
    ),
    (
        "Your loan of £5,000 has been approved. Pay the £75 processing fee to "
        "release the funds today.",
        "advance_fee_loan",
        "Advance-fee loan scam",
    ),
    (
        "Congratulations, your mobile number has won £850,000 in the lottery. "
        "To claim, call our agent now.",
        "prize_claim",
        "Prize or lottery scam",
    ),
    (
        "I'm stuck in a meeting. Can you grab two £50 iTunes gift cards and "
        "send me the codes? Will explain later.",
        "gift_card_codes",
        "Gift card or crypto payment scam",
    ),
    (
        "To clear the debt, go to the nearest Bitcoin ATM and deposit the "
        "£2,000 today.",
        "crypto_atm",
        "Gift card or crypto payment scam",
    ),
    (
        "Please use our new bank details. The account changed, pay this "
        "account instead for the invoice.",
        "invoice_redirection",
        "Invoice redirection scam",
    ),
]


@pytest.mark.parametrize(("message", "category", "scam_type"), FAMILY_EXAMPLES)
def test_scam_family_is_detected_and_named(
    message: str, category: str, scam_type: str
) -> None:
    result = calculate_scam_risk_score(message)

    assert category in {flag["category"] for flag in result["red_flags"]}
    assert result["scam_type"] == scam_type
    assert classify_scam_type(message) == scam_type
    assert result["risk_band"] in UPPER_BANDS


def test_every_scam_family_has_an_example() -> None:
    assert {scam_type for _, _, scam_type in FAMILY_EXAMPLES} == set(
        TYPE_LABELS.values()
    )


def test_generic_signs_alone_give_an_unspecified_type() -> None:
    result = calculate_scam_risk_score(
        "Do not tell the bank what the payment is for. If they ask, say it is "
        "for a family member."
    )
    assert result["matched_any"] is True
    assert result["scam_type"] == UNSPECIFIED_TYPE


def test_first_contact_from_a_new_number_is_flagged_before_any_money_request() -> None:
    result = calculate_scam_risk_score(
        "Mum my phone broke, save this number and text me when you get this x"
    )
    assert result["matched_any"] is True
    assert result["scam_type"] == "Family or friend impersonation scam"


# ---------------------------------------------------------------------------
# Passcodes: a request to share is flagged, a genuine code text is not
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "Your Monzo verification code is 482913. Never share this code with "
        "anyone, even Monzo staff.",
        "123456 is your HSBC one-time passcode. We will never ask you to share "
        "it. Don't share this code with anyone.",
        "Lloyds Bank: we will never ask you to move money to a safe account or "
        "share your PIN.",
        "Use code SAVE20 for 20% off your next order.",
    ],
)
def test_genuine_code_and_warning_texts_match_nothing(message: str) -> None:
    assert calculate_scam_risk_score(message)["matched_any"] is False


@pytest.mark.parametrize(
    "message",
    [
        "Hi it's your bank. Please read me the code that has just been sent "
        "to your phone.",
        "Can you tell me the one-time passcode you just received?",
        "WhatsApp sent me a code to your number by mistake, can you send it "
        "to me please?",
        "Please confirm your card reader code to our agent.",
    ],
)
def test_request_to_share_a_code_is_flagged(message: str) -> None:
    result = calculate_scam_risk_score(message)
    assert "code_share_request" in {f["category"] for f in result["red_flags"]}
    assert result["risk_band"] in UPPER_BANDS


# ---------------------------------------------------------------------------
# Synthetic demo data (unchanged contract)
# ---------------------------------------------------------------------------


def test_synthetic_messages_cover_expanded_typologies() -> None:
    messages = generate_scam_messages()
    scam_counts = messages.loc[messages["is_scam"]].groupby("message_type").size()
    legitimate_count = int((~messages["is_scam"]).sum())

    expected_types = {
        "romance scam",
        "pig-butchering crypto investment scam",
        "fake recruitment or task scam",
        "authorised push payment impersonation scam",
        "marketplace purchase scam",
        "invoice redirection scam",
        "delivery scam",
        "HMRC/tax refund scam",
        "bank impersonation scam",
    }

    assert expected_types.issubset(set(scam_counts.index))
    assert scam_counts.loc[list(expected_types)].min() >= 10
    assert legitimate_count >= 30


def test_synthetic_legitimate_messages_match_nothing() -> None:
    messages = generate_scam_messages()
    legitimate = messages.loc[~messages["is_scam"], "message"]

    flagged = [m for m in legitimate if calculate_scam_risk_score(m)["matched_any"]]
    assert flagged == []
