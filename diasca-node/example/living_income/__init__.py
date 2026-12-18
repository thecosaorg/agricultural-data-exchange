"""Draft only. No household data is collected by the example."""
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class HouseholdYear(BaseModel):
    model_config = ConfigDict(extra="forbid")
    household_token: str = Field(min_length=1)
    year: int = Field(ge=1900, le=9999)
    region: str = Field(min_length=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    annual_net_income: Decimal = Field(allow_inf_nan=False)
    annual_benchmark: Decimal = Field(gt=0, allow_inf_nan=False)
    benchmark_reference: str = Field(min_length=1)


class LivingIncome(Protocol):
    def gap(self, record: HouseholdYear) -> Decimal:
        """Net household income minus the comparable benchmark. Negative means shortfall."""
        ...
