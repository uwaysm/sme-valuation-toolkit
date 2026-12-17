"""Unlevered cash flows, financing costs and terminal value cross-checks."""

from dataclasses import dataclass
from math import isfinite

import pandas as pd

from .models import Case


def forecast(case: Case) -> pd.DataFrame:
    """Apply constant annual drivers. No immediate tax credit on losses."""
    f = case.forecast
    latest = case.history[-1]
    rows = []
    revenue = latest.revenue
    for year in range(latest.year + 1, latest.year + 1 + f.years):
        revenue *= 1 + f.growth
        ebitda = revenue * f.margin
        da = revenue * f.depreciation
        ebit = ebitda - da
        tax = max(0, ebit) * f.tax
        capex = revenue * f.capex
        nwc = revenue * f.change_nwc
        fcff = ebit - tax + da - capex - nwc
        rows.append([year, revenue, ebitda, da, ebit, tax, capex, nwc, fcff])
    return pd.DataFrame(
        rows,
        columns=[
            "Year",
            "Revenue",
            "EBITDA",
            "D&A",
            "EBIT",
            "Tax",
            "Capex",
            "Change in NWC",
            "FCFF",
        ],
    )


def wacc(case: Case) -> dict[str, float]:
    """Build up required returns and weighted contributions."""
    c = case.capital
    equity = (
        c.risk_free + c.beta * c.equity_premium + c.size_premium + c.company_premium
    )
    debt = c.debt_cost * (1 - case.forecast.tax)
    return {
        "Risk-free rate": c.risk_free,
        "Equity risk premium": c.equity_premium,
        "Beta": c.beta,
        "Size premium": c.size_premium,
        "Company premium": c.company_premium,
        "Cost of equity": equity,
        "Pre-tax debt cost": c.debt_cost,
        "Tax rate": case.forecast.tax,
        "After-tax debt cost": debt,
        "Equity weight": c.equity_weight,
        "Debt weight": c.debt_weight,
        "Weighted equity": c.equity_weight * equity,
        "Weighted debt": c.debt_weight * debt,
        "WACC": c.equity_weight * equity + c.debt_weight * debt,
    }


@dataclass(frozen=True)
class DCF:
    pv_flows: float
    terminal: float
    pv_terminal: float
    enterprise: float
    equity: float
    implied_multiple: float
    implied_growth: float


def discount(
    flows: pd.DataFrame,
    rate: float,
    growth: float,
    multiple: float,
    method: str,
    net_debt: float,
    mid_year: bool = False,
) -> DCF:
    """Mid-year timing shifts operating cash flows, including the perpetuity, but not the exit sale."""
    if not isfinite(rate) or rate <= 0:
        raise ValueError("WACC must be positive and finite")
    if rate <= growth:
        raise ValueError("WACC must exceed terminal growth")
    if not isfinite(multiple) or multiple <= 0:
        raise ValueError("Exit multiple must be positive and finite")
    last = flows.iloc[-1]
    cash, earnings = last["FCFF"], last["EBITDA"]
    if cash <= 0 or earnings <= 0:
        raise ValueError(
            "Terminal FCFF and EBITDA must be positive for the cross-checks"
        )
    gordon = cash * (1 + growth) / (rate - growth)
    sale = earnings * multiple
    shift = 0.5 if mid_year else 0
    pv = sum(
        amount / (1 + rate) ** (year - shift)
        for year, amount in enumerate(flows["FCFF"], 1)
    )
    # Express both terminal values at the end of the final forecast year.
    factor = (1 + rate) ** shift
    terminal = gordon * factor if method == "Gordon growth" else sale
    pv_terminal = terminal / (1 + rate) ** len(flows)
    ev = pv + pv_terminal
    if not isfinite(ev):
        raise ValueError("Forecast exceeds the supported numeric range")
    return DCF(
        pv,
        terminal,
        pv_terminal,
        ev,
        ev - net_debt,
        gordon * factor / earnings,
        (rate * sale - cash * factor) / (sale + cash * factor),
    )
