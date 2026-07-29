"""
dashboard/utils/charts.py
──────────────────────────
Plotly chart helpers for the LogPulse dashboard.
All charts use a consistent dark theme.
"""
from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go

PALETTE = ["#e94560", "#0f3460", "#533483", "#16213e", "#1a1a2e", "#e2b96f"]
DARK_BG = "#16213e"
GRID_COLOR = "#2d3561"
TEXT_COLOR = "#ffffff"

LAYOUT_DEFAULTS = dict(
    paper_bgcolor=DARK_BG,
    plot_bgcolor=DARK_BG,
    font=dict(color=TEXT_COLOR, family="sans-serif"),
    margin=dict(l=30, r=30, t=40, b=30),
)


def level_pie_chart(distribution: list[dict]) -> go.Figure:
    """Donut chart for log level distribution."""
    labels = [d["log_level"] or "UNKNOWN" for d in distribution]
    values = [d["count"] for d in distribution]

    level_colors = {
        "INFO": "#3dd56d", "WARNING": "#e2b96f",
        "ERROR": "#e94560", "DEBUG": "#74b9ff",
        "CRITICAL": "#a29bfe", "UNKNOWN": "#636e72",
    }
    marker_colors = [level_colors.get(l, "#636e72") for l in labels]

    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.55, marker_colors=marker_colors,
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
    ))
    fig.update_layout(
        title="Log Level Distribution",
        legend=dict(orientation="h", yanchor="bottom", y=-0.3),
        **LAYOUT_DEFAULTS,
    )
    return fig


def services_bar_chart(services: list[dict], top_n: int = 10) -> go.Figure:
    """Horizontal bar chart for top services."""
    top = services[:top_n]
    names = [s["service_name"] or "unknown" for s in reversed(top)]
    counts = [s["log_count"] for s in reversed(top)]

    fig = go.Figure(go.Bar(
        x=counts, y=names, orientation="h",
        marker_color="#e94560",
        hovertemplate="<b>%{y}</b><br>Logs: %{x}<extra></extra>",
    ))
    fig.update_layout(
        title=f"Top {top_n} Services by Log Volume",
        xaxis_title="Log Count",
        yaxis_title="Service",
        yaxis=dict(gridcolor=GRID_COLOR),
        xaxis=dict(gridcolor=GRID_COLOR),
        **LAYOUT_DEFAULTS,
    )
    return fig


def trends_line_chart(trends: list[dict]) -> go.Figure:
    """Line chart for daily log volume."""
    dates = [t["date"] for t in trends]
    counts = [t["log_count"] for t in trends]

    fig = go.Figure(go.Scatter(
        x=dates, y=counts, mode="lines+markers",
        line=dict(color="#e94560", width=2),
        marker=dict(size=6, color="#e2b96f"),
        fill="tozeroy", fillcolor="rgba(233,69,96,0.1)",
        hovertemplate="<b>%{x}</b><br>Logs: %{y}<extra></extra>",
    ))
    fig.update_layout(
        title="Daily Log Volume Trend",
        xaxis_title="Date",
        yaxis_title="Log Count",
        xaxis=dict(gridcolor=GRID_COLOR),
        yaxis=dict(gridcolor=GRID_COLOR),
        **LAYOUT_DEFAULTS,
    )
    return fig


def errors_bar_chart(errors: list[dict], top_n: int = 10) -> go.Figure:
    """Bar chart for top error messages."""
    top = errors[:top_n]
    msgs = [e["message"][:40] + "..." if len(e["message"]) > 40 else e["message"] for e in reversed(top)]
    occ = [e["occurrence"] for e in reversed(top)]

    fig = go.Figure(go.Bar(
        x=occ, y=msgs, orientation="h",
        marker_color="#533483",
        hovertemplate="<b>%{y}</b><br>Occurrences: %{x}<extra></extra>",
    ))
    fig.update_layout(
        title=f"Top {top_n} Error Messages",
        xaxis_title="Occurrences",
        xaxis=dict(gridcolor=GRID_COLOR),
        yaxis=dict(gridcolor=GRID_COLOR),
        **LAYOUT_DEFAULTS,
    )
    return fig


def summary_gauge(label: str, value: int, total: int, color: str = "#e94560") -> go.Figure:
    """Small gauge chart for a single metric."""
    pct = (value / total * 100) if total > 0 else 0
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": label, "font": {"color": TEXT_COLOR, "size": 14}},
        number={"font": {"color": TEXT_COLOR}},
        gauge={
            "axis": {"range": [0, max(total, 1)], "tickcolor": TEXT_COLOR},
            "bar": {"color": color},
            "bgcolor": DARK_BG,
            "borderwidth": 1,
            "bordercolor": GRID_COLOR,
        },
    ))
    fig.update_layout(height=200, margin=dict(l=20, r=20, t=40, b=10), **LAYOUT_DEFAULTS)
    return fig
