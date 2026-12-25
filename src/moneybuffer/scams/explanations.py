"""Plain-English explanations for the scam checker's rules.

Each key is the ``category`` of a rule in ``scams/rules.py``. The text says
what the checker saw and why that pattern matters. It never says that a
message is genuine: the checker cannot establish that.

This module must not import ``rules`` at module level, because ``rules``
imports the templates below to attach an explanation to every fired rule.
"""

from __future__ import annotations

EXPLANATION_TEMPLATES: dict[str, str] = {
    # Someone you know, on a new number
    "family_new_number": (
        "The sender writes as a relative or friend and says this is a new "
        "number or that their phone is broken. Criminals open this way "
        "before asking for money."
    ),
    "new_number_money": (
        "The sender says they have a new number or a broken phone and asks "
        "for money. Call the number you already have for them before you pay."
    ),
    "busy_pretext_money": (
        "The sender says they cannot talk and asks you to pay or buy "
        "something for them. That stops you checking who they are."
    ),
    # Bank or police impersonation
    "safe_account": (
        "The message asks you to move money into another account to protect "
        "it. Banks and the police never ask for this."
    ),
    "authority_move_money": (
        "The message claims to come from a bank, a fraud team or the police "
        "and asks you to move your money."
    ),
    "bank_alert_action": (
        "The message reports a problem with your bank account and asks you "
        "to act through a link, a phone number or by giving details."
    ),
    "cash_handover": (
        "The message claims to come from a bank or the police and asks you "
        "to withdraw cash or hand over money or cards. Neither ever does this."
    ),
    "bank_alert_pressure": (
        "The message reports a problem with your bank account and adds a "
        "deadline or a threat."
    ),
    "authority_urgent_payment": (
        "The message names a bank, the police or an official body and "
        "presses you to make a transfer quickly."
    ),
    # Codes and credentials
    "code_share_request": (
        "The message asks you to share a passcode, PIN or card reader code. "
        "Nobody needs these from you, including your bank."
    ),
    "credential_phish": (
        "The message asks for login, card or bank details together with a "
        "link, a problem or a deadline."
    ),
    "account_lure_link": (
        "The message says an account is suspended or needs verifying and "
        "gives a link to fix it."
    ),
    "account_lure_pressure": (
        "The message says an account has a problem and adds a deadline or a "
        "threat to make you act."
    ),
    # Official refunds and fines
    "official_refund": (
        "The message offers a refund, rebate or support payment in the name "
        "of an official body and asks you to claim it."
    ),
    "official_fine": (
        "The message demands payment in the name of an official body and "
        "adds a threat or a deadline."
    ),
    # Parcels
    "parcel_fee": (
        "The message asks for a fee to deliver, release or redeliver a parcel."
    ),
    "parcel_problem_link": (
        "The message reports a delivery problem and points to a link that is "
        "not a courier address the checker knows."
    ),
    # Tolls, parking and penalty charges
    "penalty_charge_demand": (
        "The message says you owe a toll, parking or penalty charge and "
        "pushes you to pay through the message."
    ),
    # Investment and crypto
    "investment_guaranteed": (
        "The message promises guaranteed or unusually high investment "
        "returns. No real investment can promise that."
    ),
    "investment_deposit": (
        "The message asks you to pay in or sign up to get the promised returns."
    ),
    "withdrawal_fee": (
        "The message says you must pay a fee or tax before money can be "
        "released or withdrawn."
    ),
    "trading_mentor": (
        "The sender steers you towards a trading platform or offers to guide "
        "your investing."
    ),
    # Romance and hardship
    "romance_hardship_money": (
        "The message mixes affection, a sudden problem and a request for money."
    ),
    "hardship_money": (
        "The sender says they are stranded or locked out of their money and "
        "asks you to pay."
    ),
    "hardship_help": (
        "The sender says they are locked out of their money and asks for help urgently."
    ),
    "secret_hardship": (
        "The sender asks for help and tells you to keep it from other people."
    ),
    # Tech support
    "remote_access_request": (
        "The message asks you to install remote access software or share "
        "your screen. That gives a stranger control of your device."
    ),
    "remote_access_pretext": (
        "The request for remote access comes with a company name, a fault "
        "or a refund as the reason. This is how tech support scams work."
    ),
    "tech_support_pretext": (
        "The message warns about a virus or a hacked device and tells you to "
        "get in touch or act through the message."
    ),
    # Buying, selling and renting
    "ff_payment": (
        "The message asks for a sale or booking to be paid as a friends and "
        "family payment, which removes buyer protection."
    ),
    "off_platform": (
        "The message asks you to deal or pay outside the platform, where its "
        "protections do not apply."
    ),
    "move_chat": (
        "A buyer or seller wants to move the conversation to another "
        "channel, away from the platform that protects you."
    ),
    "purchase_transfer": (
        "The message asks for a bank transfer for a sale, ticket or rental. "
        "A transfer is hard to recover."
    ),
    "upfront_deposit": (
        "The message asks for a deposit or payment before you have seen the "
        "item or property."
    ),
    # Jobs
    "job_upfront_fee": (
        "The message offers work but asks you to pay a fee or deposit first."
    ),
    "task_job": (
        "The message offers pay for simple online tasks. Task scams start "
        "this way and later ask for deposits."
    ),
    "easy_job_offer": (
        "The message offers easy money for a job you did not apply for."
    ),
    # Loans
    "advance_fee_loan": (
        "The message offers a loan but asks for a fee before the money is released."
    ),
    "loan_easy_contact": (
        "The message offers a guaranteed loan with no checks and asks you to "
        "get in touch."
    ),
    # Prizes
    "prize_claim": ("The message says you have won a prize and asks you to claim it."),
    "prize_fee": (
        "The message asks for a fee before a prize or winnings can be released."
    ),
    # Payment methods
    "gift_card_codes": (
        "The message asks you to buy gift cards and send the codes. Codes "
        "can be spent at once and cannot be recovered."
    ),
    "gift_card_payment": (
        "The message asks for payment in gift cards. No real organisation "
        "takes payment this way."
    ),
    "gift_card_pressure": (
        "The message asks you to buy gift cards quickly or without telling anyone."
    ),
    "crypto_atm": ("The message tells you to pay through a crypto cash machine."),
    "crypto_payment_demand": (
        "The message asks for a bill, fine or debt to be paid in crypto."
    ),
    # Invoices
    "invoice_redirection": (
        "The message gives new bank details for a payment. Confirm any "
        "change with a contact you already hold before you pay."
    ),
    # Generic warning signs
    "lookalike_link": (
        "The message contains a link or email address that imitates a known "
        "organisation but is not on its real address."
    ),
    "raw_ip_link": (
        "The message links to a numeric address instead of a named website."
    ),
    "mismatched_org_link": (
        "The message names an organisation but its link or email address "
        "does not belong to that organisation."
    ),
    "shortened_link": (
        "The message uses a shortened link, which hides where it leads."
    ),
    "suspicious_link_words": (
        "The message contains an unfamiliar link that uses words such as "
        "verify, secure or refund to look official."
    ),
    "bank_secrecy": (
        "The message tells you to hide the payment from your bank or to "
        "ignore its warnings."
    ),
    "secrecy_money": ("The message asks for money and tells you to keep it secret."),
    "pressure_payment": (
        "The message demands payment with both a threat and a deadline."
    ),
    # Supporting signs
    "urgency": "The message presses you to act quickly.",
    "threat": "The message threatens a penalty, closure or legal action.",
    "secrecy": "The message asks you to keep the request secret.",
    "unfamiliar_link": (
        "The message contains a link to an address the checker does not recognise."
    ),
    "contact_request": (
        "The message asks you to call or reply using the details it gives."
    ),
}

NO_MATCH_EXPLANATION = (
    "None of the known scam patterns matched this message. That is not "
    "evidence that the message is genuine."
)


def explain_scam_risk(message: str) -> list[str]:
    """Explain each rule that fired on a message, heaviest first.

    Returns an empty list when no rule fired. An empty list means only that
    the fixed list of patterns found nothing; use ``NO_MATCH_EXPLANATION``
    when that needs to be shown.
    """

    from moneybuffer.scams.rules import detect_red_flags

    flags = sorted(
        detect_red_flags(message),
        key=lambda flag: int(flag["weight"]),
        reverse=True,
    )
    return [str(flag.get("explanation") or flag["label"]) for flag in flags]
