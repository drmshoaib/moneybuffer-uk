"""Benchmark of the scam checker on 30 messages it was not tuned on.

HELD OUT. These messages were written from a short brief by an independent
agent that had not seen ``scams/rules.py``. They were first run on 25 December
2026, after the rules were final. Two small rule changes followed the same
day, for reasons unrelated to this file: "banking app" was removed from the
bank context list, and two phrasings were added to the invoice rule. The set
was re-run and every outcome below was unchanged. The figures are therefore a
measurement, not a target the rules were fitted to. The set is small (15
scams, 15 ordinary messages), so each message is worth about 3 percentage
points of the total and the rates carry wide uncertainty.

Measured on first run:

- 27 of 30 messages handled correctly (90%).
- Scams: 13 of 15 show a warning (8 "Strong", 5 "Several"). 2 of 15 score 0
  and are reported as "No known warning signs", type "Not recognised".
- Ordinary messages: 14 of 15 show no warning. 1 of 15 is flagged.

The three errors, kept here so that nobody mistakes the benchmark for a clean
sweep:

- Missed: a romance message about wages held up by "customs paperwork", with
  the amount written as a bare number.
- Missed: a lottery win that asks for name, address and date of birth by
  email, with no link, fee or phone number.
- Flagged in error ("Several warning signs"): a colleague saying you won the
  office raffle and should claim the hamper from reception.

A message counts as flagged when at least one rule fired, that is when its
band is anything other than "No known warning signs".

Do not tune the rules against this file. If a rule is changed because of a
message here, the set is no longer unseen: say so in this docstring and
replace the messages with new ones before quoting any figure as held out.
The thresholds sit a little below the measured rates so that an unrelated
rule change does not fail the suite, while a real regression does.
"""

from __future__ import annotations

from typing import Any

from moneybuffer.scams.classifier import (
    NOT_RECOGNISED_TYPE,
    RISK_BANDS,
    calculate_scam_risk_score,
)

# Measured on first run. Update only by re-measuring, never by tuning.
MEASURED_CORRECT = 27
MEASURED_SCAMS_FLAGGED = 13
MEASURED_ORDINARY_FLAGGED = 1

# Thresholds, one message of slack on each measure.
MIN_CORRECT = 26
MIN_SCAMS_FLAGGED = 12
MAX_ORDINARY_FLAGGED = 2

