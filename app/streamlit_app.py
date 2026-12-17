"""Interactive, offline analysis of the fictional Perth sample business."""

from pathlib import Path

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from sme_valuation.excel import workbook
from sme_valuation.football import aud, football_field
from sme_valuation.models import Case, load_case
from sme_valuation.valuation import METHODS, Valuation, evaluate

SAMPLE = Path(__file__).resolve().parents[1] / "cases/sample_sme_valuation.yaml"


def percent(label: str, value: float) -> float:
    return st.number_input(label + " (%)", value=round(value * 100, 6), step=0.25) / 100


def controls(case: Case) -> Case:
    """Collect all inputs before validating so errors leave controls available."""
    st.subheader("Valuation inputs")
    case.terminal_method = st.radio(
        "Terminal method",
        METHODS,
        index=METHODS.index(case.terminal_method),
        horizontal=True,
    )
    case.terminal_growth = percent("Terminal growth", case.terminal_growth)
    case.exit_multiple = st.number_input(
        "Exit EV/EBITDA (×)", value=case.exit_multiple, step=0.1
    )
    case.asking_price = st.number_input(
        "Asking price · EV (A$)",
        value=case.asking_price,
        step=50000.0,
        format="%.0f",
        placeholder="No asking price",
        help="Clear to hide the asking price line.",
    )
    case.mid_year = st.toggle("Mid-year discounting", value=case.mid_year)
    with st.expander("Forecast drivers"):
        f = case.forecast
        f.years = st.number_input("Years", min_value=1, max_value=50, value=f.years)
        f.growth = percent("Revenue growth", f.growth)
        f.margin = percent("EBITDA margin", f.margin)
        f.tax = percent("Tax rate", f.tax)
        st.caption("As a share of annual revenue")
        f.depreciation = percent("D&A", f.depreciation)
        f.capex = percent("Capex", f.capex)
        f.change_nwc = percent("Change in NWC", f.change_nwc)
    with st.expander("Cost of capital"):
        c = case.capital
        c.risk_free = percent("Risk-free rate", c.risk_free)
        c.beta = st.number_input("Beta", value=c.beta, step=0.05)
        c.equity_premium = percent("Equity risk premium", c.equity_premium)
        c.size_premium = percent("Size premium", c.size_premium)
        c.company_premium = percent("Company premium", c.company_premium)
        c.debt_cost = percent("Pre-tax cost of debt", c.debt_cost)
        c.debt_weight = percent("Debt weight", c.debt_weight)
        c.equity_weight = 1 - c.debt_weight
        st.caption(f"Equity weight {c.equity_weight:.2%}")
    with st.expander("Market multiples"):
        for label, bounds in [("EBITDA", case.ebitda_range), ("SDE", case.sde_range)]:
            for i, side in enumerate(["low", "high"]):
                bounds[i] = st.number_input(
                    f"{label} {side} (×)", value=bounds[i], step=0.1
                )
        case.owner_adjustment = st.number_input(
            "Owner adjustment (A$)", value=case.owner_adjustment, step=5000.0
        )
    return Case.model_validate(case.model_dump())


def heatmap(grid: pd.DataFrame, method: str) -> None:
    """Shade EV within each grid without a plotting backend."""
    st.markdown(f"**WACC × {method.lower()}**")
    lo, hi = grid.to_numpy().min(), grid.to_numpy().max()

    def shade(val: float) -> str:
        level = (val - lo) / (hi - lo) if hi > lo else 0.5
        return f"background-color: rgb({int(252 - 121 * level)}, {int(234 - 23 * level)}, {int(213 - 19 * level)})"

    # Keep numeric labels unique even when nearby rates round to the same text.
    style = (
        grid.style.map(shade)
        .format_index("{:.3%}", axis=0)
        .format_index("{:.3%}" if method == METHODS[0] else "{:.3f}×", axis=1)
        .format(aud)
        .set_properties(
            subset=([grid.index[2]], [grid.columns[2]]),
            **{"font-weight": "bold", "outline": "2px solid #00796b"},
        )
    )
    st.html('<div class="grid">' + style.to_html() + "</div>")


