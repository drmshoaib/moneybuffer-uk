"""MoneyBuffer UK — "Statement Rail" design system.

Warm parchment (light) / near-black (dark) palette with a single
disciplined gold/bronze accent, Fraunces for headings and band pills,
Inter (tabular numerals) for everything else including all numeric data.

The active theme is resolved server-side from ``st.context.theme.type``
(dark is the default when unknown) so custom HTML/CSS components and
Plotly charts stay in sync with Streamlit's own native light/dark toggle —
see ``current_theme_mode()`` and ``palette()``.
"""

from __future__ import annotations

from typing import Any, Literal

import streamlit as st

ThemeMode = Literal["light", "dark"]

_GOOGLE_FONTS_URL = (
    "https://fonts.googleapis.com/css2"
    "?family=Inter:wght@400;500;600;700"
    "&family=Fraunces:opsz,wght@9..144,500;9..144,560;9..144,600"
    "&display=swap"
)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

_PALETTE: dict[ThemeMode, dict[str, str]] = {
    "dark": {
        "bg": "#0B0F0D",
        "surface": "#141916",
        "surface_raised": "#1B211D",
        "border": "#262E29",
        "ink": "#EDEEEA",
        "ink_muted": "#8B948D",
        "gold": "#C9A24B",
        "gold_tint": "rgba(201,162,75,0.16)",
        "teal": "#3E9678",
        "stable": "#4CAF7D",
        "stable_tint": "rgba(76,175,125,0.18)",
        "watch": "#D4923D",
        "watch_tint": "rgba(212,146,61,0.18)",
        "vulnerable": "#CB6E3F",
        "vulnerable_tint": "rgba(203,110,63,0.18)",
        "critical": "#C24B42",
        "critical_tint": "rgba(194,75,66,0.18)",
        "on_accent": "#14140F",
    },
    "light": {
        "bg": "#F6F3EC",
        "surface": "#FFFFFF",
        "surface_raised": "#FBF9F4",
        "border": "#E1DBCB",
        "ink": "#171B1D",
        "ink_muted": "#5C6560",
        "gold": "#8A6D2F",
        "gold_tint": "rgba(138,109,47,0.12)",
        "teal": "#0E5C4A",
        "stable": "#2F7D52",
        "stable_tint": "rgba(47,125,82,0.12)",
        "watch": "#A8752B",
        "watch_tint": "rgba(168,117,43,0.12)",
        "vulnerable": "#A0552B",
        "vulnerable_tint": "rgba(160,85,43,0.12)",
        "critical": "#8C3230",
        "critical_tint": "rgba(140,50,48,0.12)",
        "on_accent": "#FFFFFF",
    },
}

_BAND_KEY: dict[str, str] = {
    "Stable": "stable",
    "Watch": "watch",
    "Vulnerable": "vulnerable",
    "Critical": "critical",
}
_SCAM_BAND_KEY: dict[str, str] = {
    "Low": "stable",
    "Medium": "watch",
    "High": "vulnerable",
    "Severe": "critical",
}


_THEME_STATE_KEY = "mb_theme_mode"


def current_theme_mode() -> ThemeMode:
    """Return the active theme, dark by default.

    Deliberately independent of ``st.context.theme.type`` / the browser's
    ``prefers-color-scheme``: Streamlit's own theme resolution follows the
    browser's OS-level preference even when ``config.toml`` sets a dark
    base theme, which would silently override this product's chosen
    dark-by-default identity for any visitor on a light-mode system. The
    toggle in ``theme_toggle_control()`` is the only thing that changes it.
    """
    return st.session_state.get(_THEME_STATE_KEY, "dark")


def theme_toggle_control() -> None:
    """Render the Dark/Light toggle that drives ``current_theme_mode()``.

    Bound directly to ``_THEME_STATE_KEY`` via ``key=`` (rather than a
    separate widget key manually copied across), the standard Streamlit
    pattern for persistent widget state — avoids a rerun-timing bug where
    a copied value lags one rerun behind the widget's own state.
    """
    st.session_state.setdefault(_THEME_STATE_KEY, "dark")
    st.segmented_control(
        "Theme",
        options=["dark", "light"],
        format_func=str.capitalize,
        label_visibility="collapsed",
        key=_THEME_STATE_KEY,
    )


def palette() -> dict[str, str]:
    """Return the resolved colour-token dict for the current theme."""
    return _PALETTE[current_theme_mode()]


