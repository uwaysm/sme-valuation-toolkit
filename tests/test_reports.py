"""Check that both report formats and the command line agree with the model."""

import subprocess
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import load_workbook

from sme_valuation.excel import workbook
from sme_valuation.football import football_field
from sme_valuation.models import Case
from sme_valuation.valuation import evaluate


def test_export(case: Case) -> None:
    v = evaluate(case)
    book = load_workbook(BytesIO(workbook(v)))
    assert book.sheetnames == [
        "Summary",
        "Assumptions",
        "Forecast and FCF",
        "WACC",
        "Terminal value",
        "Multiples and comparables",
        "Sensitivities",
        "Football field",
    ]
    assert book["Summary"]["B8"].value == pytest.approx(v.base.enterprise)
    assert book["Summary"]["B10"].value == pytest.approx(v.base.equity)
    assert book["Forecast and FCF"]["I4"].value == pytest.approx(395519.5)
    assert book["Football field"]["B4"].value == pytest.approx(v.ranges.Low.iloc[0])
    assert book["Football field"]._charts
    assert len(book["Sensitivities"].conditional_formatting) == 2
    for cell, scenario in zip(["D6", "D13"], v.scenarios.values()):
        assert book["Sensitivities"][cell].value == pytest.approx(scenario.enterprise)


def test_chart(case: Case) -> None:
    v = evaluate(case)
    fig = football_field(v)
    assert fig.layout.shapes[0].x0 == case.asking_price
    assert list(fig.data[0].base) == pytest.approx(v.ranges.Low.tolist())
    assert list(fig.data[0].x) == pytest.approx((v.ranges.High - v.ranges.Low).tolist())
    case.asking_price = None
    assert not football_field(evaluate(case)).layout.shapes


def run_cli(*extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sme-valuation", "value", "--case", "cases/sample_sme_valuation.yaml", *extra],
        check=False,
        text=True,
        capture_output=True,
        timeout=30,
    )


def test_cli(tmp_path: Path) -> None:
    path = tmp_path / "exports" / "valuation.xlsx"
    result = run_cli("--out", str(path))
    assert result.returncode == 0, result.stderr
    assert "14.225%" in result.stdout
    assert "A$3,689,109" in result.stdout
    assert "A$3,239,109" in result.stdout
    assert "SDE" in result.stdout
    assert load_workbook(path)["WACC"]["B17"].value == pytest.approx(0.14225)
    result = run_cli("--wacc", "0.14", "--exit-multiple", "5.0")
    assert result.returncode == 0, result.stderr
    assert "14.000% · Exit multiple" in result.stdout


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--wacc", "0.01"), "WACC must exceed"),
        (("--exit-multiple", "-2"), "Exit multiple"),
        (("--out", "bad.xls"), ".xlsx"),
    ],
)
def test_cli_error(args: tuple[str, ...], message: str) -> None:
    result = run_cli(*args)
    assert result.returncode == 2
    assert message in result.stderr