# (message, is_scam, family)
UNSEEN_MESSAGES: tuple[tuple[str, bool, str], ...] = (
    (
        "Hi mum its me, dropped my phone down the loo so this is my "
        "temp number, save it and delete the old one. Can you message "
        "me back asap, I've got a bill that has to go out today and I "
        "cant get into my banking on this phone x",
        True,
        "family_impersonation",
    ),
    (
        "This is DC Harris from the Met fraud team, working alongside "
        "your bank. Staff at your local branch are under investigation "
        "and your savings are at risk, so the funds need moving today "
        "into a secure holding account we have opened in your name. Do "
        "not discuss this with branch staff, call me on 020 7946 0143.",
        True,
        "safe_account",
    ),
    (
        "Hi sorry to bother you, I typed my number in wrong and a 6 "
        "digit login code has gone to your phone by mistake. Could you "
        "forward it to me pls? Im locked out and really need it",
        True,
        "otp_request",
    ),
    (
        "HMRC: Our records show you are owed a tax rebate of £276.48 "
        "for the 2025/26 year. To receive it, submit your details "
        "within 48hrs at "
        "https://hmrc-rebate-portal.tax-claims-uk.net/claim",
        True,
        "gov_refund_or_fine",
    ),
    (
        "Evri: we tried to deliver your parcel today but nobody was in."
        " To rebook, please settle the 1.45 redelivery charge at "
        "https://evri-rebook.parcel-helpdesk.info or the item will be "
        "returned to sender.",
        True,
        "parcel_fee",
    ),
    (
        "FINAL REMINDER: our records show an outstanding Penalty Charge"
        " Notice against your vehicle for a parking contravention. Pay "
        "35.00 today to stop it rising to 170.00 and being passed to "
        "enforcement agents: http://203.0.113.47/pcn/pay",
        True,
        "toll_parking_pcn",
    ),
    (
        "Hey its Dan from the trading group. Our AI bot has made "
        "members 3% a day for the last six weeks with zero risk, "
        "profits are guaranteed or your stake back. Minimum is only "
        "£250 in USDT and spots close tonight, msg me on WhatsApp 07700"
        " 900412",
        True,
        "investment_crypto",
    ),
    (
        "Good morning my love. I wish I could finally come and see you,"
        " but the rig company won\u2019t release my wages until the customs "
        "paperwork is cleared. If you could help me with the 800 I "
        "promise I\u2019ll pay back every penny the day I land, you are the "
        "only one I can trust.",
        True,
        "romance",
    ),
    (
        "Microsoft Security Alert: a trojan has been detected on your "
        "computer and your online banking data is exposed. Call our "
        "certified engineers now on 020 7946 0518 and have AnyDesk "
        "installed so a technician can connect and remove it.",
        True,
        "tech_support_remote_access",
    ),
    (
        "Yeah still got the 2 standing tickets for Saturday, 180 for "
        "the pair. Send it paypal friends and family so we dont lose "
        "the fees and ill transfer the tickets straight after, cant do "
        "goods n services sorry, had loads of people asking",
        True,
        "marketplace_purchase",
    ),
    (
        "Hello, I'm Emma from a recruitment agency and we received your"
        " CV. Would you be interested in a remote part time role rating"
        " hotel listings? It takes 20-30 mins a day and pays 150 to 400"
        " daily, paid same day. Reply YES and I will pass you to our "
        "trainer on WhatsApp.",
        True,
        "job_task",
    ),
    (
        "Congratulations, your loan of 5,000 has been approved "
        "regardless of credit history. To release the funds today we "
        "only need a refundable processing fee of 79 paid by bank "
        "transfer. Reply APPROVE to proceed.",
        True,
        "advance_fee_loan",
    ),
    (
        "CONGRATS! Your mobile number was picked in the UK National "
        "Draw and you have won 850,000 GBP. To claim, email your full "
        "name, address and date of birth to our claims agent at "
        "claims@uk-nationaldraw-winners.org quoting ref UK/7731.",
        True,
        "prize_lottery",
    ),
    (
        "Hi, are you at your desk? I'm stuck in a meeting and need you "
        "to pick up 5 Apple gift cards at 100 each for a client, I'll "
        "reimburse you this afternoon. Scratch the backs and send me "
        "photos of the codes as soon as you have them.",
        True,
        "gift_card_payment",
    ),
    (
        "PayPal: unusual activity has been detected and your account is"
        " now limited. Confirm your identity within 24 hours to restore"
        " full access: https://tinyurl.com/pp-restore-4471",
        True,
        "account_suspension",
    ),
    (
        "Barclays: A payment of 64.99 to OCTOPUS ENERGY left your "
        "account ending 4417 on 24 Dec. If you don't recognise this, "
        "call the number on the back of your card.",
        False,
        "ordinary",
    ),
    (
        "Nationwide: the balance on your FlexAccount ending 2093 is "
        "below your alert limit of 50.00. No action is needed, this is "
        "an alert you set up in the app.",
        False,
        "ordinary",
    ),
    (
        "Your Royal Mail parcel from Boots is due today between 11:20 "
        "and 15:20. Track it or change your delivery at "
        "https://www.royalmail.com/track-your-item",
        False,
        "ordinary",
    ),
    (
        "DPD: Your order from John Lewis will be delivered tomorrow by "
        "your driver Sanjay between 13:05 and 14:05. Not going to be "
        "in? Choose another option at https://www.dpd.co.uk/mydelivery",
        False,
        "ordinary",
    ),
    (
        "Hiya, dinner came to 96 all in so its 24 quid each. Can you "
        "bank transfer me when you get a sec, same account as last time"
        " x",
        False,
        "ordinary",
    ),
    (
        "Reminder: you have an appointment with Dr Patel at Riverside "
        "Dental on Tue 5 Jan at 09:40. Reply CANCEL if you can't make "
        "it or call 020 7946 0331. Missed appointments may be charged.",
        False,
        "ordinary",
    ),
    (
        "Your verification code is 482913. It expires in 10 minutes. "
        "Never share this code with anyone, our staff will never ask "
        "you for it.",
        False,
        "ordinary",
    ),
    (
        "HM Passport Office: your application has been approved and "
        "your new passport is being printed. You can track progress at "
        "https://www.gov.uk/track-passport-application",
        False,
        "ordinary",
    ),
    (
        "Hi mum, got a new phone but its the same number so just ignore"
        " the weird profile pic lol. Are we still on for Sunday lunch? "
        "I'll bring pudding",
        False,
        "ordinary",
    ),
    (
        "Hi Priya, thanks for coming in on Thursday. We'd like to offer"
        " you the part-time role, starting salary as discussed. I'll "
        "email the contract over this afternoon, any questions give me "
        "a ring on 020 7946 0275.",
        False,
        "ordinary",
    ),
    (
        "Got the tickets for the panto!! 18 each, pay me whenever "
        "theres no rush. Doors at 6.30 so shall we meet at the station "
        "at 6?",
        False,
        "ordinary",
    ),
    (
        "Hi Tom, a reminder that your self assessment return is due by "
        "31 January. Could you send over your P60 and any bank interest"
        " statements by the 10th so we have time to file? Thanks, Helen",
        False,
        "ordinary",
    ),
    (
        "Hi its Carol from no. 14, the courier left a parcel for you "
        "with us as you were out. Pop round any time after 5 to collect"
        " it.",
        False,
        "ordinary",
    ),
    (
        "You won the office raffle! Come and claim the hamper from "
        "reception before Friday or we're eating the chocolates",
        False,
        "ordinary",
    ),
    (
        "URGENT - boiler's packed in and the engineer can only come "
        "between 8 and 10 tomorrow. Can you be at the flat to let him "
        "in? I'll sort the payment with him direct.",
        False,
        "ordinary",
    ),
)


