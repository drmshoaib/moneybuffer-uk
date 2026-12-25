"""MoneyBuffer UK: a budget resilience check for UK households, on one page."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from moneybuffer import __version__  # noqa: E402
from moneybuffer.recommendations.action_engine import (  # noqa: E402
    generate_combined_action_plan,
    generate_cross_feature_alert,
)
from moneybuffer.recommendations.support_links import (  # noqa: E402
    ELEVATED_SCAM_BANDS,
    SCAM_REPORTING_STEPS,
    SUPPORT_RESOURCES,
)
from moneybuffer.reporting.pdf_report import build_pdf_report  # noqa: E402
from moneybuffer.reporting.text_report import DISCLAIMER, build_text_report  # noqa: E402
from moneybuffer.resilience.bands import (  # noqa: E402
    BAND_HEADLINES,
    BAND_THRESHOLDS,
    RUNWAY_MINIMUM_MONTHS,
    RUNWAY_SOURCE_URL,
    band_label,
)
from moneybuffer.resilience.explanations import (  # noqa: E402
    describe_score_parts,
    estimate_improvement_to_next_band,
)
from moneybuffer.resilience.score import calculate_resilience_score  # noqa: E402
from moneybuffer.scams.classifier import calculate_scam_risk_score  # noqa: E402
from moneybuffer.stress_testing.scenario_engine import (  # noqa: E402
    apply_compound_scenario,
    months_until_savings_depleted,
    simulate_runway_over_time,
)
from moneybuffer.ui.charts import savings_path_chart  # noqa: E402
from moneybuffer.ui.theme import (  # noqa: E402
    CSS,
    PART_STATUS_CLASS,
    band_colour,
    scam_band_colour,
)
from moneybuffer.validation.input_validation import (  # noqa: E402
    FIELD_BOUNDS,
    household_csv_template,
    parse_household_csv,
)

REPOSITORY_URL = "https://github.com/drmshoaib/moneybuffer-uk"

st.set_page_config(
    page_title="MoneyBuffer UK: could your budget take a hit?",
    page_icon=":material/savings:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# What the form asks for
# ---------------------------------------------------------------------------

# (field, label, help)
INPUT_GROUPS: tuple[tuple[str, str, str, tuple[tuple[str, str, str], ...]], ...] = (
    (
        "Money in",
        "each month",
        "payments",
        (
            (
                "monthly_income",
                "Income after tax",
                "Take-home pay, benefits and any other regular income for the household.",
            ),
        ),
    ),
    (
        "Housing and bills",
        "each month",
        "home",
        (
            ("rent_or_mortgage", "Rent or mortgage", ""),
            ("council_tax", "Council tax", ""),
            ("energy_bill", "Gas and electricity", ""),
            ("water_bill", "Water", ""),
            ("broadband_phone", "Broadband and phones", ""),
        ),
    ),
    (
        "Living costs",
        "each month",
        "shopping_basket",
        (
            ("groceries", "Food and groceries", ""),
            ("transport", "Transport", "Fuel, fares and other travel costs."),
            ("insurance", "Insurance", "Home, car, life and any other cover."),
            ("subscriptions", "Subscriptions", "TV, music, gym and similar."),
            (
                "discretionary_spending",
                "Other spending",
                "Eating out, clothes, hobbies, gifts and holidays.",
            ),
        ),
    ),
    (
        "Debts and savings",
        "balances today, except repayments",
        "account_balance",
        (
            (
                "debt_repayments",
                "Debt repayments",
                "What you pay each month towards loans, cards and car finance, not what you owe.",
            ),
            (
                "savings_balance",
                "Savings",
                "Cash savings you could draw on within a few days.",
            ),
            ("overdraft_balance", "Overdraft in use", ""),
            (
                "credit_card_balance",
                "Card balance",
                "What you owe on credit and store cards.",
            ),
        ),
    ),
)
FIELDS: tuple[str, ...] = tuple(FIELD_BOUNDS)
FIELD_LABELS: dict[str, str] = {
    field: label for _, _, _, fields in INPUT_GROUPS for field, label, _ in fields
}
BALANCE_FIELDS = {"savings_balance", "overdraft_balance", "credit_card_balance"}
SPENDING_FIELDS: tuple[str, ...] = (
    "rent_or_mortgage",
    "council_tax",
    "energy_bill",
    "water_bill",
    "broadband_phone",
    "groceries",
    "transport",
    "insurance",
    "subscriptions",
    "discretionary_spending",
    "debt_repayments",
)

# Made-up budgets for trying the tool. None describes a real household.
EXAMPLES: tuple[tuple[str, dict[str, int]], ...] = (
    (
        "Renting couple",
        {
            "monthly_income": 2_600,
            "rent_or_mortgage": 950,
            "council_tax": 150,
            "energy_bill": 140,
            "water_bill": 40,
            "broadband_phone": 45,
            "groceries": 380,
            "transport": 160,
            "insurance": 60,
            "subscriptions": 35,
            "discretionary_spending": 250,
            "debt_repayments": 180,
            "savings_balance": 4_000,
            "overdraft_balance": 0,
            "credit_card_balance": 900,
        },
    ),
    (
        "Family, mortgage",
        {
            "monthly_income": 4_400,
            "rent_or_mortgage": 1_250,
            "council_tax": 190,
            "energy_bill": 190,
            "water_bill": 50,
            "broadband_phone": 60,
            "groceries": 620,
            "transport": 280,
            "insurance": 110,
            "subscriptions": 50,
            "discretionary_spending": 420,
            "debt_repayments": 150,
            "savings_balance": 16_000,
            "overdraft_balance": 0,
            "credit_card_balance": 300,
        },
    ),
    (
        "High debts",
        {
            "monthly_income": 1_900,
            "rent_or_mortgage": 780,
            "council_tax": 120,
            "energy_bill": 120,
            "water_bill": 35,
            "broadband_phone": 40,
            "groceries": 290,
            "transport": 110,
            "insurance": 40,
            "subscriptions": 25,
            "discretionary_spending": 120,
            "debt_repayments": 420,
            "savings_balance": 300,
            "overdraft_balance": 650,
            "credit_card_balance": 3_200,
        },
    ),
)

# (button label, income fall %, months, rent rise %, energy £, repayments £, one-off £)
STRESS_PRESETS: tuple[tuple[str, int, int, int, int, int, int], ...] = (
    ("Pay cut of 20% for 3 months", 20, 3, 0, 0, 0, 0),
    ("No income for 3 months", 100, 3, 0, 0, 0, 0),
    ("Rent or mortgage up 15%", 0, 3, 15, 0, 0, 0),
    ("A £1,500 bill", 0, 3, 0, 0, 0, 1_500),
)
STRESS_KEYS = ("st_income", "st_months", "st_rent", "st_energy", "st_debt", "st_cost")
STRESS_DEFAULT = STRESS_PRESETS[0][1:]

# Invented messages in the style of common scams, for trying the checker.
SCAM_EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "Parcel fee",
        "Royal Mail: your parcel is being held due to an unpaid shipping fee of "
        "£1.99. Pay within 24 hours to avoid return to sender: "
        "royalmail-redelivery-fee.example.com",
    ),
    (
        "\u201cHi mum\u201d",
        "Hi mum, I dropped my phone and this is my new number. Can you send me "
        "300 pounds today? I need to pay a bill and my banking app is not working.",
    ),
    (
        "\u201cSafe account\u201d",
        "This is your bank's fraud team. We have detected unusual activity on "
        "your account. To protect your money, move it immediately to the safe "
        "account we have set up for you. Do not tell branch staff.",
    ),
)

FAQS: tuple[tuple[str, str], ...] = (
    (
        "Is this financial advice?",
        "No. MoneyBuffer UK is an educational tool. It works out a score from the "
        "figures you enter and points to free, impartial help. It does not know "
        "your circumstances and it does not recommend products.",
    ),
    (
        "Is the score a credit score?",
        "No. It has nothing to do with your credit file and no lender sees it. It "
        "measures one thing: how much room your monthly budget and savings leave "
        "for a shock.",
    ),
    (
        "Are my figures saved?",
        "No. Your figures are sent to the server that runs this page so it can "
        "work out the result, and the app does not save them: there is no "
        "account and no database. They are gone when you close the tab.",
    ),
    (
        "Where do the thresholds come from?",
        "The three-month minimum for savings follows MoneyHelper's rule of thumb "
        "of three to six months of essential outgoings. The other scales, and the "
        "weights that combine them, are this tool's own and are set out under "
        "How the score is built. They are judgements, not official limits.",
    ),
    (
        "What does the stress test assume?",
        "It applies the changes you choose to your budget and follows your "
        "savings month by month for a year, with nothing else changing. When "
        "savings run out, it assumes the rest is borrowed and adds it to your "
        "card balance. It does not model benefits, tax or interest.",
    ),
    (
        "Can the message check tell me a message is safe?",
        "No. It looks for a fixed list of patterns seen in common UK scams. A "
        "message that matches none of them can still be a scam, so check any "
        "unexpected request for money through a route you already trust.",
    ),
    (
        "My income changes from month to month. What should I enter?",
        "Use a typical month, or the lowest month you would expect in a normal "
        "year if you want a cautious view. The stress test then shows what a "
        "further fall would do.",
    ),
    (
        "Who is this for?",
        "Households in the UK. The costs it asks about, the support organisations "
        "it lists and the routes for reporting fraud are all UK ones.",
    ),
)


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------


def _set_budget(values: dict[str, Any], source: str) -> None:
    for field in FIELDS:
        low, high = FIELD_BOUNDS[field]
        st.session_state[f"in_{field}"] = int(
            min(max(round(float(values.get(field, 0))), low), high)
        )
    st.session_state["mb_source"] = source


def _set_stress(values: tuple[int, ...]) -> None:
    for key, value in zip(STRESS_KEYS, values, strict=True):
        st.session_state[key] = value


def initialise_state() -> None:
    if "mb_source" not in st.session_state:
        _set_budget(EXAMPLES[0][1], f"example:{EXAMPLES[0][0]}")
    if STRESS_KEYS[0] not in st.session_state:
        _set_stress(STRESS_DEFAULT)
    st.session_state.setdefault("scam_text", "")


def load_example(index: int) -> None:
    name, values = EXAMPLES[index]
    _set_budget(values, f"example:{name}")


def clear_budget() -> None:
    _set_budget({}, "own")


def mark_own_figures() -> None:
    st.session_state["mb_source"] = "own"


def load_upload() -> None:
    """Read an uploaded CSV into the form, keeping any messages to show."""

    uploaded = st.session_state.get("budget_csv")
    if uploaded is None:
        return
    row, messages = parse_household_csv(uploaded)
    st.session_state["mb_upload_messages"] = (row is not None, messages)
    if row is not None:
        _set_budget(row.to_dict(), "own")


def load_scam_example(index: int) -> None:
    st.session_state["scam_text"] = SCAM_EXAMPLES[index][1]


def current_inputs() -> dict[str, int]:
    return {field: int(st.session_state[f"in_{field}"]) for field in FIELDS}


def score_inputs(inputs: dict[str, int]) -> pd.Series:
    return calculate_resilience_score(pd.DataFrame([inputs])).iloc[0]


# ---------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------


def icon(name: str) -> str:
    """Return a Material Symbols icon as an HTML span."""

    return f'<span class="ms" aria-hidden="true">{name}</span>'


def money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}£{abs(value):,.0f}"


def esc(text: Any) -> str:
    return html.escape(str(text))


def section_head(eyebrow: str, title: str, text: str, anchor: str = "") -> None:
    anchor_attr = f' id="{anchor}"' if anchor else ""
    st.html(
        f"""
        <div class="sec-head anchor"{anchor_attr}>
          <div class="eyebrow">{esc(eyebrow)}</div>
          <h2>{esc(title)}</h2>
          <p>{esc(text)}</p>
        </div>
        """
    )


def pill(label: str, colour: str) -> str:
    return (
        f'<span class="pill"><span class="pill-dot" style="background:{colour}"></span>'
        f"{esc(label)}</span>"
    )


def months_text(months: float) -> str:
    if months >= 24:
        return "2+ years"
    return f"{months:.1f} months"


# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------


def render_hero() -> None:
    with st.container(key="sec_hero"):
        st.html(
            f"""
            <div class="nav">
              <div class="brand"><span class="brand-mark">{icon("savings")}</span>MoneyBuffer UK</div>
              <div class="nav-links">
                <a class="hide-sm" href="#stress">Stress test</a>
                <a class="hide-sm" href="#scam">Check a message</a>
                <a class="hide-sm" href="#how">How it works</a>
                <a class="nav-cta" href="#check">Check my budget</a>
              </div>
            </div>
            <div class="hero">
              <div>
                <span class="hero-tag">Free &middot; A few minutes &middot; No sign-up</span>
                <h1>Could your budget take a hit?</h1>
                <p class="lead">Enter your monthly income, bills and savings to see how well your
                household could cope with a pay cut, a bigger bill or an unexpected cost.</p>
                <div class="hero-actions">
                  <a class="cta" href="#check">Check my budget {icon("arrow_downward")}</a>
                  <a class="ghost" href="#how">How it works</a>
                </div>
                <div class="trust">
                  <span>{icon("home_pin")}Built for UK households</span>
                  <span>{icon("key_off")}No bank login, no account</span>
                  <span>{icon("lock")}Your figures are not saved</span>
                </div>
              </div>
              <div class="hero-panel">
                <div class="panel-title">What you will see</div>
                <div class="hero-item">{icon("speed")}
                  <div><b>A resilience score</b>
                  <span class="t">A score out of 100, and the five things behind it.</span></div></div>
                <div class="hero-item">{icon("query_stats")}
                  <div><b>A stress test</b>
                  <span class="t">What a pay cut, a rent rise or a large bill would do to your savings.</span></div></div>
                <div class="hero-item">{icon("gpp_maybe")}
                  <div><b>A scam message check</b>
                  <span class="t">Paste a text or email to see which known warning signs it carries.</span></div></div>
              </div>
            </div>
            """
        )


# ---------------------------------------------------------------------------
# Your numbers
# ---------------------------------------------------------------------------


def render_inputs() -> dict[str, int]:
    source = str(st.session_state.get("mb_source", "own"))
    with st.container(key="inputs_card"):
        if source.startswith("example:"):
            st.html(
                f'<div class="example-note">{icon("info")}These are example figures. '
                "Replace them with your own.</div>"
            )
        st.html(
            '<p class="card-sub">Round figures are fine. Leave anything that does not apply at 0.</p>'
        )

        for title, note, group_icon, fields in INPUT_GROUPS:
            st.html(
                f'<div class="group-title">{icon(group_icon)}{esc(title)} <small>{esc(note)}</small></div>'
            )
            # A new row of columns every three fields keeps the reading order on a phone.
            for index, (field, label, help_text) in enumerate(fields):
                if index % 3 == 0:
                    columns = st.columns(3)
                low, high = FIELD_BOUNDS[field]
                with columns[index % 3]:
                    st.number_input(
                        f"{label} (£)",
                        min_value=int(low),
                        max_value=int(high),
                        step=100
                        if field in BALANCE_FIELDS or field == "monthly_income"
                        else 10,
                        format="%d",
                        key=f"in_{field}",
                        help=help_text or None,
                        on_change=mark_own_figures,
                    )

        st.html('<div class="group-title">Or start from an example</div>')
        columns = st.columns(len(EXAMPLES) + 1)
        for index, (name, _) in enumerate(EXAMPLES):
            columns[index].button(
                name,
                key=f"example_{index}",
                on_click=load_example,
                args=(index,),
                width="stretch",
            )
        columns[-1].button(
            "Clear the form", key="clear_form", on_click=clear_budget, width="stretch"
        )

        with st.expander("Load figures from a CSV file"):
            st.caption(
                "Fill in the template and upload it to fill the form in one go. "
                "The file is read for this visit and is not saved."
            )
            st.download_button(
                "Download the template",
                household_csv_template(),
                file_name="moneybuffer_budget_template.csv",
                mime="text/csv",
            )
            st.file_uploader(
                "Upload a budget CSV",
                type=["csv"],
                key="budget_csv",
                on_change=load_upload,
                label_visibility="collapsed",
            )
            loaded, messages = st.session_state.get("mb_upload_messages", (None, []))
            if loaded is True:
                st.success("Your figures were loaded into the form.")
            for message in messages:
                (st.warning if loaded else st.error)(message)

    return current_inputs()


def meter_html(score: float) -> str:
    """Return the four-band scale with a pin at the score."""

    bands = list(reversed(BAND_THRESHOLDS))
    segments, legend, ticks = [], [], ['<span style="left:0%">0</span>']
    for index, (name, minimum) in enumerate(bands):
        upper = bands[index + 1][1] if index + 1 < len(bands) else 100.0
        colour = band_colour(name)
        segments.append(
            f'<div class="meter-seg" style="flex:{upper - minimum:g};background:{colour}"></div>'
        )
        legend.append(
            f'<span><i style="background:{colour}"></i>{esc(band_label(name))}</span>'
        )
        ticks.append(f'<span style="left:{upper:g}%">{upper:g}</span>')
    return f"""
    <div class="meter" role="img" aria-label="Score {score:.0f} on a scale from 0 to 100">
      <div class="meter-track">{"".join(segments)}</div>
      <div class="meter-pin" style="left:{min(max(score, 0.0), 100.0):.1f}%"></div>
    </div>
    <div class="meter-scale">{"".join(ticks)}</div>
    <div class="meter-legend">{"".join(legend)}</div>
    """


def nothing_entered(inputs: dict[str, int]) -> bool:
    return all(value == 0 for value in inputs.values())


def render_empty_result() -> None:
    with st.container(key="result_card"):
        st.html(
            f"""
            <div class="result-label">Your resilience score</div>
            <div class="notice" style="margin-top:0.8rem"><strong>Enter your figures to see your score</strong>
            Start with your income and your largest bills. The result updates as you go.</div>
            <div class="next-step">{icon("lightbulb")}<div>Not sure where to start? Load one of the
            examples under the form and change it to match your household.</div></div>
            """
        )


def render_result(row: pd.Series) -> None:
    score = float(row["resilience_score"])
    band = str(row["risk_band"])
    surplus = float(row["monthly_surplus"])
    has_income = float(row["monthly_income"]) > 0
    has_essentials = float(row["essential_spending"]) > 0
    cap_reason = str(row.get("band_cap_reason", ""))

    tiles = [
        (
            "Savings would cover",
            months_text(float(row["emergency_runway_months"]))
            if has_essentials
            else "n/a",
            "of essential costs",
        ),
        (
            "Left each month" if surplus >= 0 else "Short each month",
            money(abs(surplus)),
            "after all spending",
        ),
        (
            "Essentials take",
            f"{float(row['essential_spending_ratio']):.0%}" if has_income else "n/a",
            "of income" if has_income else "no income entered",
        ),
    ]
    tiles_html = "".join(
        f'<div class="tile"><div class="label">{esc(label)}</div><div class="value">{esc(value)}</div>'
        f'<div class="note">{esc(note)}</div></div>'
        for label, value, note in tiles
    )
    cap_html = (
        f'<div class="notice amber" style="margin-top:1rem">{esc(cap_reason)}</div>'
        if cap_reason
        else ""
    )
    no_income_html = (
        ""
        if has_income
        else '<div class="notice amber" style="margin-top:1rem">No income is entered, so every cost '
        "counts as unaffordable. Add your income for a score that reflects your position.</div>"
    )
    with st.container(key="result_card"):
        st.html(
            f"""
            <div class="result-label">Your resilience score</div>
            <div class="result-row">
              <div class="result-value">{score:.0f}<small>out of 100</small></div>
              {pill(band_label(band), band_colour(band))}
            </div>
            {meter_html(score)}
            <p class="result-headline">{esc(BAND_HEADLINES.get(band, ""))}</p>
            {cap_html}{no_income_html}
            <div class="tile-row">{tiles_html}</div>
            <div class="next-step">{icon("trending_up")}<div>{esc(estimate_improvement_to_next_band(row))}</div></div>
            <p class="fineprint">An educational estimate from the figures you entered. It is not a credit
            score and it is not financial advice.</p>
            """
        )


# ---------------------------------------------------------------------------
# What is behind the score
# ---------------------------------------------------------------------------

PART_ICONS = {
    "emergency_runway_score": "savings",
    "essential_spending_score": "home",
    "debt_service_score": "receipt_long",
    "surplus_score": "account_balance_wallet",
    "credit_dependency_score": "credit_card",
}


def render_parts(row: pd.Series, inputs: dict[str, int]) -> None:
    section_head(
        "Behind the score",
        "The five things that make up your score",
        "Each part is marked out of 100 and weighted. The bar shows how many of its points you have.",
    )
    cards = []
    for part in describe_score_parts(row):
        measure = str(part["measure"])
        cards.append(
            f"""
            <div class="fcard">
              <div class="fcard-top">
                <span class="icon">{icon(PART_ICONS[part["key"]])}</span>
                <span class="chip {PART_STATUS_CLASS[part["status"]]}">{esc(part["status"])}</span>
              </div>
              <div class="name">{esc(part["label"])}</div>
              <div class="val">{esc(measure[:1].upper() + measure[1:])}</div>
              <div class="fbar"><i style="width:{part["sub_score"]:.0f}%"></i></div>
              <div class="points">{part["points"]:.0f} of {part["max_points"]:.0f} points</div>
              <div class="effect">{esc(part["meaning"])}</div>
              <div class="ideal">{esc(part["scale"])}</div>
            </div>
            """
        )
    st.html(f'<div class="grid five">{"".join(cards)}</div>')
    st.html(spending_html(row, inputs))


def spending_html(row: pd.Series, inputs: dict[str, int]) -> str:
    """Return ranked bars for where the month's income goes."""

    income = float(inputs["monthly_income"])
    items = sorted(
        (
            (FIELD_LABELS[field], float(inputs[field]))
            for field in SPENDING_FIELDS
            if inputs[field] > 0
        ),
        key=lambda item: item[1],
        reverse=True,
    )
    if not items:
        return ""
    surplus = float(row["monthly_surplus"])
    scale = max(income, max(amount for _, amount in items), abs(surplus), 1.0)

    def share(amount: float) -> str:
        return f"<small>{amount / income:.0%}</small>" if income > 0 else ""

    rows = [
        f'<div class="spend-row"><span>{esc(label)}</span>'
        f'<span class="bar-wrap"><div class="bar" style="width:{amount / scale:.1%}"></div></span>'
        f"<b>{money(amount)}{share(amount)}</b></div>"
        for label, amount in items
    ]
    rest_label = "Left over" if surplus >= 0 else "Short"
    rest_class = "rest" if surplus >= 0 else "short"
    rows.append(
        f'<div class="spend-row total"><span>{rest_label}</span>'
        f'<span class="bar-wrap"><div class="bar {rest_class}" style="width:{abs(surplus) / scale:.1%}"></div></span>'
        f"<b>{money(abs(surplus))}{share(abs(surplus))}</b></div>"
    )
    basis = (
        "Each bar is a share of your monthly income."
        if income > 0
        else "No income is entered."
    )
    return f"""
    <div class="spend">
      <h3>Where the money goes each month</h3>
      <p>{basis} Largest first.</p>
      {"".join(rows)}
    </div>
    """