def band_color(band: str, p: dict[str, str] | None = None) -> str:
    """Return the resolved colour for a resilience risk band."""
    p = p or palette()
    return p[_BAND_KEY.get(band, "watch")]


def scam_band_color(band: str, p: dict[str, str] | None = None) -> str:
    """Return the resolved colour for a scam-risk band."""
    p = p or palette()
    return p[_SCAM_BAND_KEY.get(band, "watch")]


# ---------------------------------------------------------------------------
# Brand CSS
# ---------------------------------------------------------------------------


def _css(p: dict[str, str]) -> str:
    return f"""
<style>
@import url('{_GOOGLE_FONTS_URL}');

:root {{
  --mb-bg: {p["bg"]};
  --mb-surface: {p["surface"]};
  --mb-surface-raised: {p["surface_raised"]};
  --mb-border: {p["border"]};
  --mb-ink: {p["ink"]};
  --mb-ink-muted: {p["ink_muted"]};
  --mb-gold: {p["gold"]};
  --mb-gold-tint: {p["gold_tint"]};
  --mb-teal: {p["teal"]};
  --mb-stable: {p["stable"]};
  --mb-stable-tint: {p["stable_tint"]};
  --mb-watch: {p["watch"]};
  --mb-watch-tint: {p["watch_tint"]};
  --mb-vulnerable: {p["vulnerable"]};
  --mb-vulnerable-tint: {p["vulnerable_tint"]};
  --mb-critical: {p["critical"]};
  --mb-critical-tint: {p["critical_tint"]};
  --mb-on-accent: {p["on_accent"]};
  --mb-radius: 12px;
}}

* {{ box-sizing: border-box; }}

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, 'Segoe UI', system-ui, sans-serif !important;
    color: var(--mb-ink);
    -webkit-font-smoothing: antialiased;
}}
.stApp {{ background: var(--mb-bg) !important; }}
.block-container {{
    padding-top: 1.5rem !important;
    padding-left: 3rem !important;
    padding-right: 3rem !important;
    max-width: 1240px !important;
    margin-left: auto !important;
    margin-right: auto !important;
}}
h1, h2, h3 {{ font-family: 'Fraunces', Georgia, serif !important; }}
a {{ color: var(--mb-teal) !important; }}
hr {{ border-color: var(--mb-border) !important; margin: 1.25rem 0 !important; }}

.mb-numeric {{
    font-variant-numeric: tabular-nums lining-nums;
    font-feature-settings: 'tnum' 1, 'lnum' 1;
}}

/* ── Sidebar rail ───────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {{
    background: var(--mb-surface-raised) !important;
    border-right: 1px solid var(--mb-border) !important;
}}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {{
    color: var(--mb-ink-muted) !important;
}}
[data-testid="stSidebar"] .stSelectbox > div > div {{
    background: var(--mb-surface) !important;
    border: 1px solid var(--mb-border) !important;
    color: var(--mb-ink) !important;
    border-radius: 8px !important;
}}

/* ── Native navigation menu (st.navigation, position="sidebar") ──────────── */
[data-testid="stSidebarNav"] a,
[data-testid="stSidebarNavLink"] {{
    border-radius: 0 8px 8px 0 !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
}}
[data-testid="stSidebarNav"] [aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"] {{
    border-left: 2px solid var(--mb-gold) !important;
    background: var(--mb-gold-tint) !important;
    color: var(--mb-ink) !important;
    font-weight: 600 !important;
}}

/* ── Buttons ────────────────────────────────────────────────────────────── */
.stButton > button[kind="primary"] {{
    background: var(--mb-gold) !important;
    border: none !important;
    color: var(--mb-on-accent) !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    padding: 10px 22px !important;
    font-size: 13px !important;
    box-shadow: none !important;
    transition: opacity .08s ease !important;
}}
.stButton > button[kind="primary"]:hover {{ opacity: 0.88 !important; }}
.stDownloadButton > button {{
    border: 1px solid var(--mb-border) !important;
    border-radius: 8px !important;
    color: var(--mb-ink-muted) !important;
    background: var(--mb-surface) !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}}
.stDownloadButton > button:hover {{
    border-color: var(--mb-gold) !important;
    color: var(--mb-gold) !important;
}}

/* ── Inputs ─────────────────────────────────────────────────────────────── */
.stTextArea textarea, .stNumberInput input {{
    border: 1px solid var(--mb-border) !important;
    border-radius: 8px !important;
    color: var(--mb-ink) !important;
    background: var(--mb-surface) !important;
}}
.stTextArea textarea:focus, .stNumberInput input:focus {{
    border-color: var(--mb-gold) !important;
    box-shadow: 0 0 0 3px var(--mb-gold-tint) !important;
}}
.stSelectbox > div > div {{
    border: 1px solid var(--mb-border) !important;
    border-radius: 8px !important;
    background: var(--mb-surface) !important;
}}

/* ── Expander ───────────────────────────────────────────────────────────── */
[data-testid="stExpander"] > details {{
    border: 1px solid var(--mb-border) !important;
    border-radius: var(--mb-radius) !important;
    background: var(--mb-surface) !important;
    overflow: hidden !important;
    box-shadow: none !important;
}}
[data-testid="stExpander"] summary {{
    font-weight: 500 !important;
    font-size: 13.5px !important;
}}

/* ── Metric ─────────────────────────────────────────────────────────────── */
[data-testid="stMetricValue"] {{
    font-family: 'Inter', sans-serif !important;
    font-variant-numeric: tabular-nums;
}}

/* ── Plotly chart wrapper ───────────────────────────────────────────────── */
[data-testid="stPlotlyChart"] {{
    background: var(--mb-surface) !important;
    border: 1px solid var(--mb-border) !important;
    border-radius: var(--mb-radius) !important;
    padding: 8px 4px 4px !important;
    box-shadow: none !important;
}}

/* ── Alerts ─────────────────────────────────────────────────────────────── */
.stAlert {{ border-radius: 8px !important; font-size: 13px !important; }}

/* ── Cards (custom HTML components below) ────────────────────────────────── */
.mb-card {{
    background: var(--mb-surface);
    border: 1px solid var(--mb-border);
    border-radius: var(--mb-radius);
    box-shadow: none;
}}

/* ── Mobile / responsive ──────────────────────────────────────────────────── */
@media (max-width: 768px) {{
  .block-container {{
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    padding-top: 0.9rem !important;
  }}
  [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; }}
  [data-testid="stColumn"] {{ min-width: 0 !important; flex-shrink: 1 !important; }}
  .mb-hero-card {{
    grid-template-columns: 1fr !important;
    justify-items: center;
    text-align: center;
  }}
  .mb-kpi-grid {{ grid-template-columns: repeat(2, 1fr) !important; }}
  .mb-comparison-grid {{ grid-template-columns: 1fr !important; }}
}}

/* ── Chrome removal (toolbarMode=minimal in config.toml handles most) ────── */
footer {{ display: none !important; }}
#MainMenu {{ visibility: hidden; }}
</style>
"""


