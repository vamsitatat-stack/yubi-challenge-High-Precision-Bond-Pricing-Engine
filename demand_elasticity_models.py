from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class DemandInput:
    """
    Input parameters for calculating bond demand elasticity.
    """

    initial_price: Decimal
    new_price: Decimal
    initial_demand: Decimal
    elasticity: Decimal


@dataclass(frozen=True)
class DemandResult:
    """
    Result of the demand elasticity calculation.
    """

    initial_price: Decimal
    new_price: Decimal

    initial_demand: Decimal
    estimated_demand: Decimal

    price_change_percent: Decimal
    demand_change_percent: Decimal

    elasticity: Decimal
