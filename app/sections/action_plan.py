"""Action Plan page — prioritised prompts, support links, and exports."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from moneybuffer.recommendations.action_engine import (
    generate_combined_action_plan,
    generate_cross_feature_alert,
)
from moneybuffer.reporting.pdf_report import build_pdf_report
from moneybuffer.ui import (
    action_cards_html,
    context_strip_html,
    cross_alert_html,
    page_title,
    support_link_card_html,
    zone_label,
)
from shared import build_text_report


def render() -> None:
    label = st.session_state["mb_label"]
    scored_row = pd.Series(st.session_state["mb_scored_row_dict"])
    scam_result = st.session_state.get("scam_result")
    stress_test_result = st.session_state.get("mb_stress_test_result")

    st.markdown(
        context_strip_html(
            label, float(scored_row["resilience_score"]), str(scored_row["risk_band"])
        ),
        unsafe_allow_html=True,
    )
    page_title(
        "Action Plan",
        "Cautious educational prompts based on the financial snapshot and scam check.",
    )

    provenance_bits = []
    provenance_bits.append(
        f"Stress test: {stress_test_result['scenario_label']}"
        if stress_test_result
        else "No stress test run yet this session"
    )
    provenance_bits.append(
        "Scam check: run on the message in Scam Shield"
        if scam_result
        else "No scam check run yet this session"
    )
    st.caption(" · ".join(provenance_bits))

    action_plan = generate_combined_action_plan(scored_row, scam_result)

    cross_text = generate_cross_feature_alert(scored_row, scam_result)
    if cross_text:
        st.markdown(cross_alert_html(cross_text), unsafe_allow_html=True)

    zone_label("Urgent actions")
    st.markdown(
        action_cards_html(
            action_plan["urgent_actions"],
            style="urgent",
            empty_message="No urgent action prompts from the current inputs.",
        ),
        unsafe_allow_html=True,
    )

    zone_label("Medium-term actions")
    st.markdown(
        action_cards_html(
            action_plan["medium_term_actions"],
            style="medium",
            empty_message="No medium-term action prompts from the current inputs.",
        ),
        unsafe_allow_html=True,
    )

    zone_label("Strengths to maintain")
    st.markdown(
        action_cards_html(
            action_plan["positive_actions"],
            style="positive",
            empty_message="No positive action prompts from the current inputs.",
        ),
        unsafe_allow_html=True,
    )

    support_links = action_plan.get("support_links", [])
    zone_label("UK support resources")
    if support_links:
        st.caption(
            "UK support resources relevant to the signals above. Provided for "
            "educational signposting only."
        )
        cards_html = "".join(
            support_link_card_html(
                lnk["name"], lnk["url"], lnk["use_case"], lnk.get("reason", "")
            )
            for lnk in support_links
        )
        st.markdown(cards_html, unsafe_allow_html=True)
    else:
        st.caption("No specific support links triggered by current signals.")

    st.caption(str(action_plan["disclaimer"]))
    st.divider()

    export_cols = st.columns(2)
    pdf_bytes = build_pdf_report(scored_row, action_plan, scam_result)
    export_cols[0].download_button(
        "Download PDF report",
        data=pdf_bytes,
        file_name="moneybuffer_uk_educational_report.pdf",
        mime="application/pdf",
        type="primary",
    )
    report_txt = build_text_report(
        scored_row, action_plan, scam_result, stress_test_result
    )
    export_cols[1].download_button(
        "Download text report",
        data=report_txt,
        file_name="moneybuffer_uk_educational_report.txt",
        mime="text/plain",
    )
