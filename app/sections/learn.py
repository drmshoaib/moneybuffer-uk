"""Learn & Disclosures page — how to use, full disclaimer, and limitations.

Absorbs the former single-page app's static "How to Use" section, plus
(surfaced in-app for the first time) the fairness-gap and scam-checker
validation detail that previously lived only in RESPONSIBLE_AI.md and
docs/scam_checker_validation.md.
"""

from __future__ import annotations

import streamlit as st

from moneybuffer.ui import page_title, palette, zone_label
from shared import DISCLAIMER_BODY

_IS_ITEMS = [
    (
        "An educational tool",
        "Designed to prompt reflection about financial resilience and scam "
        "awareness — not to replace professional advice.",
    ),
    (
        "A scenario explorer",
        "Model what happens if your rent rises, income drops, or an "
        "unexpected bill arrives — see the impact before it happens.",
    ),
    (
        "A scam-awareness checker",
        "Apply transparent rule-based checks to suspicious messages or "
        "payment requests and understand the warning signs.",
    ),
    (
        "Explainable and transparent",
        "Every score, red flag, and action prompt is explained in plain "
        "English. No black-box decisions.",
    ),
    (
        "Privacy-safe",
        "Uses synthetic demo data by default. Nothing you enter is stored, "
        "sent anywhere, or used for any other purpose.",
    ),
]

_ISNOT_ITEMS = [
    (
        "Not financial advice",
        "Outputs are illustrative only. Always consult a qualified, "
        "FCA-regulated adviser for personal financial decisions.",
    ),
    (
        "Not debt or credit advice",
        "It cannot recommend debt management plans, consolidation loans, "
        "or any credit products.",
    ),
    (
        "Not a guaranteed scam detector",
        "It may miss real scams and flag legitimate messages. Never rely "
        "on it as your only check.",
    ),
    (
        "Not a lending or decisioning tool",
        "Scores are for educational reflection only — not credit scoring, "
        "affordability assessment, or underwriting.",
    ),
    (
        "Not based on your real bank data",
        'Demo profiles are fictional. For your own numbers, use "Edit my '
        'numbers" on the Overview page or upload your own CSV budget.',
    ),
]

_STEPS = [
    (
        "Choose a household profile",
        "Sidebar — Household selector",
        "Pick one of the six fictional UK household archetypes from the "
        "sidebar dropdown, or upload your own CSV budget. To explore your "
        'own numbers on a demo profile, tick "Edit my numbers" on the '
        "Overview page.",
    ),
    (
        "Check financial health",
        "Overview page",
        "See a 0–100 resilience score, an emergency runway (months of "
        "essential spending covered by savings), monthly surplus, and five "
        "score-driver bars.",
    ),
    (
        "Simulate a bill shock",
        "Stress Test page",
        "Apply a stress scenario — income drop, rent increase, energy bill "
        "spike, one-off expense, or a compound mix — and see how "
        "resilience, surplus, and runway change.",
    ),
    (
        "Check a suspicious message",
        "Scam Shield page",
        "Paste a message or payment request and check it against eight "
        "transparent rule-based red flags. Always treat the result as a "
        "prompt to pause and verify, never a guarantee.",
    ),
    (
        "Review the action plan",
        "Action Plan page",
        "Cautious educational prompts grouped into urgent, medium-term, "
        "and positive actions, with UK support resource links and PDF/text "
        "export.",
    ),
]

_FAIRNESS_GAPS = [
    (
        "Renters",
        "The essential spending ratio penalises households where housing "
        "costs are a high share of income. Renters in high-cost areas may "
        "score lower than mortgaged households with similar overall "
        "financial pressure.",
    ),
    (
        "Low-income households",
        "The emergency runway benchmark (6 months) does not adjust for "
        "income level, which may cause low-income households to appear "
        "more vulnerable than their actual management strategies suggest.",
    ),
    (
        "Irregular-income workers",
        "The model uses a single monthly income figure. Gig economy, "
        "self-employed, and zero-hours workers may have highly variable "
        "income that a single snapshot cannot fully capture.",
    ),
    (
        "Disabled people with high essential costs",
        "Disability-related essential costs (equipment, care, accessible "
        "transport) may raise the essential spending ratio even though "
        "these costs are unavoidable and necessary.",
    ),
    (
        "Households with dependants",
        "Caring for children or other dependants typically increases "
        "essential spending without a proportional increase in "
        "discretionary flexibility, which the model does not adjust for.",
    ),
    (
        "Households using credit deliberately",
        "The credit dependency sub-score treats any overdraft or credit "
        "card balance as a risk indicator, which may misrepresent "
        "households where credit use is a planned, managed choice.",
    ),
]