# ---------------------------------------------------------------------------
# Stress test
# ---------------------------------------------------------------------------


def stress_label(
    income: int, months: int, rent: int, energy: int, debt: int, cost: int
) -> str:
    parts = []
    if income:
        what = "no income" if income == 100 else f"income down {income}%"
        parts.append(f"{what} for {months} month{'s' if months != 1 else ''}")
    if rent:
        parts.append(f"rent or mortgage up {rent}%")
    if energy:
        parts.append(f"energy up {money(energy)} a month")
    if debt:
        parts.append(f"repayments up {money(debt)} a month")
    if cost:
        parts.append(f"a one-off cost of {money(cost)}")
    text = ", ".join(parts)
    return text[:1].upper() + text[1:] if text else ""


def render_stress(row: pd.Series, inputs: dict[str, int]) -> dict[str, Any] | None:
    section_head(
        "Stress test",
        "What would a shock do?",
        "Choose what changes and see your score, your monthly position and your savings over the next year.",
        anchor="stress",
    )
    controls, results = st.columns([1, 1.35], gap="large")
    with controls, st.container(key="stress_card"):
        st.html(
            '<p class="card-title">What changes</p><p class="card-sub">Pick a common shock or set your own.</p>'
        )
        preset_columns = st.columns(2)
        for index, (label, *values) in enumerate(STRESS_PRESETS):
            preset_columns[index % 2].button(
                label,
                key=f"preset_{index}",
                on_click=_set_stress,
                args=(tuple(values),),
                width="stretch",
            )
        st.slider("Income falls by (%)", 0, 100, step=5, key="st_income")
        st.slider(
            "For how many months",
            1,
            12,
            key="st_months",
            disabled=st.session_state["st_income"] == 0,
        )
        st.slider("Rent or mortgage rises by (%)", 0, 50, step=5, key="st_rent")
        left, right = st.columns(2)
        left.number_input(
            "Energy bill rises by (£ a month)", 0, 500, step=10, key="st_energy"
        )
        right.number_input(
            "Repayments rise by (£ a month)", 0, 2_000, step=10, key="st_debt"
        )
        st.number_input("One-off cost (£)", 0, 50_000, step=100, key="st_cost")

    income, months, rent, energy, debt, cost = (
        int(st.session_state[key]) for key in STRESS_KEYS
    )
    label = stress_label(income, months, rent, energy, debt, cost)
    with results:
        if not label:
            with st.container(key="stress_result"):
                st.html(
                    '<div class="notice"><strong>Nothing is changed yet</strong>Pick one of the shocks '
                    "on the left, or move a slider, to see what it would do.</div>"
                )
            return None

        stressed = apply_compound_scenario(
            pd.DataFrame([inputs]),
            income_drop_pct=income / 100,
            duration_months=months,
            rent_or_mortgage_increase_pct=rent / 100,
            energy_bill_increase_amount=float(energy),
            unexpected_expense_amount=float(cost),
            debt_payment_increase_amount=float(debt),
        ).iloc[0]
        shortfall = float(stressed.get("unfunded_shortfall", 0.0))
        depleted_in = months_until_savings_depleted(stressed, max_months=12)
        base_band, new_band = str(row["risk_band"]), str(stressed["risk_band"])

        def versus(name: str, before: str, after: str) -> str:
            return (
                f'<div class="versus-row"><span class="k">{esc(name)}</span><span class="from">{before}</span>'
                f'<span class="arrow">{icon("arrow_forward")}</span><span class="to">{after}</span></div>'
            )

        rows_html = "".join(
            (
                versus(
                    "Score",
                    f"{float(row['resilience_score']):.0f}",
                    f"{float(stressed['resilience_score']):.0f}",
                ),
                versus(
                    "Rating",
                    pill(band_label(base_band), band_colour(base_band)),
                    pill(band_label(new_band), band_colour(new_band)),
                ),
                versus(
                    "Left each month",
                    money(float(row["monthly_surplus"])),
                    money(float(stressed["monthly_surplus"])),
                ),
                versus(
                    "Savings afterwards",
                    money(float(row["savings_balance"])),
                    money(float(stressed["savings_balance"])),
                ),
            )
        )
        if shortfall > 0:
            outcome = (
                f'<div class="notice alert" style="margin-top:1rem"><strong>Savings would not cover this</strong>'
                f"About {money(shortfall)} would have to be borrowed or left unpaid. The test adds it to "
                "your card balance, which is why the score falls further.</div>"
            )
        elif depleted_in is not None:
            outcome = (
                '<div class="notice amber" style="margin-top:1rem"><strong>Savings would run out</strong>'
                f"At this rate savings reach zero in month {depleted_in}.</div>"
            )
        else:
            outcome = (
                '<div class="notice" style="margin-top:1rem"><strong>Savings would last</strong>'
                "Savings do not run out within the next 12 months in this scenario.</div>"
            )
        with st.container(key="stress_result"):
            st.html(
                f"""
                <p class="card-title">{esc(label)}</p>
                <div class="versus-head" style="margin-top:0.9rem"><span></span><span>Now</span>
                  <span class="arrow">{icon("arrow_forward")}</span><span>In this scenario</span></div>
                <div class="versus">{rows_html}</div>
                {outcome}
                """
            )
        with st.container(key="chart_card"):
            st.html(
                '<p class="card-title">Your savings over the next 12 months</p>'
                '<p class="card-sub">Month 0 is today. After the fall in income ends, income returns to '
                "what it is now.</p>"
            )
            st.plotly_chart(
                savings_path_chart(
                    float(inputs["savings_balance"]),
                    simulate_runway_over_time(row, duration_months=12),
                    simulate_runway_over_time(stressed, duration_months=12),
                    RUNWAY_MINIMUM_MONTHS * float(row["essential_spending"]),
                ),
                width="stretch",
                theme=None,
                config={"displayModeBar": False},
            )
        timing = (
            "The scenario score is taken at the end of the fall in income, while income is still lower. "
            if income
            else ""
        )
        st.html(
            f'<p class="fineprint">{timing}Nothing else is assumed to change: no benefits, tax changes '
            "or interest.</p>"
        )

    return {
        "label": label,
        "baseline_score": float(row["resilience_score"]),
        "stressed_score": float(stressed["resilience_score"]),
        "baseline_band": base_band,
        "stressed_band": new_band,
        "unfunded_shortfall": shortfall,
    }


