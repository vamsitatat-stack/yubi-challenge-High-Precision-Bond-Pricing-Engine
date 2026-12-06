from decimal import Decimal, localcontext

from .models import DemandInput, DemandResult
from .validation import DemandValidator


class DemandElasticityCalculator:
    """
    Estimates bond demand changes based on price elasticity.

    Uses a linear approximation:

        Percentage demand change =
            Elasticity * Percentage price change
    """

    def __init__(self, precision: int = 28):

        if not isinstance(precision, int) or precision < 2:
            raise ValueError(
                "Precision must be an integer greater than or equal to 2."
            )

        self.precision = precision

    def calculate(self, data: DemandInput) -> DemandResult:

        DemandValidator.validate(data)

        with localcontext() as context:

            context.prec = self.precision

            price_change_percent = (
                (data.new_price - data.initial_price)
                / data.initial_price
            )

            demand_change_percent = (
                data.elasticity * price_change_percent
            )

            estimated_demand = (
                data.initial_demand
                * (Decimal("1") + demand_change_percent)
            )

            # Demand cannot be negative.
            estimated_demand = max(
                Decimal("0"),
                estimated_demand
            )

            return DemandResult(
                initial_price=data.initial_price,
                new_price=data.new_price,
                initial_demand=data.initial_demand,
                estimated_demand=estimated_demand,
                price_change_percent=price_change_percent * 100,
                demand_change_percent=demand_change_percent * 100,
                elasticity=data.elasticity,
            )