def render() -> None:
    p = palette()
    page_title(
        "Learn & Disclosures",
        "What MoneyBuffer UK is, how to use it, and its full scope and limitations.",
    )

    zone_label("What it is — and what it isn't")
    col_is, col_isnot = st.columns(2)
    with col_is:
        st.markdown(
            f'<div style="color:{p["stable"]};font-weight:600;'
            'margin-bottom:8px">It IS</div>',
            unsafe_allow_html=True,
        )
        for title, body in _IS_ITEMS:
            st.markdown(
                f'<div class="mb-card" style="border-left:3px solid {p["stable"]};'
                f'padding:12px 16px;margin-bottom:8px">'
                f'<div style="font-weight:600;font-size:13px;margin-bottom:3px">'
                f"{title}</div>"
                f'<div style="font-size:12.5px;color:{p["ink_muted"]};'
                f'line-height:1.55">{body}</div></div>',
                unsafe_allow_html=True,
            )
    with col_isnot:
        st.markdown(
            f'<div style="color:{p["critical"]};font-weight:600;'
            'margin-bottom:8px">It IS NOT</div>',
            unsafe_allow_html=True,
        )
        for title, body in _ISNOT_ITEMS:
            st.markdown(
                f'<div class="mb-card" style="border-left:3px solid {p["critical"]};'
                f'padding:12px 16px;margin-bottom:8px">'
                f'<div style="font-weight:600;font-size:13px;margin-bottom:3px">'
                f"{title}</div>"
                f'<div style="font-size:12.5px;color:{p["ink_muted"]};'
                f'line-height:1.55">{body}</div></div>',
                unsafe_allow_html=True,
            )

    zone_label("How to use MoneyBuffer UK")
    with st.expander("Step-by-step walkthrough", expanded=False):
        for i, (title, location, desc) in enumerate(_STEPS, start=1):
            st.markdown(
                f'<div style="margin-bottom:14px">'
                f'<div style="font-weight:600;font-size:14px">{i}. {title}</div>'
                f'<div style="font-size:11.5px;color:{p["ink_muted"]};'
                f'margin-bottom:4px">{location}</div>'
                f'<div style="font-size:13px;color:{p["ink"]};line-height:1.6">'
                f"{desc}</div></div>",
                unsafe_allow_html=True,
            )

    zone_label("Score band reference")
    band_cols = st.columns(2)
    with band_cols[0]:
        st.caption("Financial resilience bands")
        for band, rng in [
            ("Stable", "75 – 100"),
            ("Watch", "55 – 74"),
            ("Vulnerable", "35 – 54"),
            ("Critical", "0 – 34"),
        ]:
            color = {
                "Stable": p["stable"],
                "Watch": p["watch"],
                "Vulnerable": p["vulnerable"],
                "Critical": p["critical"],
            }[band]
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;'
                f"background:{color}22;border-radius:8px;padding:8px 14px;"
                f'margin-bottom:6px;font-size:13px">'
                f'<span style="font-weight:600;color:{color}">{band}</span>'
                f'<span style="color:{color}">{rng}</span></div>',
                unsafe_allow_html=True,
            )
    with band_cols[1]:
        st.caption("Scam risk bands")
        for band, rng in [
            ("Low", "0 – 20"),
            ("Medium", "21 – 45"),
            ("High", "46 – 70"),
            ("Severe", "71 – 100"),
        ]:
            color = {
                "Low": p["stable"],
                "Medium": p["watch"],
                "High": p["vulnerable"],
                "Severe": p["critical"],
            }[band]
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;'
                f"background:{color}22;border-radius:8px;padding:8px 14px;"
                f'margin-bottom:6px;font-size:13px">'
                f'<span style="font-weight:600;color:{color}">{band}</span>'
                f'<span style="color:{color}">{rng}</span></div>',
                unsafe_allow_html=True,
            )

    zone_label("Scam checker validation")
    st.markdown(
        f'<div class="mb-card" style="padding:16px 20px;font-size:13px;'
        f'color:{p["ink"]};line-height:1.65">'
        "Measured against 38 independently hand-authored messages (not the "
        "same messages used to build the rule engine), the scam checker "
        "correctly flags <strong>22%</strong> of scam messages (recall) and "
        "incorrectly flags <strong>10%</strong> of legitimate ones "
        "(false-positive rate). Recall is low because the rule engine "
        "matches on near-exact phrases, so realistically paraphrased scam "
        "messages are frequently missed. This is a measured limitation, not "
        "a hypothetical caveat — treat every result as a prompt to verify "
        "independently, never as a guarantee."
        "</div>",
        unsafe_allow_html=True,
    )

    zone_label("Known fairness limitations")
    with st.expander("How the resilience score may misrepresent some households"):
        for title, body in _FAIRNESS_GAPS:
            st.markdown(
                f'<div style="margin-bottom:12px">'
                f'<div style="font-weight:600;font-size:13px">{title}</div>'
                f'<div style="font-size:12.5px;color:{p["ink_muted"]};'
                f'line-height:1.6">{body}</div></div>',
                unsafe_allow_html=True,
            )

    zone_label("Full disclaimer")
    st.markdown(
        f'<div class="mb-card" style="padding:18px 20px;font-size:12.5px;'
        f'color:{p["ink"]};line-height:1.75">'
        f"<strong>MoneyBuffer UK is an educational prototype only.</strong> "
        f"{DISCLAIMER_BODY} Outputs should be treated as general "
        "educational information and prompts for reflection only.<br><br>"
        "Users should verify important information independently and "
        "contact qualified professionals, FCA-regulated firms, public "
        "services, or trusted support organisations where appropriate. "
        "The tool uses synthetic demo data by default and does not "
        "collect, store, or transmit any personal information."
        "</div>",
        unsafe_allow_html=True,
    )