# ---------------------------------------------------------------------------
# Scam message check
# ---------------------------------------------------------------------------


def distinct_snippets(matches: list[Any], limit: int = 3) -> list[str]:
    """Return up to ``limit`` matched snippets, skipping ones that repeat earlier words."""

    chosen: list[str] = []
    seen: set[str] = set()
    for match in matches:
        words = {
            word
            for word in re.findall(r"[a-z0-9£]+", str(match).lower())
            if len(word) > 2
        }
        if not words or words <= seen:
            continue
        chosen.append(str(match))
        seen |= words
        if len(chosen) == limit:
            break
    return chosen


def reporting_steps_html() -> str:
    items = "".join(
        f"<li><div><b>{esc(title)}</b>{esc(detail)}</div></li>"
        for title, detail in SCAM_REPORTING_STEPS
    )
    return f'<ol class="steps-list">{items}</ol>'


def render_scam() -> dict[str, Any] | None:
    section_head(
        "Scam message check",
        "Had a message asking for money?",
        "Paste a text, email or social media message to see which known warning signs it carries.",
        anchor="scam",
    )
    entry, outcome = st.columns([1, 1.1], gap="large")
    with entry, st.container(key="scam_card"):
        st.text_area(
            "The message",
            key="scam_text",
            height=190,
            max_chars=4_000,
            placeholder="Paste the message here. Leave out anything you would rather not share.",
        )
        st.button("Check this message", type="primary", key="scam_check")
        st.html('<div class="group-title">Or try an example</div>')
        columns = st.columns(len(SCAM_EXAMPLES))
        for index, (name, _) in enumerate(SCAM_EXAMPLES):
            columns[index].button(
                name,
                key=f"scam_example_{index}",
                on_click=load_scam_example,
                args=(index,),
                width="stretch",
            )
        st.html(
            '<p class="fineprint">The message is checked against a fixed list of patterns on the server '
            "that runs this page. It is not saved.</p>"
        )

    message = str(st.session_state.get("scam_text", "")).strip()
    result = calculate_scam_risk_score(message) if message else None
    with outcome, st.container(key="scam_result"):
        if result is None:
            st.html(
                '<p class="card-title">If a message worries you</p>'
                '<p class="card-sub">These steps apply whatever the checker says.</p>'
                + reporting_steps_html()
            )
            return None

        band = str(result.get("risk_band", ""))
        flags = list(result.get("red_flags", []))
        flag_rows = []
        for flag in flags[:6]:
            matches = distinct_snippets(flag.get("matches", []))
            quoted = (
                " ".join(f"<mark>{esc(match)}</mark>" for match in matches)
                if matches
                else ""
            )
            detail = esc(flag.get("explanation", ""))
            flag_rows.append(
                f'<div class="flag">{icon("flag")}<div><b>{esc(flag.get("label", "Warning sign"))}</b>'
                f'<span class="q">{detail} {quoted}</span></div></div>'
            )
        action = esc(result.get("recommended_action", ""))
        if flags:
            body = (
                f'<p class="result-text" style="margin-top:0.6rem">Looks like: '
                f"<b>{esc(result.get('scam_type', 'Not recognised'))}</b></p>"
                f"{''.join(flag_rows)}"
                f'<div class="next-step">{icon("front_hand")}<div>{action}</div></div>'
            )
        else:
            body = (
                '<div class="notice amber" style="margin-top:0.8rem"><strong>This does '
                f"not mean the message is genuine</strong>{action}</div>"
            )
        st.html(
            f"""
            <div class="result-label">Result</div>
            <div style="margin-top:0.5rem">{pill(band, scam_band_colour(band))}</div>
            {body}
            """
        )
        with st.expander(
            "How to check and report it", expanded=band in ELEVATED_SCAM_BANDS
        ):
            st.html(reporting_steps_html())
    return result


