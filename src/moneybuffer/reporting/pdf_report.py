"""One-page educational PDF report generator for MoneyBuffer UK."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from moneybuffer.recommendations.support_links import (
    ELEVATED_SCAM_BANDS,
    SCAM_REPORTING_STEPS,
    SUPPORT_RESOURCES,
)
from moneybuffer.resilience.bands import band_label
from moneybuffer.resilience.explanations import describe_score_parts

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------

_MARGIN = 15  # mm — applied to all four sides
_LINE = 5  # mm — standard line height
_BRAND = (31, 122, 92)  # #1f7a5c dark teal
_GREY = (90, 90, 90)
_AMBER_BG = (255, 243, 205)
_AMBER_BORDER = (200, 150, 0)

_DISCLAIMER = (
    "This is an educational prototype and does not provide regulated financial "
    "advice, debt advice, investment advice, or personalised product recommendations. "
    "Outputs are illustrative only. Always verify important information independently."
)

# The built-in PDF fonts cover Latin-1 only. Common typographic characters are
# mapped to plain ones; anything else outside Latin-1 becomes a question mark
# so that pasted text can never stop the report from being built.
_PLAIN_CHARACTERS = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u2022": "-",
        "\u00a0": " ",
        "\u200b": "",
    }
)


def to_latin1(text: str) -> str:
    """Return text that the built-in PDF fonts can draw."""

    plain = str(text).translate(_PLAIN_CHARACTERS)
    return plain.encode("latin-1", "replace").decode("latin-1")


class _ReportPDF(FPDF):
    """FPDF that accepts any text by reducing it to Latin-1 first."""

    def normalize_text(self, text: str) -> str:
        return super().normalize_text(to_latin1(text))


# ---------------------------------------------------------------------------
# Internal rendering helpers
# ---------------------------------------------------------------------------


def _v(row: pd.Series, key: str, default: Any = "") -> Any:
    return row[key] if key in row.index else default


def _section_title(pdf: FPDF, title: str) -> None:
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*_BRAND)
    pdf.cell(0, 7, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_draw_color(*_BRAND)
    pdf.set_line_width(0.4)
    y = pdf.get_y()
    pdf.line(_MARGIN, y, _MARGIN + 180, y)
    pdf.ln(2)
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)


def _kv(pdf: FPDF, label: str, value: str) -> None:
    """Render a bold label followed by a value that wraps if needed."""
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*_GREY)
    pdf.cell(62, _LINE, label, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, _LINE, value, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _bullet(pdf: FPDF, text: str) -> None:
    """Render a wrapped bullet point indented from the left margin."""
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(0, 0, 0)
    pdf.set_x(_MARGIN + 4)
    pdf.multi_cell(0, _LINE, f"-  {text}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)


def _subsection(pdf: FPDF, title: str) -> None:
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*_GREY)
    pdf.cell(0, 5, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)


# ---------------------------------------------------------------------------
# Section renderers
# ---------------------------------------------------------------------------


def _render_header(pdf: FPDF) -> None:
    pdf.set_fill_color(*_BRAND)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(
        0,
        14,
        "MoneyBuffer UK: your money resilience summary",
        align="C",
        fill=True,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)


def _render_date(pdf: FPDF) -> None:
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*_GREY)
    pdf.cell(
        0,
        5,
        f"Generated: {date.today().strftime('%d %B %Y')}",
        align="R",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)


def _render_disclaimer(pdf: FPDF) -> None:
    pdf.set_fill_color(*_AMBER_BG)
    pdf.set_draw_color(*_AMBER_BORDER)
    pdf.set_line_width(0.5)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(90, 60, 0)
    pdf.multi_cell(
        0,
        5,
        f"Educational notice:  {_DISCLAIMER}",
        border=1,
        fill=True,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.ln(2)


def _render_household_summary(pdf: FPDF, row: pd.Series) -> None:
    _section_title(pdf, "Your result")

    household_type = str(_v(row, "household_type", ""))
    score = float(_v(row, "resilience_score", 0))
    risk_band = str(_v(row, "risk_band", "Unknown"))
    cap_reason = str(_v(row, "band_cap_reason", ""))

    if household_type:
        _kv(pdf, "Budget:", household_type)
    _kv(pdf, "Resilience score:", f"{score:.0f} out of 100")
    _kv(pdf, "Rating:", band_label(risk_band))
    if cap_reason:
        _kv(pdf, "Why not Stable:", cap_reason)


def _render_explanations(pdf: FPDF, row: pd.Series) -> None:
    _section_title(pdf, "What is behind the score")
    for part in describe_score_parts(row):
        _kv(
            pdf,
            f"{part['label']}:",
            f"{part['measure'].capitalize()}. {part['status']} "
            f"({part['points']:.0f} of {part['max_points']:.0f} points). "
            f"{part['scale']}",
        )


def _render_scam_summary(pdf: FPDF, scam_result: dict[str, Any]) -> None:
    _section_title(pdf, "Message check")
    _kv(pdf, "Result:", str(scam_result.get("risk_band", "Unknown")))
    _kv(pdf, "Looks like:", str(scam_result.get("scam_type", "Not recognised")))

    red_flags = list(scam_result.get("red_flags", []))
    if red_flags:
        _subsection(pdf, "Warning signs found:")
        for flag in red_flags[:6]:
            label = str(flag.get("label", "Warning sign"))
            matches = list(flag.get("matches", []))
            suffix = f": {', '.join(str(m) for m in matches[:3])}" if matches else ""
            _bullet(pdf, f"{label}{suffix}")

    action = str(scam_result.get("recommended_action", ""))
    if action:
        _kv(pdf, "What to do:", action)

    if str(scam_result.get("risk_band", "")) in ELEVATED_SCAM_BANDS:
        _subsection(pdf, "How to check and report it:")
        for title, detail in SCAM_REPORTING_STEPS:
            _bullet(pdf, f"{title}. {detail}")


def _render_action_plan(pdf: FPDF, action_plan: dict[str, Any]) -> None:
    _section_title(pdf, "What to look at")

    urgent = list(action_plan.get("urgent_actions", []))
    medium = list(action_plan.get("medium_term_actions", []))
    positive = list(action_plan.get("positive_actions", []))

    if urgent:
        _subsection(pdf, "Look at first")
        for action in urgent:
            _bullet(pdf, action)

    if medium:
        _subsection(pdf, "Worth doing soon")
        for action in medium:
            _bullet(pdf, action)

    if positive:
        _subsection(pdf, "Going well")
        for action in positive:
            _bullet(pdf, action)

    if not urgent and not medium and not positive:
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(
            0,
            _LINE,
            "No action prompts were generated from the current inputs.",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )


def _render_support_links(pdf: FPDF) -> None:
    _section_title(pdf, "Free UK help")
    for resource in SUPPORT_RESOURCES:
        address = resource["url"].removeprefix("https://").strip("/")
        phone = f" or {resource['phone']}" if "phone" in resource else ""
        _kv(pdf, f"{resource['name']}:", f"{address}{phone}. {resource['use_case']}")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def build_pdf_report(
    scored_row: pd.Series,
    action_plan: dict[str, Any],
    scam_result: dict[str, Any] | None = None,
) -> bytes:
    """Generate an educational PDF summary and return its bytes.

    The report covers the score and what is behind it, an optional message
    check, the prompts from the action plan and the UK support organisations.
    Text is reduced to Latin-1 first, so pasted characters cannot stop it.
    """
    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=_MARGIN)
    pdf.set_margins(_MARGIN, _MARGIN, _MARGIN)
    pdf.add_page()

    _render_header(pdf)
    _render_date(pdf)
    _render_disclaimer(pdf)
    _render_household_summary(pdf, scored_row)
    _render_explanations(pdf, scored_row)
    if scam_result:
        _render_scam_summary(pdf, scam_result)
    _render_action_plan(pdf, action_plan)
    _render_support_links(pdf)

    return bytes(pdf.output())
