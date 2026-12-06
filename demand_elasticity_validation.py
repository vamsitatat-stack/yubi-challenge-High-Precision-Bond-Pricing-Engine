from decimal import Decimal, InvalidOperation

from .models import DemandInput


class DemandValidationError(ValueError):
    """Raised when demand calculation inputs are invalid."""


class DemandValidator:

    @staticmethod
    def validate(data: DemandInput) -> None:

        if not isinstance(data, DemandInput):
            raise DemandValidationError(
                "Input must be a DemandInput instance."
            )

        values = {
            "initial_price": data.initial_price,
            "new_price": data.new_price,
            "initial_demand": data.initial_demand,
            "elasticity": data.elasticity,
        }

        for name, value in values.items():

            if not isinstance(value, Decimal):
                raise DemandValidationError(
                    f"{name} must be a Decimal."
                )

            if not value.is_finite():
                raise DemandValidationError(
                    f"{name} must be finite."
                )

        if data.initial_price <= 0:
            raise DemandValidationError(
                "Initial price must be greater than zero."
            )

        if data.new_price <= 0:
            raise DemandValidationError(
                "New price must be greater than zero."
            )

        if data.initial_demand < 0:
            raise DemandValidationError(
                "Initial demand cannot be negative."
            )

        if data.elasticity > 0:
            raise DemandValidationError(
                "Price elasticity should normally be zero or negative."
            )