# ---------------------------------------------------------------------------
# Next steps
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False, max_entries=64)
def build_downloads(
    inputs: tuple[tuple[str, int], ...],
    message: str,
    stress: tuple[tuple[str, Any], ...] | None,
) -> tuple[bytes | None, str]:
    """Build the PDF and text summaries for one set of inputs."""

    row = score_inputs(dict(inputs))
    scam_result = calculate_scam_risk_score(message) if message else None
    plan = generate_combined_action_plan(row, scam_result)
    text = build_text_report(row, plan, scam_result, dict(stress) if stress else None)
    try:
        pdf: bytes | None = build_pdf_report(row, plan, scam_result)
    except Exception:  # noqa: BLE001 - a download must never take the page down
        pdf = None
    return pdf, text


def help_card(link: dict[str, Any]) -> str:
    phone = f"<span>Phone: {esc(link['phone'])}</span>" if link.get("phone") else ""
    reason = (
        f'<span class="why">{esc(link["reason"])}</span>' if link.get("reason") else ""
    )
    return (
        f'<a class="help" href="{esc(link["url"])}" target="_blank" rel="noopener">'
        f"<b>{esc(link['name'])}{icon('open_in_new')}</b>{reason}"
        f"<span>{esc(link['use_case'])}</span>{phone}</a>"
    )


