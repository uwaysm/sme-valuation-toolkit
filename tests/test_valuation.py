"""Independent numeric checks for the model and its boundaries."""

from pathlib import Path

import pandas as pd
import pytest
from pytest import approx

from sme_valuation.dcf import discount, forecast, wacc
from sme_valuation.models import Case, load_case
from sme_valuation.multiples import read_peers
from sme_valuation.valuation import evaluate


def test_projection(case: Case) -> None:
    frame = forecast(case)
    assert frame.Year.tolist() == list(range(2026, 2031))
    assert frame.iloc[0].tolist() == approx(
        [2026, 4853000, 825010, 121325, 703685, 211105.5, 169855, 48530, 395519.5]
    )
    assert frame.iloc[-1].Revenue == approx(4600000 * 1.055**5)
    case.forecast.margin = 0.01
    assert forecast(case).Tax.sum() == 0


def test_cost_of_capital(case: Case) -> None:
    costs = wacc(case)
    assert costs["Cost of equity"] == approx(0.171)
    assert costs["After-tax debt cost"] == approx(0.056)
    assert costs["WACC"] == approx(0.14225)


@pytest.mark.parametrize("mid_year", [False, True])
def test_terminals_and_bridge(mid_year: bool) -> None:
    flows = pd.DataFrame({"FCFF": [90, 100], "EBITDA": [180, 200]})
    factor = 1.1**0.5 if mid_year else 1
    pv = (90 / 1.1 + 100 / 1.21) * factor
    for method, tv in [("Gordon growth", 1275 * factor), ("Exit multiple", 1000)]:
        d = discount(flows, 0.10, 0.02, 5, method, 150, mid_year)
        assert d.pv_flows == approx(pv)
        assert d.terminal == approx(tv)
        assert d.pv_terminal == approx(tv / 1.21)
        assert d.enterprise == approx(pv + tv / 1.21)
        assert d.equity == approx(d.enterprise - 150)
        assert d.implied_multiple == approx(1275 * factor / 200)
        assert 100 * factor * (1 + d.implied_growth) / (
            0.1 - d.implied_growth
        ) == approx(1000)


def test_market(case: Case) -> None:
    v = evaluate(case)
    assert v.market.Basis.tolist() == [782000, 902000, 782000, 4600000]
    assert v.market.Low.tolist() == approx([3128000, 2255000, 3323500, 3151000])
    assert v.market.High.tolist() == approx([4301000, 3157000, 3968650, 3864000])
    assert v.stats.iloc[0, 1:].tolist() == approx([4.25, 4.65, 5.075])
    assert v.stats.iloc[1, 1:].tolist() == approx([0.685, 0.755, 0.84])


@pytest.mark.parametrize("method", ["Gordon growth", "Exit multiple"])
def test_grids(case: Case, method: str) -> None:
    case.terminal_method = method
    case.mid_year = True
    v = evaluate(case, 0.14)
    grid = v.grids[method]
    assert grid.shape == (5, 5)
    assert grid.index[2] == 0.14
    assert grid.iloc[2, 2] == v.base.enterprise
    assert grid.iloc[0, -1] == v.ranges.High.iloc[0]
    assert grid.iloc[-1, 0] == v.ranges.Low.iloc[0]
    assert (grid.diff().dropna() < 0).all().all()
    assert (grid.T.diff().dropna() > 0).all().all()


@pytest.mark.parametrize("rate", [0.025, 0.02, 0, float("nan")])
def test_invalid_rate(case: Case, rate: float) -> None:
    with pytest.raises(ValueError, match="WACC"):
        evaluate(case, rate)


def test_close_spread(case: Case) -> None:
    grid = evaluate(case, 0.026).grids["Gordon growth"]
    assert grid.index.min() > grid.columns.max()


def test_negative_terminal_cash(case: Case) -> None:
    case.forecast.capex = 0.5
    with pytest.raises(ValueError, match="FCFF"):
        evaluate(case)


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("ebitda_range", [6, 4]),
        ("sde_range", [1]),
        ("exit_multiple", -1),
        ("owner_adjustment", -900000),
        ("asking_price", -1),
        ("terminal_growth", float("inf")),
        ("mid_year", "no"),
        ("terminal_method", "unknown"),
        ("typo", 1),
    ],
)
def test_invalid_fields(case: Case, field: str, bad: object) -> None:
    with pytest.raises(ValueError):
        Case.model_validate({**case.model_dump(), field: bad})


def test_invalid_nested(case: Case) -> None:
    raw = case.model_dump()
    raw["capital"]["equity_weight"] = 0.9
    with pytest.raises(ValueError, match="weights"):
        Case.model_validate(raw)
    raw = case.model_dump()
    raw["history"].reverse()
    with pytest.raises(ValueError, match="years"):
        Case.model_validate(raw)
    raw = case.model_dump()
    raw["forecast"]["tax"] = 30
    with pytest.raises(ValueError, match="tax"):
        Case.model_validate(raw)


def test_invalid_yaml(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("bad: [")
    with pytest.raises(ValueError, match="YAML"):
        load_case(path)


@pytest.mark.parametrize(
    "csv",
    [
        "Company,Wrong,Header\nA,1,1",
        "Company,EV/EBITDA,EV/Revenue",
        "Name,EV/EBITDA,EV/Revenue\nA,0,1",
        "Name,EV/EBITDA,EV/Revenue\nA,5,nan",
        "Name,EV/EBITDA,EV/Revenue\n,4,2",
    ],
)
def test_invalid_peers(tmp_path: Path, csv: str) -> None:
    path = tmp_path / "peers.csv"
    path.write_text(csv)
    with pytest.raises(ValueError):
        read_peers(path)
