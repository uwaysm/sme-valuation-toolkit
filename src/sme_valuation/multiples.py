"""Market evidence and earnings-based enterprise values."""

from pathlib import Path

import numpy as np
import pandas as pd

from .models import Case

METRICS = ["EV/EBITDA", "EV/Revenue"]


def read_peers(path: Path) -> pd.DataFrame:
    """Read a local CSV with a company column and two positive multiples."""
    with path.open(encoding="utf-8-sig") as source:
        peers = pd.read_csv(source)
    if (
        peers.empty
        or len(peers.columns) != 3
        or list(peers.columns[1:]) != METRICS
        or peers.iloc[:, 0].isna().any()
    ):
        raise ValueError("Expected companies followed by EV/EBITDA and EV/Revenue")
    for metric in METRICS:
        values = pd.to_numeric(peers[metric], errors="coerce")
        if not (np.isfinite(values) & (values > 0)).all():
            raise ValueError(f"{metric} must contain positive finite multiples")
        peers[metric] = values
    return peers


def statistics(peers: pd.DataFrame) -> pd.DataFrame:
    """Use linearly interpolated quartiles."""
    stats = peers[METRICS].quantile([0.25, 0.5, 0.75]).T
    stats.columns = ["Q1", "Median", "Q3"]
    return stats.rename_axis("Metric").reset_index()


def multiples(case: Case, stats: pd.DataFrame) -> pd.DataFrame:
    """Apply selected and interquartile ranges to latest actuals."""
    actual = case.history[-1]
    rows = [
        ("EBITDA", actual.ebitda, *case.ebitda_range),
        ("SDE", actual.ebitda + case.owner_adjustment, *case.sde_range),
    ]
    for metric, basis in zip(METRICS, [actual.ebitda, actual.revenue]):
        row = stats.set_index("Metric").loc[metric]
        rows.append((f"Peers · {metric}", basis, row.Q1, row.Q3))
    result = pd.DataFrame(
        rows, columns=["Method", "Basis", "Low multiple", "High multiple"]
    )
    for bound in ["Low", "High"]:
        result[bound] = result["Basis"] * result[bound + " multiple"]
    return result