def render_next(
    row: pd.Series,
    inputs: dict[str, int],
    scam_result: dict[str, Any] | None,
    stress: dict[str, Any] | None,
) -> None:
    section_head(
        "Next steps",
        "What to look at",
        "Prompts based on your figures, with free and impartial places to get help.",
        anchor="next",
    )
    plan = generate_combined_action_plan(row, scam_result)
    alert = generate_cross_feature_alert(row, scam_result)
    if alert:
        st.html(
            f'<div class="notice alert" style="margin-bottom:1rem">{esc(alert)}</div>'
        )

    def column(kind: str, glyph: str, title: str, items: list[str], empty: str) -> str:
        body = (
            "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"
            if items
            else f'<div class="none">{esc(empty)}</div>'
        )
        return (
            f'<div class="acard {kind}"><span class="icon">{icon(glyph)}</span>'
            f'<div class="title">{esc(title)}</div>{body}</div>'
        )

    st.html(
        '<div class="grid">'
        + column(
            "first",
            "priority_high",
            "Look at first",
            plan["urgent_actions"],
            "Nothing needs attention first.",
        )
        + column(
            "soon",
            "schedule",
            "Worth doing soon",
            plan["medium_term_actions"],
            "Nothing stands out here.",
        )
        + column(
            "well",
            "check_circle",
            "Going well",
            plan["positive_actions"],
            "Nothing to list yet.",
        )
        + "</div>"
    )

    links = plan["support_links"]
    if links:
        st.html(
            '<div class="sub-title">Free help that fits your result</div>'
            f'<div class="help-grid">{"".join(help_card(link) for link in links)}</div>'
        )
    with st.expander("All the free UK help this tool points to"):
        st.html(
            f'<div class="help-grid">{"".join(help_card(dict(r)) for r in SUPPORT_RESOURCES)}</div>'
        )

    pdf, text = build_downloads(
        tuple(inputs.items()),
        str(st.session_state.get("scam_text", "")).strip(),
        tuple(stress.items()) if stress else None,
    )
    st.html('<div class="sub-title">Keep a copy</div>')
    left, right, _ = st.columns([1, 1, 2])
    if pdf is not None:
        left.download_button(
            "Download as PDF",
            pdf,
            file_name="moneybuffer_summary.pdf",
            mime="application/pdf",
            width="stretch",
        )
    right.download_button(
        "Download as text",
        text,
        file_name="moneybuffer_summary.txt",
        mime="text/plain",
        width="stretch",
    )


