"""Shared analysis used by the CLI, dashboard and workbook."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .dcf import DCF, discount, forecast, wacc
from .models import Case
from .multiples import multiples, read_peers, statistics
from .sensitivity import sensitivity

METHODS = ("Gordon growth", "Exit multiple")


@dataclass
class Valuation:
    case: Case
    flows: pd.DataFrame
    costs: dict[str, float]
    rate: float
    scenarios: dict[str, DCF]
    grids: dict[str, pd.DataFrame]
    peers: pd.DataFrame
    stats: pd.DataFrame
    market: pd.DataFrame
    ranges: pd.DataFrame

    @property
    def base(self) -> DCF:
        return self.scenarios[self.case.terminal_method]


def evaluate(case: Case, override: float | None = None) -> Valuation:
    """Use a WACC override consistently while retaining the calculated build-up."""
    costs = wacc(case)
    rate = costs["WACC"] if override is None else override
    flows = forecast(case)
    scenarios = {
        method: discount(
            flows,
            rate,
            case.terminal_growth,
            case.exit_multiple,
            method,
            case.net_debt,
            case.mid_year,
        )
        for method in METHODS
    }
    grids = {method: sensitivity(case, flows, rate, method) for method in METHODS}
    peers = read_peers(Path(case.comparables))
    stats = statistics(peers)
    market = multiples(case, stats)
    selected = grids[case.terminal_method].to_numpy()
    dcf = pd.DataFrame(
        [["DCF", selected.min(), selected.max()]], columns=["Method", "Low", "High"]
    )
    ranges = pd.concat([dcf, market[dcf.columns]], ignore_index=True)
    return Valuation(
        case, flows, costs, rate, scenarios, grids, peers, stats, market, ranges
    )
