"""Validated local case files. All rates are decimals and amounts are AUD."""

from math import isclose
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeFloat,
    PositiveFloat,
    model_validator,
)

Rate = Annotated[float, Field(ge=0, le=1)]


class Inputs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Actual(Inputs):
    year: int
    revenue: PositiveFloat
    ebitda: float


class Forecast(Inputs):
    years: int = Field(ge=1, le=50)
    growth: float = Field(gt=-1)
    margin: Rate
    depreciation: Rate
    capex: Rate
    change_nwc: float
    tax: Rate


class Capital(Inputs):
    risk_free: float
    equity_premium: float
    beta: float
    size_premium: float
    company_premium: float
    debt_cost: NonNegativeFloat
    debt_weight: Rate
    equity_weight: Rate

    @model_validator(mode="after")
    def weights(self) -> Self:
        if not isclose(self.debt_weight + self.equity_weight, 1):
            raise ValueError("Debt and equity weights must total 100%")
        return self


class Case(Inputs):
    name: str = Field(min_length=1)
    fictional: bool = False
    comparables: str
    history: list[Actual] = Field(min_length=1)
    cash: NonNegativeFloat
    debt: NonNegativeFloat
    owner_adjustment: float
    asking_price: NonNegativeFloat | None = None
    forecast: Forecast
    capital: Capital
    terminal_method: Literal["Gordon growth", "Exit multiple"]
    terminal_growth: float = Field(gt=-1)
    exit_multiple: PositiveFloat
    mid_year: bool = False
    ebitda_range: list[PositiveFloat]
    sde_range: list[PositiveFloat]

    @model_validator(mode="after")
    def check_case(self) -> Self:
        years = [row.year for row in self.history]
        if years != sorted(set(years)):
            raise ValueError("Historical years must be unique and increasing")
        if (
            self.history[-1].ebitda <= 0
            or self.history[-1].ebitda + self.owner_adjustment <= 0
        ):
            raise ValueError(
                "Latest EBITDA and adjusted SDE must be positive for multiples"
            )
        for name, bounds in [("EBITDA", self.ebitda_range), ("SDE", self.sde_range)]:
            if len(bounds) != 2 or bounds[0] > bounds[1]:
                raise ValueError(
                    f"{name} needs a low and high multiple in ascending order"
                )
        return self

    @property
    def net_debt(self) -> float:
        return self.debt - self.cash

    @property
    def label(self) -> str:
        return self.name + (" · Fictional sample" if self.fictional else "")


def load_case(path: Path) -> Case:
    """Resolve local comparable data relative to the supplied YAML file."""
    try:
        case = Case.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    case.comparables = str(path.parent / case.comparables)
    return case