# ---------------------------------------------------------------------------
# How it works, questions, footer
# ---------------------------------------------------------------------------


def render_how(row: pd.Series) -> None:
    section_head(
        "How it works",
        "What the tool does with your figures",
        "The score is simple arithmetic that you can check. Nothing is hidden and nothing is predicted.",
        anchor="how",
    )
    st.html(
        """
        <div class="steps">
          <div class="step"><div class="n">1</div><div class="t">You enter a monthly budget</div>
            <div class="d">Income, bills, living costs, repayments and what you hold in savings and on credit.</div></div>
          <div class="step"><div class="n">2</div><div class="t">Five measures are scored</div>
            <div class="d">Each is marked out of 100 on a fixed scale and weighted into one score out of 100.</div></div>
          <div class="step"><div class="n">3</div><div class="t">You test it and decide</div>
            <div class="d">Apply a shock to see what changes, then use the prompts and the free help listed.</div></div>
        </div>
        """
    )
    table_rows = "".join(
        f"<tr><td><b>{esc(part['label'])}</b><br>{esc(part['meaning'])}</td>"
        f'<td class="n">{part["weight"]:.0%}</td><td>{esc(part["scale"])}</td></tr>'
        for part in describe_score_parts(row)
    )
    bands = ", ".join(
        f"{band_label(name)} from {minimum:g}"
        for name, minimum in BAND_THRESHOLDS
        if minimum > 0
    )
    with st.expander("How the score is built"):
        st.html(
            f"""
            <div class="method">
              <table>
                <tr><th>Part</th><th>Weight</th><th>Scale</th></tr>
                {table_rows}
              </table>
              <p>Between the ends of each scale the marks fall in straight lines. The score is the weighted
              sum of the five parts. Ratings: {esc(bands)}, and {esc(band_label(BAND_THRESHOLDS[-1][0]))} below that.</p>
              <p>Two weaknesses cannot be offset by strength elsewhere. A budget that spends more than
              comes in, or holds less than three months of essential costs in savings, is rated no higher
              than {esc(band_label("Watch"))} whatever its score. The three-month figure follows
              <a href="{RUNWAY_SOURCE_URL}" target="_blank" rel="noopener">MoneyHelper's guidance on emergency
              savings</a>. The other scales and the weights are this tool's own judgements, not official limits.</p>
            </div>
            """
        )
    with st.expander("What the stress test assumes"):
        st.html(
            """
            <div class="method">
              <p style="margin-top:0">Rises in rent, energy and repayments are added to the monthly budget. A
              one-off cost comes out of savings on day one. A fall in income lasts for the months you choose,
              and any monthly gap is drawn from savings. Whatever savings cannot cover is treated as borrowed
              and added to the card balance. The scenario score is worked out from that position.</p>
              <p>The chart then follows savings for 12 months with income back at today's level once the
              fall ends. Benefits, tax, interest and changes in spending are not modelled.</p>
            </div>
            """
        )
    with st.expander("What the message check can and cannot do"):
        st.html(
            """
            <div class="method">
              <p style="margin-top:0">The check looks for wording and requests that are common in UK scams:
              pressure to act now, payment by transfer or gift card, requests for codes or card details,
              impersonation of banks, HMRC, delivery firms and family members, and offers of guaranteed
              returns. It reports what it found and what kind of scam the message resembles.</p>
              <p>It is a fixed list of patterns. It cannot read links, check senders or judge context, and a
              well-written scam can pass it. It can tell you a message is suspicious. It cannot tell you a
              message is genuine.</p>
            </div>
            """
        )
    with st.expander("Your privacy"):
        st.html(
            """
            <div class="method">
              <p style="margin-top:0">Your figures and any message you paste are sent to the server that
              runs this page, because that is where the sums are done. The app does not save them: it has no
              account, no database and no analytics of its own, and its own usage statistics are switched
              off. Your entries are gone when you close the tab.</p>
            </div>
            """
        )


