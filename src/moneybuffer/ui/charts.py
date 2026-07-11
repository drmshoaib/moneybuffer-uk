"""Plotly chart builders for the "Statement Rail" design system.

Every figure is themed explicitly from ``moneybuffer.ui.theme.palette()``
rather than Streamlit's ``theme="streamlit"`` auto-theming, which is
documented to override ``plot_bgcolor``/``paper_bgcolor`` regardless of
what the figure's own template specifies. Callers must render these with
``st.plotly_chart(fig, theme=None, config={"displayModeBar": False})``.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from moneybuffer.ui.theme import palette

_FONT_FAMILY = "Inter, -apple-system, 'Segoe UI', sans-serif"


def _rgba(hex_color: str, alpha: float) -> str:
    """Return an ``rgba()`` string for a ``#RRGGBB`` colour.

    Plotly's colour validators (e.g. ``fillcolor``) accept 6-digit hex,
    named CSS colours, or rgb/rgba/hsl/hsla strings — but not the 8-digit
    ``#RRGGBBAA`` hex-plus-alpha shorthand used in the HTML/CSS components
    elsewhere in this design system.
    """
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _base_layout(p: dict[str, str]) -> dict[str, Any]:
    return dict(
        plot_bgcolor=p["surface"],
        paper_bgcolor=p["surface"],
        font=dict(family=_FONT_FAMILY, size=12, color=p["ink"]),
        margin={"l": 24, "r": 24, "t": 20, "b": 24},
        showlegend=False,
    )


def spending_donut_chart(scored_row: Any) -> go.Figure:
    """Return a donut chart of essentials/discretionary/debt spend shares.

    Income is excluded from the donut (it is the denominator, shown as
    plain text alongside the chart) — only the three spend categories are
    shown, each with a fixed colour reused everywhere they reappear
    (Stress Test, PDF/text exports).
    """
    p = palette()
    essentials = float(scored_row["essential_spending"])
    debt = float(scored_row["debt_repayments"])
    discretionary = float(scored_row["discretionary_spending"]) + float(
        scored_row["subscriptions"]
    )
    total = essentials + debt + discretionary

    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Essentials", "Discretionary", "Debt"],
                values=[essentials, discretionary, debt],
                hole=0.72,
                marker=dict(
                    colors=[p["ink_muted"], p["gold"], p["critical"]],
                    line=dict(color=p["surface"], width=2),
                ),
                textinfo="none",
                hovertemplate="%{label}: £%{value:,.0f}<extra></extra>",
                sort=False,
            )
        ]
    )
    fig.update_layout(
        annotations=[
            dict(
                text=f"£{total:,.0f}<br><span style='font-size:11px'>"
                "total monthly spend</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=20, color=p["ink"], family=_FONT_FAMILY),
            )
        ],
        **_base_layout(p),
    )
    return fig


def stress_dumbbell_chart(
    comparison: pd.Series,
    title: str = "Baseline → Stressed",
) -> go.Figure:
    """Return a dumbbell (lollipop) before/after comparison chart.

    One row per metric (resilience score, monthly surplus, runway months):
    a hollow baseline marker connected by a line to a filled stressed
    marker, coloured green if the movement is favourable and red if
    adverse, with a bold delta annotation at the row's right edge.
    """
    p = palette()
    rows = [
        (
            "Resilience score",
            float(comparison["baseline_score"]),
            float(comparison["stressed_score"]),
            lambda d: f"{d:+.1f} pts",
        ),
        (
            "Monthly surplus",
            float(comparison["baseline_monthly_surplus"]),
            float(comparison["stressed_monthly_surplus"]),
            lambda d: f"£{d:+,.0f}/mo",
        ),
        (
            "Runway months",
            float(comparison["baseline_runway_months"]),
            float(comparison["stressed_runway_months"]),
            lambda d: f"{d:+.1f} mo",
        ),
    ]

    # Each row uses a fixed normalised x position (0.25 / 0.75) rather than
    # the metrics' raw values: score points, £, and months share no common
    # scale, so plotting literal values on one shared axis lets a large-
    # magnitude row (surplus) visually collide with a small-magnitude row's
    # annotation. The actual numbers are still communicated precisely via
    # the delta annotation and hover text, not via on-screen distance.
    BASELINE_X, STRESSED_X = 0.25, 0.75

    fig = go.Figure()
    annotations = []
    for i, (label, baseline, stressed, fmt) in enumerate(reversed(rows)):
        delta = stressed - baseline
        color = p["stable"] if delta >= 0 else p["critical"]
        fig.add_trace(
            go.Scatter(
                x=[BASELINE_X, STRESSED_X],
                y=[i, i],
                mode="lines",
                line=dict(color=color, width=1.5),
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[BASELINE_X],
                y=[i],
                mode="markers",
                marker=dict(
                    color=p["surface"],
                    size=9,
                    line=dict(color=p["ink_muted"], width=1.5),
                ),
                hovertemplate=f"{label} baseline: {baseline:,.1f}<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[STRESSED_X],
                y=[i],
                mode="markers",
                marker=dict(color=color, size=10),
                hovertemplate=f"{label} stressed: {stressed:,.1f}<extra></extra>",
            )
        )
        annotations.append(
            dict(
                x=1.0,
                y=i,
                xref="paper",
                xanchor="right",
                text=f"<b>{fmt(delta)}</b>",
                showarrow=False,
                font=dict(size=12, color=color, family=_FONT_FAMILY),
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=p["ink_muted"])),
        annotations=annotations,
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(len(rows))),
            ticktext=[r[0] for r in reversed(rows)],
            showgrid=False,
            zeroline=False,
            range=[-0.6, len(rows) - 0.4],
        ),
        xaxis=dict(
            showgrid=False, zeroline=False, showticklabels=False, range=[0, 1.28]
        ),
        **_base_layout(p),
    )
    fig.update_layout(margin={"l": 130, "r": 90, "t": 40, "b": 24})
    return fig


def runway_benchmark_chart(
    trajectory: pd.DataFrame,
    benchmark_months: float = 6.0,
    depletion_month: int | None = None,
) -> go.Figure:
    """Return the savings-runway projection chart.

    Solid line while the balance still covers ``benchmark_months`` of
    essential spending; dashed and lower-opacity beyond that point, so the
    whole 12-month run reads as one continuous line rather than two
    different charts. A dashed reference line marks the recommended
    minimum runway, and an explicit marker + annotation calls out the
    depletion month when one exists within the projection window.
    """
    p = palette()
    months = trajectory["month"].tolist()
    balances = trajectory["savings_balance"].tolist()

    essential_spending = balances[0] / benchmark_months if benchmark_months else 0
    benchmark_balance = essential_spending * benchmark_months

    crossing_idx = len(months)
    for i, bal in enumerate(balances):
        if bal < benchmark_balance:
            crossing_idx = i
            break

    solid_months = months[: crossing_idx + 1]
    solid_balances = balances[: crossing_idx + 1]
    dashed_months = months[crossing_idx:]
    dashed_balances = balances[crossing_idx:]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=solid_months,
            y=solid_balances,
            mode="lines",
            line=dict(color=p["teal"], width=2),
            fill="tozeroy",
            fillcolor=_rgba(p["teal"], 0.08),
            hovertemplate="Month %{x}: £%{y:,.0f}<extra></extra>",
            name="Projected balance",
        )
    )
    if len(dashed_months) > 1:
        fig.add_trace(
            go.Scatter(
                x=dashed_months,
                y=dashed_balances,
                mode="lines",
                line=dict(color=p["teal"], width=2, dash="dot"),
                opacity=0.6,
                hovertemplate="Month %{x}: £%{y:,.0f}<extra></extra>",
                showlegend=False,
            )
        )

    fig.add_hline(
        y=benchmark_balance,
        line_dash="dash",
        line_color=p["ink_muted"],
        line_width=1,
        annotation_text="Recommended minimum runway",
        annotation_position="top left",
        annotation_font=dict(size=10, color=p["ink_muted"], family=_FONT_FAMILY),
    )

    if depletion_month is not None and depletion_month <= max(months):
        fig.add_trace(
            go.Scatter(
                x=[depletion_month],
                y=[0],
                mode="markers",
                marker=dict(color=p["critical"], size=9),
                hovertemplate=f"Runway ends: Month {depletion_month}<extra></extra>",
                showlegend=False,
            )
        )
        fig.add_annotation(
            x=depletion_month,
            y=0,
            text=f"Runway ends: Month {depletion_month}",
            showarrow=True,
            arrowhead=0,
            ay=-30,
            font=dict(size=11, color=p["critical"], family=_FONT_FAMILY),
        )

    fig.update_layout(
        xaxis=dict(title="Month", showgrid=False, zeroline=False),
        yaxis=dict(
            title="Savings balance (£)",
            showgrid=True,
            gridcolor=p["border"],
            zeroline=False,
        ),
        **_base_layout(p),
    )
    return fig
