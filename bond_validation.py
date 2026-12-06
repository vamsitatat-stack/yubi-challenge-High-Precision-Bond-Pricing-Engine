
"""
validation.py
--------------
Bond Validation Module.

Checks:
1. Financial input correctness.
2. Date consistency.
3. Coupon configurations.
4. Currency validity.
5. Numerical boundaries.
"""

from decimal import Decimal
from datetime import date


SUPPORTED_CURRENCIES = {
    "USD",
    "INR",
    "EUR",
    "GBP",
    "JPY"
}


SUPPORTED_FREQUENCIES = {
    1,
    2,
    4,
    12
}


class BondValidator:

    # ---------------------------------------------
    # VALIDATE FINANCIAL VALUES
    # ---------------------------------------------

    @staticmethod
    def validate_financial_values(
        face_value: Decimal,
        coupon_rate: Decimal
    ):

        if not isinstance(face_value, Decimal):
            raise TypeError(
                "Face value must be Decimal"
            )

        if not isinstance(coupon_rate, Decimal):
            raise TypeError(
                "Coupon rate must be Decimal"
            )

        if not face_value.is_finite():
            raise ValueError(
                "Face value must be finite"
            )

        if not coupon_rate.is_finite():
            raise ValueError(
                "Coupon rate must be finite"
            )

        if face_value <= 0:
            raise ValueError(
                "Face value must be greater than zero"
            )

        if coupon_rate < 0:
            raise ValueError(
                "Coupon rate cannot be negative"
            )

        return True

    # ---------------------------------------------
    # VALIDATE DATES
    # ---------------------------------------------

    @staticmethod
    def validate_dates(
        issue_date: date,
        maturity_date: date
    ):

        if issue_date >= maturity_date:
            raise ValueError(
                "Invalid bond maturity dates"
            )

        return True

    # ---------------------------------------------
    # VALIDATE COUPON FREQUENCY
    # ---------------------------------------------

    @staticmethod
    def validate_frequency(frequency: int):

        if (
            isinstance(frequency, bool)
            or not isinstance(frequency, int)
            or frequency not in SUPPORTED_FREQUENCIES
        ):
            raise ValueError(
                "Frequency must be 1, 2, 4 or 12"
            )

        return True

    # ---------------------------------------------
    # VALIDATE CURRENCY
    # ---------------------------------------------

    @staticmethod
    def validate_currency(currency: str):

        if currency not in SUPPORTED_CURRENCIES:
            raise ValueError(
                f"Unsupported currency: {currency}"
            )

        return True

    # ---------------------------------------------
    # COMPLETE BOND VALIDATION
    # ---------------------------------------------

    @classmethod
    def validate_bond(cls, bond):

        bond.validate()

        cls.validate_financial_values(
            bond.face_value,
            bond.coupon_rate
        )

        cls.validate_dates(
            bond.issue_date,
            bond.maturity_date
        )

        cls.validate_frequency(
            bond.coupon_frequency
        )

        cls.validate_currency(
            bond.currency
        )

        return True