def inject_brand_css() -> None:
    """Inject the MoneyBuffer UK brand CSS for the current theme."""
    st.markdown(_css(palette()), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Logo mark
# ---------------------------------------------------------------------------


def logo_mark_html(size: int = 30) -> str:
    """Return a minimal thin-stroke inline-SVG logo mark (no emoji)."""
    p = palette()
    return (
        f'<div style="width:{size}px;height:{size}px;border-radius:8px;'
        f"background:{p['ink']};display:flex;align-items:center;"
        f'justify-content:center;flex-shrink:0">'
        f'<svg viewBox="0 0 24 24" fill="none" stroke="{p["bg"]}" '
        f'stroke-width="1.7" width="{int(size * 0.53)}" height="{int(size * 0.53)}">'
        '<path d="M3 21h18M5 21V9l7-5 7 5v12M9 21v-6h6v6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg></div>"
    )


# ---------------------------------------------------------------------------
# Sidebar rail chrome
# ---------------------------------------------------------------------------


def sidebar_brand_block() -> None:
    """Render the sidebar logo + product name block."""
    p = palette()
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;'
        f'margin-bottom:18px">'
        f"{logo_mark_html(30)}"
        f"<div>"
        f"<div style=\"font-family:'Fraunces',serif;font-weight:560;"
        f'font-size:16px;color:{p["ink"]};letter-spacing:-0.01em">'
        f"MoneyBuffer</div>"
        f'<div style="font-size:11px;color:{p["ink_muted"]}">'
        f"Financial resilience</div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )


def sidebar_mini_score_card(label: str, score: float | None, band: str | None) -> None:
    """Render the persistent mini score card in the sidebar."""
    p = palette()
    if score is None or band is None:
        return
    color = band_color(band, p)
    st.markdown(
        f'<div class="mb-card mb-numeric" style="padding:14px;'
        f'display:flex;align-items:center;gap:12px;margin-top:8px">'
        f'<span style="width:8px;height:8px;border-radius:50%;'
        f'background:{color};flex-shrink:0"></span>'
        f"<div>"
        f'<div style="font-size:12px;color:{p["ink_muted"]}">{label}</div>'
        f'<div style="font-size:19px;font-weight:700;color:{p["ink"]}">'
        f"{score:.0f}</div>"
        f"</div>"
        f"<span style=\"margin-left:auto;font-family:'Fraunces',serif;"
        f"font-weight:560;font-size:9.5px;text-transform:uppercase;"
        f"letter-spacing:0.05em;color:{color};background:{color}22;"
        f'padding:3px 8px;border-radius:20px">{band}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )


def context_strip_html(label: str, score: float | None, band: str | None) -> str:
    """Return HTML for the persistent top-of-page context strip.

    Duplicates the sidebar mini score card's information in the main
    content column so context survives when the native sidebar collapses
    behind a hamburger menu on narrow/mobile viewports.
    """
    p = palette()
    if score is None or band is None:
        pill = ""
    else:
        color = band_color(band, p)
        pill = (
            f'<span class="mb-numeric">Score <strong>{score:.0f}</strong></span>'
            f'<span style="color:{p["border"]}">&middot;</span>'
            f"<span style=\"font-family:'Fraunces',serif;font-weight:560;"
            f"font-size:9px;text-transform:uppercase;letter-spacing:0.05em;"
            f"color:{color};background:{color}22;padding:2px 7px;"
            f'border-radius:20px">{band}</span>'
        )
    return (
        f'<div style="height:40px;border-bottom:1px solid {p["border"]};'
        f"display:flex;align-items:center;gap:10px;font-size:12.5px;"
        f'color:{p["ink_muted"]};margin-bottom:12px">'
        f'<strong style="color:{p["ink"]}">{label}</strong>'
        + (f'<span style="color:{p["border"]}">&middot;</span>' if pill else "")
        + pill
        + "</div>"
    )


# ---------------------------------------------------------------------------
# Hero score (ring + numeral + band pill)
# ---------------------------------------------------------------------------


def _safe_float(row: Any, key: str, default: float = 0.0) -> float:
    """Safely extract a float from a Series or dict-like object."""
    try:
        val = row[key]
        return float(val) if val is not None else default
    except (KeyError, TypeError, ValueError):
        return default


def ring_hero_html(scored_row: Any, narrative: str = "") -> str:
    """Return HTML for the hero score ring + numeral + band pill card."""
    p = palette()
    score = _safe_float(scored_row, "resilience_score")
    band = str(scored_row["risk_band"]) if "risk_band" in scored_row else "Watch"
    color = band_color(band, p)

    r = 72.0
    circumference = 2 * 3.14159265 * r
    dash = max((score / 100.0) * circumference, 1.0)
    gap = circumference - dash

    narrative_html = (
        f'<div style="font-size:14px;color:{p["ink_muted"]};'
        f'line-height:1.6;margin-top:8px;max-width:52ch">{narrative}</div>'
        if narrative
        else ""
    )

    return (
        f'<div class="mb-card mb-hero-card" style="padding:28px 32px;display:grid;'
        f"grid-template-columns:auto 1fr;gap:32px;align-items:center;"
        f'margin-bottom:18px">'
        f'<div style="position:relative;width:168px;height:168px;flex-shrink:0">'
        f'<svg viewBox="0 0 168 168" style="width:168px;height:168px;'
        f'transform:rotate(-90deg)">'
        f'<circle cx="84" cy="84" r="{r}" fill="none" stroke="{p["border"]}" '
        'stroke-width="9"/>'
        f'<circle cx="84" cy="84" r="{r}" fill="none" stroke="{color}" '
        f'stroke-width="9" stroke-linecap="round" '
        f'stroke-dasharray="{dash:.1f} {gap:.1f}"/>'
        "</svg>"
        '<div style="position:absolute;inset:0;display:flex;'
        'flex-direction:column;align-items:center;justify-content:center">'
        f'<div class="mb-numeric" style="font-size:50px;font-weight:700;'
        f'color:{p["ink"]};line-height:1">{score:.0f}</div>'
        f'<div style="font-size:11.5px;color:{p["ink_muted"]}">out of 100</div>'
        f"<span style=\"margin-top:9px;font-family:'Fraunces',serif;"
        f"font-weight:560;font-size:10.5px;text-transform:uppercase;"
        f"letter-spacing:0.05em;color:{color};background:{color}22;"
        f'padding:4px 11px;border-radius:20px">{band}</span>'
        "</div></div>"
        f'<div><div style="font-size:15px;font-weight:600;color:{p["ink"]}">'
        "Financial resilience</div>"
        f"{narrative_html}</div>"
        "</div>"
    )


def kpi_tile_html(label: str, value: str, context: str, band: str = "Stable") -> str:
    """Return HTML for one KPI tile with a left-border risk-band accent."""
    p = palette()
    color = band_color(band, p)
    return (
        f'<div class="mb-card mb-numeric" style="padding:16px 18px;'
        f'border-left:3px solid {color}">'
        f'<div style="font-size:11px;text-transform:uppercase;'
        f'letter-spacing:0.05em;color:{p["ink_muted"]};margin-bottom:8px">'
        f"{label}</div>"
        f'<div style="font-size:24px;font-weight:600;color:{p["ink"]}">{value}</div>'
        f'<div style="font-size:12px;color:{p["ink_muted"]};margin-top:4px">'
        f"{context}</div>"
        "</div>"
    )


def kpi_grid_html(tiles: list[str]) -> str:
    """Return HTML wrapping KPI tiles in a responsive grid."""
    return (
        '<div class="mb-kpi-grid" style="display:grid;'
        "grid-template-columns:repeat(4,1fr);"
        'gap:14px;margin-bottom:18px">' + "".join(tiles) + "</div>"
    )


# ---------------------------------------------------------------------------
# Score driver bars
# ---------------------------------------------------------------------------

_DRIVER_META: list[tuple[str, str]] = [
    ("Emergency runway", "emergency_runway_score"),
    ("Essential spending", "essential_spending_score"),
    ("Debt service", "debt_service_score"),
    ("Monthly surplus", "surplus_score"),
    ("Credit dependency", "credit_dependency_score"),
]


def _driver_band(score: float) -> str:
    if score >= 65:
        return "Stable"
    if score >= 35:
        return "Watch"
    return "Critical"


def driver_bars_html(scored_row: Any) -> str:
    """Return HTML for the five score-driver progress bars card."""
    p = palette()
    rows = []
    for name, key in _DRIVER_META:
        score = _safe_float(scored_row, key)
        pct = max(0, min(100, round(score)))
        color = band_color(_driver_band(score), p)
        rows.append(
            '<div style="margin-bottom:14px">'
            '<div style="display:flex;justify-content:space-between;'
            f'align-items:center;margin-bottom:5px">'
            f'<span style="font-size:13px;font-weight:500;color:{p["ink"]}">'
            f"{name}</span>"
            f'<span class="mb-numeric" style="font-size:11.5px;font-weight:700;'
            f"color:{color};background:{color}22;padding:2px 9px;"
            f'border-radius:20px">{score:.0f}</span>'
            "</div>"
            f'<div style="height:6px;background:{p["border"]};border-radius:100px;'
            'overflow:hidden">'
            f'<div style="height:100%;border-radius:100px;width:{pct}%;'
            f'background:{color}"></div></div></div>'
        )
    return f'<div class="mb-card" style="padding:20px 22px">{"".join(rows)}</div>'


# ---------------------------------------------------------------------------
# Spending breakdown — ranked list (donut chart lives in charts.py)
# ---------------------------------------------------------------------------


def spending_rank_row_html(label: str, amount: float, share: float, color: str) -> str:
    """Return HTML for one ranked-list row in the spending breakdown card."""
    p = palette()
    pct = max(0.0, min(100.0, share * 100))
    return (
        '<div style="display:grid;grid-template-columns:110px 1fr 90px;'
        'align-items:center;gap:12px;margin-bottom:12px">'
        f'<div style="font-size:13.5px;font-weight:500;color:{p["ink"]}">{label}</div>'
        f'<div style="height:6px;border-radius:3px;background:{p["border"]};'
        'overflow:hidden">'
        f'<div style="height:100%;border-radius:3px;width:{pct:.1f}%;'
        f'background:{color}"></div></div>'
        f'<div class="mb-numeric" style="font-size:13.5px;font-weight:500;'
        f'color:{p["ink"]};text-align:right">£{amount:,.0f}</div>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------


def page_title(title: str, subtitle: str = "") -> None:
    """Render the Fraunces page H1 + muted subtitle."""
    p = palette()
    sub_html = (
        f'<p style="margin:6px 0 0;color:{p["ink_muted"]};font-size:14px;'
        f'max-width:70ch">{subtitle}</p>'
        if subtitle
        else ""
    )
    st.markdown(
        f'<div style="margin-bottom:24px">'
        f'<h1 style="font-size:27px;font-weight:600;color:{p["ink"]};'
        f'margin:0">{title}</h1>'
        f"{sub_html}</div>",
        unsafe_allow_html=True,
    )


def zone_label(text: str) -> None:
    """Render a small uppercase zone label above a group of cards."""
    p = palette()
    st.markdown(
        f'<div style="font-size:12.5px;font-weight:600;text-transform:uppercase;'
        f'letter-spacing:0.05em;color:{p["ink_muted"]};margin:28px 0 12px">'
        f"{text}</div>",
        unsafe_allow_html=True,
    )


def page_footer(version: str) -> None:
    """Render the slim global footer."""
    p = palette()
    st.markdown(
        f'<div style="margin-top:2.5rem;padding:1.1rem 0;'
        f"border-top:1px solid {p['border']};font-size:11.5px;"
        f'color:{p["ink_muted"]};text-align:center;line-height:1.6">'
        f"MoneyBuffer UK &nbsp;&middot;&nbsp; Educational prototype "
        f"&nbsp;&middot;&nbsp; v{version} &nbsp;&middot;&nbsp; "
        "Not financial advice &nbsp;&middot;&nbsp; "
        "Not a guaranteed scam detector<br>"
        "Outputs are illustrative only. Always verify important information "
        "independently. See Learn &amp; Disclosures for full scope."
        "</div>",
        unsafe_allow_html=True,
    )


def adjust_banner_html(selected_type: str, *, is_uploaded: bool = False) -> str:
    """Return HTML for the score-adjustment info banner."""
    p = palette()
    description = (
        f"Viewing <strong>{selected_type}</strong>, loaded from your CSV. "
        if is_uploaded
        else f"Viewing the <strong>{selected_type}</strong> demo profile — "
        "fictional data for illustration only. "
    )
    return (
        f'<div style="background:{p["gold_tint"]};border:1px solid {p["border"]};'
        f"border-left:3px solid {p['gold']};border-radius:10px;"
        f"padding:11px 16px;font-size:13px;color:{p['ink']};"
        'margin-bottom:14px;line-height:1.6">'
        f"{description}"
        "Tick <strong>Edit my inputs</strong> below to enter your own income, "
        "bills and savings and see your personalised score."
        "</div>"
    )


def warning_banner(text: str) -> None:
    """Render a full-width warning notice with a left accent border."""
    p = palette()
    st.markdown(
        f'<div style="background:{p["watch_tint"]};border:1px solid {p["border"]};'
        f"border-left:3px solid {p['watch']};border-radius:10px;"
        f"padding:11px 15px;font-size:13px;color:{p['ink']};"
        'margin-bottom:16px;line-height:1.6">'
        f"{text}</div>",
        unsafe_allow_html=True,
    )


def hint_html(text: str) -> str:
    """Return HTML for an improvement-hint card with a left accent."""
    p = palette()
    return (
        f'<div style="background:{p["stable_tint"]};border:1px solid {p["border"]};'
        f"border-left:3px solid {p['stable']};border-radius:10px;"
        f"padding:12px 16px;font-size:13px;color:{p['ink']};"
        'margin:6px 0 12px;line-height:1.6">'
        f"{text}</div>"
    )


def cross_alert_html(text: str) -> str:
    """Return HTML for the combined financial + scam risk alert card."""
    p = palette()
    return (
        f'<div style="background:{p["critical_tint"]};border:1px solid {p["border"]};'
        f"border-left:4px solid {p['critical']};border-radius:10px;"
        f"padding:12px 15px;color:{p['ink']};font-size:13px;"
        'margin:0.75rem 0 1rem;line-height:1.6">'
        f"<strong>Combined risk notice:</strong> {text}</div>"
    )


def explain_bullets_html(reasons: list[str]) -> str:
    """Return HTML for score-explanation bullet rows."""
    p = palette()
    items = []
    for i, r in enumerate(reasons):
        border = "none" if i == len(reasons) - 1 else f"1px solid {p['border']}"
        items.append(
            f'<div style="padding:9px 0;font-size:13.5px;color:{p["ink"]};'
            f'line-height:1.6;border-bottom:{border}">{r}</div>'
        )
    return "".join(items)


def red_flag_items_html(red_flags: list[dict]) -> str:
    """Return HTML for detected scam red-flag items."""
    p = palette()
    if not red_flags:
        return (
            f'<div style="background:{p["surface_raised"]};'
            f"border:1px dashed {p['border']};border-radius:10px;"
            f'padding:12px 15px;font-size:13px;color:{p["ink_muted"]}">'
            "No major rule-based red flags were detected.</div>"
        )
    items = []
    for flag in red_flags:
        matches_str = ", ".join(str(m) for m in flag["matches"])
        items.append(
            f'<div class="mb-card" style="border-left:3px solid {p["critical"]};'
            'padding:10px 14px;margin-bottom:6px;font-size:13px">'
            f"<strong>{flag['label']}:</strong> {matches_str}</div>"
        )
    return "".join(items)


_ACTION_KEY: dict[str, str] = {
    "urgent": "critical",
    "medium": "watch",
    "positive": "stable",
}


def action_cards_html(
    actions: list[str],
    style: str = "medium",
    empty_message: str = "No action prompts from the current inputs.",
) -> str:
    """Return HTML for a list of risk-band-coloured action items."""
    p = palette()
    if not actions:
        return (
            f'<div style="background:{p["surface_raised"]};'
            f"border:1px dashed {p['border']};border-radius:10px;"
            f'padding:13px 15px;font-size:13px;color:{p["ink_muted"]}">'
            f"{empty_message}</div>"
        )
    color = p[_ACTION_KEY.get(style, "watch")]
    cards = []
    for action in actions:
        cards.append(
            f'<div class="mb-card" style="border-left:3px solid {color};'
            "padding:12px 16px;margin-bottom:7px;font-size:13.5px;"
            f'color:{p["ink"]};line-height:1.6">{action}</div>'
        )
    return "".join(cards)


def support_link_card_html(name: str, url: str, use_case: str, reason: str = "") -> str:
    """Return HTML for a support-resource link card."""
    p = palette()
    reason_html = (
        f'<div style="font-size:11px;color:{p["ink_muted"]};margin-top:2px">'
        f"Why shown: {reason}</div>"
        if reason
        else ""
    )
    return (
        f'<div class="mb-card" style="padding:12px 15px;margin-bottom:8px">'
        f'<div style="font-size:13.5px;font-weight:600">'
        f'<a href="{url}" target="_blank" style="color:{p["teal"]};'
        f'text-decoration:none">{name}</a></div>'
        f'<div style="font-size:12.5px;color:{p["ink_muted"]};margin:3px 0 2px">'
        f"{use_case}</div>{reason_html}</div>"
    )


def band_comparison_html(baseline_band: str, stressed_band: str) -> str:
    """Return HTML for the baseline vs stressed band chip row."""
    p = palette()

    def _chip(label: str, band: str) -> str:
        color = band_color(band, p)
        return (
            f'<span style="display:inline-flex;align-items:center;gap:6px;'
            f"padding:5px 14px;border-radius:100px;font-size:12px;"
            f'font-weight:600;background:{color}22;color:{color}">'
            f'<span style="font-size:10px;font-weight:700;text-transform:'
            f'uppercase;letter-spacing:.06em;margin-right:2px">{label}</span>'
            f"{band}</span>"
        )

    return (
        '<div style="display:flex;gap:10px;margin:0.75rem 0 1rem;'
        f'flex-wrap:wrap">{_chip("Baseline", baseline_band)}'
        f"{_chip('Stressed', stressed_band)}</div>"
    )


def comparison_cards_html(comparison: Any) -> str:
    """Return a before/after card pair for the stress-test comparison."""
    p = palette()
    b_score = float(comparison["baseline_score"])
    s_score = float(comparison["stressed_score"])
    delta = s_score - b_score
    delta_color = p["stable"] if delta >= 0 else p["critical"]
    delta_sign = "+" if delta >= 0 else ""

    b_sur = float(comparison["baseline_monthly_surplus"])
    s_sur = float(comparison["stressed_monthly_surplus"])
    b_run = float(comparison["baseline_runway_months"])
    s_run = float(comparison["stressed_runway_months"])

    def _card(label: str, score: float, sur: float, run: float, color: str) -> str:
        return (
            f'<div class="mb-card mb-numeric" style="border-top:3px solid {color};'
            'padding:18px 20px">'
            f'<div style="font-size:10px;font-weight:700;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:{p["ink_muted"]};margin-bottom:8px">'
            f"{label}</div>"
            f'<div style="font-size:36px;font-weight:700;color:{p["ink"]};'
            f'line-height:1">{score:.1f}</div>'
            f'<div style="font-size:11px;color:{p["ink_muted"]};'
            'margin-bottom:12px">out of 100</div>'
            f'<div style="font-size:12px;color:{p["ink_muted"]}">Surplus: '
            f'<strong style="color:{p["ink"]}">£{sur:,.0f}</strong></div>'
            f'<div style="font-size:12px;color:{p["ink_muted"]};margin-top:4px">'
            f'Runway: <strong style="color:{p["ink"]}">{run:.1f} mo</strong></div>'
            "</div>"
        )

    arrow = (
        '<div style="display:flex;flex-direction:column;align-items:center;'
        'justify-content:center;gap:4px;padding-top:18px;min-width:60px">'
        f'<div style="font-size:13px;font-weight:700;color:{delta_color}">'
        f"{delta_sign}{delta:.1f}</div>"
        f'<div style="font-size:9.5px;color:{p["ink_muted"]};'
        'text-transform:uppercase;letter-spacing:.05em">score</div></div>'
    )

    return (
        '<div class="mb-comparison-grid" style="display:grid;'
        "grid-template-columns:1fr auto 1fr;"
        'gap:12px;align-items:start;margin-bottom:16px">'
        + _card("Before — Baseline", b_score, b_sur, b_run, p["stable"])
        + arrow
        + _card("After — Stressed", s_score, s_sur, s_run, delta_color)
        + "</div>"
    )


_SCAM_ACTION_LABEL: dict[str, str] = {
    "High": "Stop and verify before acting",
    "Severe": "Stop and verify before acting",
    "Medium": "Be cautious — check before responding",
    "Low": "Lower risk — but always stay alert",
}


def scam_risk_card_html(scam_result: dict) -> str:
    """Return the scam-risk result card, including the measured detection caveat."""
    p = palette()
    score = int(scam_result.get("risk_score", 0))
    band = str(scam_result.get("risk_band", "Medium"))
    scam_type = str(scam_result.get("scam_type", "Unknown"))
    n_flags = len(scam_result.get("red_flags", []))
    color = scam_band_color(band, p)
    action_label = _SCAM_ACTION_LABEL.get(band, "Be cautious — check before responding")
    flag_word = "flag" if n_flags == 1 else "flags"

    return (
        f'<div class="mb-card mb-numeric" style="padding:20px 26px;'
        f"border-left:3px solid {color};display:flex;align-items:center;"
        'gap:22px;flex-wrap:wrap;margin-bottom:16px">'
        f'<div style="text-align:center;flex-shrink:0">'
        f'<div style="font-size:44px;font-weight:700;color:{p["ink"]};'
        f'line-height:1">{score}<span style="font-size:14px;'
        f'color:{p["ink_muted"]};font-weight:400"> / 100</span></div>'
        f"<span style=\"font-family:'Fraunces',serif;font-weight:560;"
        f"font-size:10.5px;text-transform:uppercase;letter-spacing:0.05em;"
        f"color:{color};background:{color}22;padding:4px 11px;"
        f'border-radius:20px;display:inline-block;margin-top:6px">'
        f"{band} risk</span>"
        "</div>"
        f'<div style="flex:1;min-width:180px">'
        f'<div style="font-size:13px;color:{p["ink_muted"]};margin-bottom:8px">'
        f"{scam_type} &middot; {n_flags} red {flag_word} detected</div>"
        f'<div style="font-size:13px;color:{p["ink"]};font-weight:600">'
        f"{action_label}</div>"
        f'<div style="font-size:12px;color:{p["ink_muted"]};margin-top:10px;'
        f'padding-top:10px;border-top:1px solid {p["border"]}">'
        "Detects roughly 22% of scam messages and flags about 10% of "
        "legitimate ones in independent testing — treat this as a prompt "
        "to verify, not a guarantee.</div>"
        "</div></div>"
    )
