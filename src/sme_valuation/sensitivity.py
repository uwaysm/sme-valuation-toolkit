"""Enterprise value scenarios centred on the active assumptions."""

import pandas as pd

from .dcf import discount
from .models import Case


def sensitivity(
    case: Case, flows: pd.DataFrame, rate: float, method: str
) -> pd.DataFrame:
    """Vary WACC and one terminal assumption, narrowing steps near boundaries."""
    growth, multiple = case.terminal_growth, case.exit_multiple
    spread = rate - growth
    rate_step = min(0.01, rate / 4, spread / 5)
    growth_step = min(0.005, (1 + growth) / 4, spread / 5)
    offsets = range(-2, 3)
    rates = [rate + i * rate_step for i in offsets]
    gordon = method == "Gordon growth"
    values = (
        [growth + i * growth_step for i in offsets]
        if gordon
        else [multiple + i * min(0.5, multiple / 4) for i in offsets]
    )
    rows = [
        [
            discount(
                flows,
                r,
                v if gordon else growth,
                multiple if gordon else v,
                method,
                case.net_debt,
                case.mid_year,
            ).enterprise
            for v in values
        ]
        for r in rates
    ]
    return pd.DataFrame(rows, index=rates, columns=values).rename_axis("WACC")