def details(v: Valuation) -> None:
    ranges, projection, capital, scenarios, market = st.tabs(
        [
            "Valuation ranges",
            "Forecast & FCF",
            "WACC & terminal value",
            "Sensitivities",
            "Comparables",
        ]
    )
    with ranges:
        with st.container(border=True):
            st.markdown("**Enterprise value by method**")
            st.plotly_chart(
                football_field(v),
                theme=None,
                config={"displayModeBar": False, "scrollZoom": False},
            )
            st.caption(
                "AUD millions · The circle marks the base DCF. The DCF range spans the selected sensitivity grid. Peer ranges span the middle 50% of observations."
            )
        st.dataframe(v.ranges.style.format({"Low": aud, "High": aud}), hide_index=True)
    with projection:
        st.markdown("**Unlevered cash flow forecast**")
        st.dataframe(v.flows.set_index("Year").T.style.format(aud))
        st.caption(
            "FCFF equals EBIT less cash tax, plus D&A, less capital expenditure and the increase in net working capital."
        )
        st.markdown("**Historical results**")
        st.dataframe(
            pd.DataFrame([a.model_dump() for a in v.case.history])
            .rename(columns={"year": "Year", "revenue": "Revenue", "ebitda": "EBITDA"})
            .set_index("Year")
            .style.format(aud)
        )
    with capital:
        left, right = st.columns(2)
        with left:
            st.markdown("**Cost of capital**")
            st.dataframe(
                pd.DataFrame(
                    [
                        (k, f"{val:.2f}" if k == "Beta" else f"{val:.3%}")
                        for k, val in v.costs.items()
                    ],
                    columns=["Component", "Value"],
                ),
                hide_index=True,
                height=565,
            )
        with right:
            st.markdown(f"**DCF bridge · {v.case.terminal_method}**")
            b = v.base
            bridge = {
                "Terminal value": b.terminal,
                "PV of terminal value": b.pv_terminal,
                "PV of forecast cash flows": b.pv_flows,
                "Enterprise value": b.enterprise,
                "Less net debt": v.case.net_debt,
                "Equity value": b.equity,
            }
            st.dataframe(
                pd.DataFrame(
                    [(k, aud(val)) for k, val in bridge.items()],
                    columns=["Component", "AUD"],
                ),
                hide_index=True,
            )
            st.markdown("**Terminal cross-checks**")
            st.write(
                f"Gordon growth implies an exit multiple of {b.implied_multiple:.2f}×. The exit multiple implies perpetual growth of {b.implied_growth:.2%}."
            )
    with scenarios:
        st.caption(
            "Enterprise value in AUD · Darker green indicates higher value. The outlined cell uses the current inputs."
        )
        for method, grid in v.grids.items():
            heatmap(grid, method)
    with market:
        st.markdown("**Valuation basis**")
        st.dataframe(
            v.market.style.format(
                {
                    "Basis": aud,
                    "Low": aud,
                    "High": aud,
                    "Low multiple": "{:.2f}×",
                    "High multiple": "{:.2f}×",
                }
            ),
            hide_index=True,
        )
        st.caption(
            "SDE adds the owner adjustment to latest EBITDA. Peer multiples apply to latest EBITDA or revenue."
        )
        st.dataframe(v.stats.set_index("Metric").style.format("{:.3f}×"))
        st.dataframe(v.peers.set_index(v.peers.columns[0]).style.format("{:.2f}×"))


def main() -> None:
    st.set_page_config(page_title="SME Valuation Toolkit", layout="wide")
    st.html("""
    <style>
    .block-container {padding-top: 3.7rem; padding-bottom: 2rem}
    .brand {font-size:.76rem;letter-spacing:.14em;font-weight:750;color:#00796b}
    .cards {display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:12px}
    .cards section {border:1px solid #dce5e9;border-radius:12px;padding:16px}
    .cards section:first-child {background:#113d46;color:white;border-color:#113d46}
    .cards small {font-size:.84rem;opacity:.88}
    .cards b {display:block;font-size:clamp(20px,2vw,30px);letter-spacing:-.035em;font-variant-numeric:tabular-nums}
    .grid {overflow-x:auto;margin-bottom:1.2rem}
    .grid table {width:100%;text-align:right;font-size:.92rem;font-variant-numeric:tabular-nums}
    .grid td,.grid th {padding:.7rem;border:2px solid white;text-align:right}
    </style>""")
    try:
        with st.sidebar:
            case = controls(load_case(SAMPLE))
        v = evaluate(case)
    except ValidationError as exc:
        for error in exc.errors():
            st.error(" · ".join(map(str, error["loc"])) + " " + error["msg"])
        return
    except (ValueError, OSError, OverflowError) as exc:
        st.error(str(exc))
        return
    title, download = st.columns([4, 1], vertical_alignment="center")
    with title:
        st.html('<div class="brand">SME VALUATION TOOLKIT</div>')
        st.header(case.name, anchor=False)
        st.caption(
            f"Fictional sample · Perth, WA · AUD · FY{case.history[-1].year} actuals · {case.terminal_method}"
        )
    with download:
        st.download_button(
            "Export Excel",
            workbook(v),
            "valuation.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            on_click="ignore",
            icon=":material/download:",
        )
    cards = [
        ("DCF enterprise value", aud(v.base.enterprise)),
        ("DCF equity value", aud(v.base.equity)),
        ("WACC", f"{v.rate:.3%}"),
        ("Implied EV/EBITDA", f"{v.base.implied_multiple:.2f}×"),
    ]
    st.html(
        '<div class="cards">'
        + "".join(
            f"<section><small>{label}</small><b>{value}</b></section>"
            for label, value in cards
        )
        + "</div>"
    )
    details(v)


if __name__ == "__main__":
    main()
