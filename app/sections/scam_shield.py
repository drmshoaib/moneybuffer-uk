"""Scam Shield page — rule-based scam-risk message checker."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from moneybuffer.data_generation.scam_messages import generate_scam_messages
from moneybuffer.recommendations.action_engine import generate_cross_feature_alert
from moneybuffer.scams.classifier import calculate_scam_risk_score
from moneybuffer.scams.explanations import explain_scam_risk
from moneybuffer.scams.rules import detect_red_flags
from moneybuffer.ui import (
    context_strip_html,
    cross_alert_html,
    explain_bullets_html,
    hint_html,
    page_title,
    red_flag_items_html,
    scam_risk_card_html,
    warning_banner,
    zone_label,
)
from shared import try_predict_scam_ml


def render() -> None:
    label = st.session_state["mb_label"]
    scored_row = pd.Series(st.session_state["mb_scored_row_dict"])

    st.markdown(
        context_strip_html(
            label, float(scored_row["resilience_score"]), str(scored_row["risk_band"])
        ),
        unsafe_allow_html=True,
    )
    page_title(
        "Scam Shield",
        "Rule-based scam-risk signals — not an LLM, results are not guaranteed.",
    )
    warning_banner(
        "This tool may flag legitimate messages and may miss real scams. "
        "Treat it as an early-warning prompt, not a guarantee."
    )

    scam_examples = generate_scam_messages()
    with st.expander("Example messages — click to load"):
        for _, example in scam_examples.iterrows():
            label_kind = (
                "Scam example" if example["is_scam"] else "Legitimate comparison"
            )
            st.markdown(f"**{example['message_type']}** — {label_kind}")
            st.caption(str(example["message"]))

    message = st.text_area(
        "Paste a message or payment request to check",
        value=st.session_state.get(
            "scam_message",
            "Royal Mail final warning: pay a small delivery fee today only at "
            "http://bit.ly/parcel-check.",
        ),
        height=120,
    )
    st.session_state["scam_message"] = message

    if st.button("Check scam risk", type="primary"):
        st.session_state["scam_result"] = calculate_scam_risk_score(message)
        scam_ml_result, scam_ml_error = try_predict_scam_ml(message)
        st.session_state["scam_ml_result"] = scam_ml_result
        st.session_state["scam_ml_error"] = scam_ml_error

    scam_result = st.session_state.get("scam_result")
    if scam_result:
        scam_ml_result = st.session_state.get("scam_ml_result")
        scam_ml_error = st.session_state.get("scam_ml_error")

        st.markdown(scam_risk_card_html(scam_result), unsafe_allow_html=True)

        cross_text = generate_cross_feature_alert(scored_row, scam_result)
        if cross_text:
            st.markdown(cross_alert_html(cross_text), unsafe_allow_html=True)

        zone_label("Red flags detected")
        st.markdown(
            red_flag_items_html(detect_red_flags(message)), unsafe_allow_html=True
        )

        zone_label("Why this was flagged")
        explanations = explain_scam_risk(message)
        if explanations:
            st.markdown(explain_bullets_html(explanations), unsafe_allow_html=True)
        else:
            st.caption("No major rule-based scam indicators found.")

        zone_label("Recommended action")
        st.markdown(
            hint_html(str(scam_result["recommended_action"])), unsafe_allow_html=True
        )

        with st.expander("Experimental ML proof-of-concept"):
            st.caption(
                "This experimental classifier is trained on synthetic/demo data "
                "and should not be interpreted as real-world scam detection "
                "performance. The transparent red-flag rules above are the "
                "primary output."
            )
            if scam_ml_result:
                ml_cols = st.columns(3)
                ml_cols[0].metric(
                    "ML scam probability",
                    f"{float(scam_ml_result['scam_probability']):.0%}",
                )
                ml_cols[1].metric("ML label", str(scam_ml_result["label"]))
                ml_cols[2].metric("ML category", str(scam_ml_result["scam_category"]))
            else:
                st.info(
                    "The optional ML proof-of-concept is unavailable. The "
                    "rule-based output above is still active."
                )
                if scam_ml_error:
                    st.caption("Technical note: optional ML signal could not run.")
