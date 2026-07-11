"""Streamlit entrypoint for MoneyBuffer UK — routes between pages.

Household selection lives in the sidebar chrome here (common to every
page); each page under ``app/sections/`` reads the resolved, scored
household back from ``st.session_state`` rather than receiving it as an
argument, since ``st.Page`` callables cannot accept parameters.
"""

from __future__ import annotations

import streamlit as st

from moneybuffer import __version__
from moneybuffer.ui import (
    inject_brand_css,
    page_footer,
    sidebar_brand_block,
    sidebar_mini_score_card,
    theme_toggle_control,
)

# ruff: noqa: E402
from sections import action_plan, learn, overview, scam_shield, stress_test
from shared import current_scored_row, resolve_household_selection

st.set_page_config(
    page_title="MoneyBuffer UK", page_icon=":material/account_balance:", layout="wide"
)

with st.sidebar:
    theme_toggle_control()

inject_brand_css()

with st.sidebar:
    sidebar_brand_block()
    label, is_uploaded, base_row = resolve_household_selection()

st.session_state["mb_label"] = label
st.session_state["mb_is_uploaded"] = is_uploaded

scored_row = current_scored_row(base_row, label)
st.session_state["mb_scored_row_dict"] = scored_row.to_dict()

pages = [
    st.Page(
        overview.render,
        title="Overview",
        icon=":material/dashboard:",
        url_path="overview",
        default=True,
    ),
    st.Page(
        stress_test.render,
        title="Stress Test",
        icon=":material/trending_up:",
        url_path="stress-test",
    ),
    st.Page(
        scam_shield.render,
        title="Scam Shield",
        icon=":material/shield:",
        url_path="scam-shield",
    ),
    st.Page(
        action_plan.render,
        title="Action Plan",
        icon=":material/checklist:",
        url_path="action-plan",
    ),
    st.Page(
        learn.render,
        title="Learn & Disclosures",
        icon=":material/info:",
        url_path="learn",
    ),
]
pg = st.navigation(pages, position="sidebar")

with st.sidebar:
    sidebar_mini_score_card(
        label, float(scored_row["resilience_score"]), str(scored_row["risk_band"])
    )

pg.run()

page_footer(__version__)
