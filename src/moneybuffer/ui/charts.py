"""Charts for the MoneyBuffer UK front end."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from moneybuffer.ui.theme import (
    AXIS,
    CHART_FONT,
    GRID,
    INK,
    INK_SECONDARY,
    SERIES_NOW,
    SERIES_SCENARIO,
)


def _path(
    start_savings: float, trajectory: pd.DataFrame
) -> tuple[list[int], list[float]]:
    """Return months and balances, starting today and going below zero when short."""

    months = [0, *[int(month) for month in trajectory["month"]]]
    balances = [
        float(start_savings),
        *[
            float(savings) - float(shortfall)
            for savings, shortfall in zip(
                trajectory["savings_balance"],
                trajectory["cumulative_shortfall"],
                strict=True,
            )
        ],
    ]
    return months, balances


def savings_path_chart(
    start_savings: float,
    baseline: pd.DataFrame,
    stressed: pd.DataFrame,
    three_months_of_essentials: float,
) -> go.Figure:
    """Plot savings over the coming year, as things are and in the scenario.

    A balance below zero is money that would have to be borrowed or left
    unpaid once savings have run out.
    """

    months, now = _path(start_savings, baseline)
    _, scenario = _path(start_savings, stressed)
    lowest = min(min(now), min(scenario), 0.0)
    highest = max(max(now), max(scenario), three_months_of_essentials, 1.0)
    pad = (highest - lowest) * 0.12

    figure = go.Figure()
    if lowest < 0:
        figure.add_hrect(
            y0=lowest - pad, y1=0, fillcolor="#c8372d", opacity=0.06, line_width=0
        )
        figure.add_annotation(
            x=0.2,
            y=lowest - pad,
            text="Below zero: borrowed or left unpaid",
            showarrow=False,
            xanchor="left",
            yanchor="bottom",
            yshift=4,
            font=dict(color=INK_SECONDARY, size=12),
        )
    if three_months_of_essentials > 0:
        figure.add_hline(
            y=three_months_of_essentials,
            line=dict(color=INK_SECONDARY, width=1.5, dash="dash"),
        )
        figure.add_annotation(
            x=12,
            y=three_months_of_essentials,
            text="3 months of essential costs",
            showarrow=False,
            xanchor="right",
            yanchor="bottom",
            yshift=2,
            bgcolor="rgba(255,255,255,0.85)",
            font=dict(color=INK_SECONDARY, size=12),
        )
    figure.add_trace(
        go.Scatter(
            x=months,
            y=now,
            name="As things are",
            legendrank=2,
            mode="lines",
            line=dict(color=SERIES_NOW, width=2),
            hovertemplate="£%{y:,.0f}<extra>As things are</extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=months,
            y=scenario,
            name="In this scenario",
            legendrank=1,
            mode="lines",
            line=dict(color=SERIES_SCENARIO, width=3),
            hovertemplate="£%{y:,.0f}<extra>In this scenario</extra>",
        )
    )
    figure.update_layout(
        height=380,
        margin=dict(l=64, r=16, t=40, b=48),
        font=dict(family=CHART_FONT, color=INK_SECONDARY, size=13),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#ffffff", font=dict(family=CHART_FONT, color=INK)),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color=INK),
        ),
        xaxis=dict(
            title="Months from today",
            range=[-0.2, 12.2],
            dtick=1,
            showgrid=False,
            linecolor=AXIS,
            fixedrange=True,
        ),
        yaxis=dict(
            range=[lowest - pad, highest + pad],
            tickprefix="£",
            tickformat=",.0f",
            gridcolor=GRID,
            zeroline=True,
            zerolinecolor=AXIS,
            fixedrange=True,
        ),
    )
    return figure