def _results(is_scam: bool) -> list[dict[str, Any]]:
    return [
        calculate_scam_risk_score(message)
        for message, label, _ in UNSEEN_MESSAGES
        if label is is_scam
    ]


def _flagged(results: list[dict[str, Any]]) -> int:
    return sum(1 for result in results if result["matched_any"])


def test_unseen_set_is_balanced_and_covers_the_scam_families() -> None:
    scams = [family for _, is_scam, family in UNSEEN_MESSAGES if is_scam]
    ordinary = [family for _, is_scam, family in UNSEEN_MESSAGES if not is_scam]

    assert len(UNSEEN_MESSAGES) == 30
    assert len(scams) == 15
    assert len(ordinary) == 15
    assert len(set(scams)) == 15
    assert set(ordinary) == {"ordinary"}
    assert len({message for message, _, _ in UNSEEN_MESSAGES}) == 30


def test_thresholds_sit_just_below_the_measured_rates() -> None:
    assert MIN_CORRECT <= MEASURED_CORRECT <= len(UNSEEN_MESSAGES)
    assert MEASURED_CORRECT - MIN_CORRECT <= 1
    assert MEASURED_SCAMS_FLAGGED - MIN_SCAMS_FLAGGED <= 1
    assert MAX_ORDINARY_FLAGGED - MEASURED_ORDINARY_FLAGGED <= 1


def test_overall_accuracy_on_unseen_messages() -> None:
    scams_flagged = _flagged(_results(is_scam=True))
    ordinary_flagged = _flagged(_results(is_scam=False))
    correct = scams_flagged + (15 - ordinary_flagged)

    assert correct >= MIN_CORRECT, (
        f"{correct}/30 correct on the unseen set. It measured "
        f"{MEASURED_CORRECT}/30 when the rules were written."
    )


def test_scam_recall_on_unseen_messages() -> None:
    flagged = _flagged(_results(is_scam=True))

    assert flagged >= MIN_SCAMS_FLAGGED, (
        f"{flagged}/15 unseen scams show a warning. It measured "
        f"{MEASURED_SCAMS_FLAGGED}/15 when the rules were written."
    )


def test_false_positives_on_unseen_ordinary_messages() -> None:
    flagged = _flagged(_results(is_scam=False))

    assert flagged <= MAX_ORDINARY_FLAGGED, (
        f"{flagged}/15 unseen ordinary messages show a warning. It measured "
        f"{MEASURED_ORDINARY_FLAGGED}/15 when the rules were written."
    )


def test_a_missed_scam_is_never_reassured() -> None:
    """The checker misses some scams. When it does, the result must say only
    that nothing on its list matched."""

    missed = [result for result in _results(is_scam=True) if not result["matched_any"]]

    for result in missed:
        assert result["risk_score"] == 0
        assert result["risk_band"] == RISK_BANDS[0] == "No known warning signs"
        assert result["scam_type"] == NOT_RECOGNISED_TYPE
        assert (
            "not evidence that the message is genuine" in (result["recommended_action"])
        )


def test_genuine_code_text_and_real_domain_notices_are_not_flagged() -> None:
    by_text = {message: is_scam for message, is_scam, _ in UNSEEN_MESSAGES}
    quiet = [
        message
        for message in by_text
        if "Never share this code" in message
        or "royalmail.com" in message
        or "dpd.co.uk" in message
        or "gov.uk" in message
    ]

    assert len(quiet) == 4
    for message in quiet:
        assert by_text[message] is False
        assert calculate_scam_risk_score(message)["matched_any"] is False