def render_faq() -> None:
    section_head(
        "Questions",
        "Common questions",
        "Short answers about the score and how to use it.",
        anchor="faq",
    )
    left, right = st.columns(2, gap="medium")
    for index, (question, answer) in enumerate(FAQS):
        with (left if index % 2 == 0 else right).expander(question):
            st.write(answer)


def render_footer() -> None:
    with st.container(key="sec_footer"):
        st.html(
            f"""
            <div class="footer">
              <div>
                <div class="brand"><span class="brand-mark">{icon("savings")}</span>MoneyBuffer UK</div>
                <div class="meta">Version {esc(__version__)} &middot;
                  <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">Source code</a></div>
              </div>
              <div>{esc(DISCLAIMER)} If you are struggling with money, MoneyHelper and Citizens Advice
              offer free, impartial help.</div>
            </div>
            """
        )


def mobile_bar(row: pd.Series) -> None:
    band = str(row["risk_band"])
    st.html(
        f"""
        <div class="mobile-bar">
          <div><span class="mb-label">Your score</span><b>{float(row["resilience_score"]):.0f}</b>
            <span class="mb-cat">{esc(band_label(band))}</span></div>
          <a href="#check">Edit figures</a>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------


def main() -> None:
    initialise_state()
    st.html(CSS)

    with st.container(key="page"):
        render_hero()

        row: pd.Series | None = None
        with st.container(key="sec_check"):
            section_head(
                "Check your budget",
                "Your numbers",
                "Enter what comes in and what goes out in a typical month. Your result appears alongside as you go.",
                anchor="check",
            )
            form_column, result_column = st.columns([1.3, 1], gap="large")
            with form_column:
                inputs = render_inputs()
            with result_column:
                if nothing_entered(inputs):
                    render_empty_result()
                else:
                    row = score_inputs(inputs)
                    render_result(row)

        stress: dict[str, Any] | None = None
        if row is not None:
            with st.container(key="sec_parts"):
                render_parts(row, inputs)
            with st.container(key="sec_stress"):
                stress = render_stress(row, inputs)

        with st.container(key="sec_scam"):
            scam_result = render_scam()

        if row is not None:
            with st.container(key="sec_next"):
                render_next(row, inputs, scam_result, stress)
            with st.container(key="sec_how"):
                render_how(row)
            mobile_bar(row)
        else:
            with st.container(key="sec_how"):
                render_how(score_inputs(EXAMPLES[0][1]))

        with st.container(key="sec_faq"):
            render_faq()
        render_footer()


main()
