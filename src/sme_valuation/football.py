"""Football-field chart of enterprise value ranges."""

import plotly.graph_objects as go

from .valuation import Valuation


def aud(value: float) -> str:
    return f"A${value:,.0f}"


def football_field(v: Valuation) -> go.Figure:
    """Show the DCF scenario envelope alongside market estimates."""
    data = v.ranges
    labels = [f"{aud(lo)} – {aud(hi)}" for lo, hi in zip(data.Low, data.High)]
    colours = ["#00796B", "#3270AB", "#3270AB", "#7666AB", "#7666AB"]
    fig = go.Figure(
        go.Bar(
            y=data.Method,
            base=data.Low,
            x=data.High - data.Low,
            marker_color=colours,
            orientation="h",
            width=0.46,
            customdata=labels,
            hovertemplate="%{y}<br>%{customdata}<extra></extra>",
        )
    )
    for key, anchor, shift in [("Low", "right", -7), ("High", "left", 7)]:
        for name, amount in zip(data.Method, data[key]):
            fig.add_annotation(
                x=amount,
                y=name,
                text=f"${amount / 1e6:.2f}m",
                xanchor=anchor,
                xshift=shift,
                showarrow=False,
                font={"size": 12, "color": "#283D51"},
            )
    fig.add_scatter(
        x=[v.base.enterprise],
        y=["DCF"],
        mode="markers",
        marker={"color": "white", "size": 10, "line": {"color": "#00574F", "width": 2}},
        hovertemplate="Base DCF · " + aud(v.base.enterprise) + "<extra></extra>",
    )
    ask = v.case.asking_price
    if ask is not None:
        fig.add_vline(
            x=ask,
            line_dash="dot",
            line_width=2,
            line_color="#BC541E",
            annotation_text=f"Asking ${ask / 1e6:.2f}m",
            annotation_position="top",
            annotation_font_color="#99411A",
        )
    low = min(data.Low.min(), ask) if ask is not None else data.Low.min()
    high = max(data.High.max(), ask) if ask is not None else data.High.max()
    pad = (high - low) * 0.21 or 1
    fig.update_layout(
        height=310,
        margin={"l": 0, "r": 10, "b": 32, "t": 32},
        showlegend=False,
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"color": "#294158", "size": 13},
        xaxis={
            "range": [low - pad, high + pad],
            "tickprefix": "$",
            "tickformat": ".2s",
            "gridcolor": "#E6EBEF",
            "zeroline": False,
        },
        yaxis={"autorange": "reversed", "showgrid": False, "automargin": True},
    )
    return fig
