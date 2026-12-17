"""Load fresh fictional inputs for every test."""

from pathlib import Path

import pytest

from sme_valuation.models import Case, load_case


@pytest.fixture
def case() -> Case:
    return load_case(Path("cases/sample_sme_valuation.yaml"))
