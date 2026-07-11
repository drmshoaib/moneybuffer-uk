"""Hand-authored scam-checker validation set.

This set is deliberately independent of
``data_generation/scam_messages.py``: that generator was written using the
same vocabulary as ``scams/rules.py`` (both were authored together), so
testing the rule engine only against its own generator's output would be
grading it against its own homework. The messages below are freely
re-phrased, drawing on the publicly documented scam typologies referenced in
[UK Finance's Annual Fraud Report](https://www.ukfinance.org.uk/policy-and-guidance/reports-and-publications/annual-fraud-report-2025)
and consumer-facing scam guidance (Action Fraud, Take Five), not copied from
any real complaint, victim report, or the synthetic generator's templates.

Each entry is ``(message, is_scam, category)``. ``category`` is a rough label
for readability only — the validation metrics in
``scripts/scam_checker_validation.py`` are computed from ``is_scam`` and the
rule engine's risk score/band, not from exact category matching.
"""

from __future__ import annotations

VALIDATION_MESSAGES: tuple[tuple[str, bool, str], ...] = (
    # --- Scam examples -----------------------------------------------------
    (
        "Hi, this is Lloyds security. We've noticed a payment from your "
        "account that looks unusual - please confirm your login details on "
        "the link below within the hour or the account will be frozen.",
        True,
        "bank_impersonation",
    ),
    (
        "NatWest Fraud Prevention: we've paused your card. Tap the link to "
        "re-enter your PIN and unlock it now.",
        True,
        "bank_impersonation",
    ),
    (
        "You are eligible for a Self Assessment overpayment of GBP 312.40. "
        "Complete the form and provide your sort code and account number to "
        "receive the refund this week.",
        True,
        "hmrc_tax_refund",
    ),
    (
        "This is HMRC compliance. Failure to settle the outstanding amount "
        "today will result in legal proceedings - call this number now.",
        True,
        "hmrc_tax_refund",
    ),
    (
        "Hi, your Hermes parcel couldn't be delivered because of an unpaid "
        "customs charge of GBP 1.99. Settle it here to reschedule.",
        True,
        "delivery_scam",
    ),
    (
        "Your courier attempted delivery twice. One more failed attempt and "
        "the parcel will be returned - pay the redelivery charge to keep it.",
        True,
        "delivery_scam",
    ),
    (
        "Hey, saw your listing on Facebook - can we sort payment through "
        "PayPal friends and family so we both save on fees? I'll cover "
        "postage.",
        True,
        "marketplace_scam",
    ),
    (
        "Loved the item on Vinted! Can you send me your number so we can "
        "chat off the app and I'll transfer straight away?",
        True,
        "marketplace_scam",
    ),
    (
        "My broker's algorithm has been returning 40% a month, completely "
        "safe, no way to lose. Just need GBP 200 to open your account and "
        "I'll show you the dashboard.",
        True,
        "investment_scam",
    ),
    (
        "Our fund has a small entry fee before we can process your "
        "withdrawal - once that clears the profits will hit your wallet.",
        True,
        "investment_scam",
    ),
    (
        "I finally got my flight booked to come see you but the airline "
        "froze my card and I'm stuck at the airport, could you cover it and "
        "I'll pay you back the moment I land?",
        True,
        "romance_scam",
    ),
    (
        "Please don't mention this to your family, but I need a bit of help "
        "getting my savings released from an inheritance account overseas.",
        True,
        "romance_scam",
    ),
    (
        "Congrats, you've been selected for our data-entry programme, GBP "
        "25/hour. First you'll need to pay a small onboarding fee to "
        "activate your training portal.",
        True,
        "fake_job_task",
    ),
    (
        "We rate hotel listings for a living, all from your phone, message "
        "our recruiter on Telegram to get your first batch.",
        True,
        "fake_job_task",
    ),
    (
        "Apologies for the confusion - our finance team updated our banking "
        "provider last week, please use the sort code and account number "
        "below for the outstanding invoice.",
        True,
        "invoice_redirection",
    ),
    (
        "This is your bank's fraud department calling about unusual "
        "activity - to keep your money safe we need you to move it into a "
        "temporary holding account while we investigate.",
        True,
        "app_impersonation",
    ),
    (
        "Your account needs urgent verification, complete it here: "
        "http://192.168.10.4/verify-now",
        True,
        "suspicious_link",
    ),
    (
        "Boss here, I'm stuck in a meeting, can you grab two GBP 50 iTunes "
        "gift cards and send me the codes? Will explain later.",
        True,
        "app_impersonation",
    ),
    # --- Legitimate examples -------------------------------------------------
    (
        "Can you send your half for the takeaway whenever, no rush - bank "
        "transfer is fine.",
        False,
        "legitimate",
    ),
    (
        "Quick one - the plumber needs paying today, can you transfer him "
        "GBP 60 before 5pm please?",
        False,
        "legitimate",
    ),
    (
        "Reminder your MOT is due next Tuesday, book it in when you get a chance.",
        False,
        "legitimate",
    ),
    (
        "Your electricity supplier confirms your direct debit has been "
        "updated as requested.",
        False,
        "legitimate",
    ),
    (
        "The school trip payment is due by Friday via the parent portal, no "
        "rush before then.",
        False,
        "legitimate",
    ),
    (
        "Package delivered to your porch as requested, no action needed.",
        False,
        "legitimate",
    ),
    (
        "Your GP has moved your appointment forward to 3pm today, please "
        "confirm you can still attend.",
        False,
        "legitimate",
    ),
    (
        "This is your building society confirming the standing order change "
        "you set up in branch yesterday.",
        False,
        "legitimate",
    ),
    (
        "Reminder: council tax direct debit will be collected on the 1st as usual.",
        False,
        "legitimate",
    ),
    (
        "Hey, could you top up my Oyster card next time you're near a "
        "machine? I'll pay you back.",
        False,
        "legitimate",
    ),
    (
        "Thanks for the invoice, payment has been sent to the usual account today.",
        False,
        "legitimate",
    ),
    (
        "Your annual pension statement is now available to view in your online portal.",
        False,
        "legitimate",
    ),
    (
        "The car insurance renewal quote is ready, have a look when you get "
        "a chance, no urgency.",
        False,
        "legitimate",
    ),
    (
        "Team meeting moved to 2pm, please update your calendar.",
        False,
        "legitimate",
    ),
    (
        "Your prescription is ready for collection at the usual pharmacy.",
        False,
        "legitimate",
    ),
    (
        "Happy birthday! Sent you a little something by bank transfer, treat yourself.",
        False,
        "legitimate",
    ),
    (
        "Your broadband engineer will call between 9-1 tomorrow, no need to "
        "be in after that.",
        False,
        "legitimate",
    ),
    (
        "This is a reminder your library book is due back next Monday.",
        False,
        "legitimate",
    ),
    (
        "Urgent reminder: bins go out tonight, council collection is early this week.",
        False,
        "legitimate",
    ),
    (
        "Quick urgent ask - can you pick up milk on your way home, we're out.",
        False,
        "legitimate",
    ),
)
