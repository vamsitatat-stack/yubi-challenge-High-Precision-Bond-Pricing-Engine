
"""
instrument.py
--------------
Bond Instrument Definition.

Defines bond properties, financial terms,
coupon configurations and maturity details.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Bond:

    # Basic bond information
    bond_id: str
    issuer: str
    currency: str

    # Financial properties
    face_value: Decimal
    coupon_rate: Decimal

    # Important dates
    issue_date: date
    maturity_date: date

    # Coupon configuration
    coupon_frequency: int = 2

    # Financial convention
    day_count: str = "ACT/ACT-ISDA"

    # Bond classification
    bond_type: str = "FIXED_RATE"

    # ------------------------------------------------
    # COUPON PAYMENT
    # ------------------------------------------------

    @property
    def coupon_payment(self) -> Decimal:
        """
        Calculate coupon payment per period.

        Formula:
        Coupon = Face Value * Annual Coupon Rate
                 / Coupon Frequency
        """

        return (
            self.face_value
            * self.coupon_rate
            / Decimal(self.coupon_frequency)
        )

    # ------------------------------------------------
    # ANNUAL COUPON
    # ------------------------------------------------

    @property
    def annual_coupon(self) -> Decimal:

        return self.face_value * self.coupon_rate

    # ------------------------------------------------
    # TOTAL COUPON PERIODS
    # ------------------------------------------------

    @property
    def total_coupon_periods(self) -> int:

        months = 12 // self.coupon_frequency

        total_months = (
            (self.maturity_date.year - self.issue_date.year) * 12
            + self.maturity_date.month
            - self.issue_date.month
        )

        return (total_months + months - 1) // months

    # ------------------------------------------------
    # BOND TENURE
    # ------------------------------------------------

    @property
    def tenure_days(self) -> int:

        return (
            self.maturity_date - self.issue_date
        ).days

    # ------------------------------------------------
    # BOND MATURITY IN YEARS
    # ------------------------------------------------

    @property
    def tenure_years(self) -> float:

        return self.tenure_days / 365.0

    # ------------------------------------------------
    # BOND VALIDATION
    # ------------------------------------------------

    def validate(self):

        if not self.bond_id:
            raise ValueError("Bond ID is required")

        if not self.issuer:
            raise ValueError("Issuer name is required")

        if not self.currency:
            raise ValueError("Currency is required")

        if self.face_value <= 0:
            raise ValueError(
                "Face value must be positive"
            )

        if self.coupon_rate < 0:
            raise ValueError(
                "Coupon rate cannot be negative"
            )

        if self.issue_date >= self.maturity_date:
            raise ValueError(
                "Issue date must precede maturity date"
            )

        if self.coupon_frequency not in (1, 2, 4, 12):
            raise ValueError(
                "Invalid coupon frequency"
            )

        if self.day_count not in (
            "ACT/ACT-ISDA",
            "ACT/360",
            "ACT/365F",
            "30/360-US"
        ):
            raise ValueError(
                "Unsupported day-count convention"
            )

        if self.bond_type != "FIXED_RATE":
            raise ValueError(
                "This implementation supports FIXED_RATE bonds only"
            )

        return True
