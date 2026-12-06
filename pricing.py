
"""
pricing.py
-----------
High-Precision Bond Pricing Engine.

Responsibilities:
1. Calculate accrued interest.
2. Calculate clean and dirty bond prices.
3. Calculate bond prices using YTM.
4. Calculate bond prices using market zero curves.
5. Calculate Yield to Maturity using numerical methods.
6. Calculate duration and convexity.
7. Calculate price sensitivity.
8. Enforce financial pricing invariants.
"""

from datetime import date
from decimal import Decimal
import math

from .bond import Bond
from .schedule import build_cashflows, surrounding_coupon_dates
from .day_count import year_fraction
from .market_data import ZeroCurve
from .models import Valuation


class BondPricingEngine:
    """
    Main pricing engine for fixed-rate bonds.

    All returned prices are quoted per 100 units
    of face value.

    Internal cash-flow amounts use the bond's
    actual face value.
    """

    # ------------------------------------------------
    # VALIDATION
    # ------------------------------------------------

    @staticmethod
    def _validate_bond(bond: Bond):

        bond.validate()

    @staticmethod
    def _validate_settlement(bond: Bond, settlement: date):

        if not isinstance(settlement, date):
            raise TypeError("Settlement must be a date")

        if not (
            bond.issue_date <= settlement < bond.maturity_date
        ):
            raise ValueError(
                "Settlement must be on/after issue date "
                "and before maturity date"
            )

    @staticmethod
    def _validate_yield(annual_yield: float, frequency: int):

        if not math.isfinite(annual_yield):
            raise ValueError("Yield must be finite")

        if 1 + annual_yield / frequency <= 0:
            raise ValueError(
                "Invalid yield: discount base must be positive"
            )

    # ------------------------------------------------
    # ACCRUED INTEREST
    # ------------------------------------------------

    @classmethod
    def accrued_interest(
        cls,
        bond: Bond,
        settlement: date
    ) -> float:
        """
        Calculate accrued coupon interest.

        Formula:

        AI = Coupon Payment * (Elapsed Fraction / Coupon Period Fraction)
        """

        cls._validate_bond(bond)

        cls._validate_settlement(
            bond,
            settlement
        )

        previous_coupon, next_coupon = (
            surrounding_coupon_dates(
                bond,
                settlement
            )
        )

        elapsed_fraction = year_fraction(
            previous_coupon,
            settlement,
            bond.day_count
        )

        total_fraction = year_fraction(
            previous_coupon,
            next_coupon,
            bond.day_count
        )

        if total_fraction <= 0:
            raise ValueError("Invalid coupon period")

        coupon_payment = float(
            bond.coupon_payment
        )

        accrued = (
            coupon_payment
            * elapsed_fraction
            / total_fraction
        )

        return accrued

    # ------------------------------------------------
    # YTM-BASED DIRTY PRICE
    # ------------------------------------------------

    @classmethod
    def dirty_price_from_yield(
        cls,
        bond: Bond,
        settlement: date,
        annual_yield: float
    ) -> float:
        """
        Calculate dirty bond price using annual
        nominal yield compounded at coupon frequency.

        Formula:

        P = SUM [ CF_i / (1 + y/m)^(m*t_i) ]

        Where:

        CF_i = Future cash flow
        y    = Annual nominal yield
        m    = Coupon frequency
        t_i  = Time to payment in years
        """

        cls._validate_bond(bond)

        cls._validate_settlement(
            bond,
            settlement
        )

        cls._validate_yield(
            annual_yield,
            bond.coupon_frequency
        )

        frequency = bond.coupon_frequency

        discount_base = (
            1.0 + annual_yield / frequency
        )

        cashflows = build_cashflows(bond)

        present_value = 0.0

        for flow in cashflows:

            if flow.payment_date <= settlement:
                continue

            time = year_fraction(
                settlement,
                flow.payment_date,
                bond.day_count
            )

            discount_periods = time * frequency

            discount_factor = (
                discount_base ** discount_periods
            )

            present_value += (
                float(flow.amount) / discount_factor
            )

        price_per_100 = (
            present_value
            / float(bond.face_value)
            * 100.0
        )

        return price_per_100

    # ------------------------------------------------
    # MARKET CURVE-BASED DIRTY PRICE
    # ------------------------------------------------

    @classmethod
    def dirty_price_from_curve(
        cls,
        bond: Bond,
        settlement: date,
        curve: ZeroCurve
    ) -> float:
        """
        Calculate dirty price using market zero rates.

        Each future cash flow is discounted using
        its corresponding market zero rate.

        Formula:

        P = SUM [ CF_i * exp(-r_i * t_i) ]

        Where:

        CF_i = Future cash flow
        r_i  = Zero rate for cash flow maturity
        t_i  = Time to payment in years
        """

        cls._validate_bond(bond)

        cls._validate_settlement(
            bond,
            settlement
        )

        if not isinstance(curve, ZeroCurve):
            raise TypeError("Expected a ZeroCurve object")

        present_value = 0.0

        cashflows = build_cashflows(bond)

        for flow in cashflows:

            if flow.payment_date <= settlement:
                continue

            discount_factor = curve.discount_factor(
                flow.payment_date,
                settlement
            )

            present_value += (
                float(flow.amount)
                * discount_factor
            )

        price_per_100 = (
            present_value
            / float(bond.face_value)
            * 100.0
        )

        return price_per_100

    # ------------------------------------------------
    # CLEAN PRICE
    # ------------------------------------------------

    @classmethod
    def clean_price(
        cls,
        dirty_price: float,
        accrued: float
    ) -> float:
        """
        Clean Price = Dirty Price - Accrued Interest
        """

        if not math.isfinite(dirty_price):
            raise ValueError("Dirty price must be finite")

        if not math.isfinite(accrued):
            raise ValueError("Accrued interest must be finite")

        return dirty_price - accrued

    # ------------------------------------------------
    # COMPLETE YTM VALUATION
    # ------------------------------------------------

    @classmethod
    def price_bond(
        cls,
        bond: Bond,
        settlement: date,
        annual_yield: float,
        currency: str = "USD"
    ) -> Valuation:
        """
        Perform complete bond valuation using YTM.
        """

        accrued_currency = cls.accrued_interest(
            bond,
            settlement
        )

        dirty_per_100 = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield
        )

        scale = 100.0 / float(bond.face_value)

        accrued_per_100 = (
            accrued_currency * scale
        )

        clean_per_100 = cls.clean_price(
            dirty_per_100,
            accrued_per_100
        )

        return Valuation(
            settlement_date=settlement,
            clean_price=clean_per_100,
            dirty_price=dirty_per_100,
            accrued_interest=accrued_per_100,
            face_value=100.0,
            currency=currency
        )

    # ------------------------------------------------
    # MARKET CURVE VALUATION
    # ------------------------------------------------

    @classmethod
    def price_bond_from_curve(
        cls,
        bond: Bond,
        settlement: date,
        curve: ZeroCurve,
        currency: str = "USD"
    ) -> Valuation:
        """
        Perform complete bond valuation using
        market zero-coupon yield curve.
        """

        accrued_currency = cls.accrued_interest(
            bond,
            settlement
        )

        dirty_per_100 = cls.dirty_price_from_curve(
            bond,
            settlement,
            curve
        )

        scale = 100.0 / float(bond.face_value)

        accrued_per_100 = (
            accrued_currency * scale
        )

        clean_per_100 = cls.clean_price(
            dirty_per_100,
            accrued_per_100
        )

        return Valuation(
            settlement_date=settlement,
            clean_price=clean_per_100,
            dirty_price=dirty_per_100,
            accrued_interest=accrued_per_100,
            face_value=100.0,
            currency=currency
        )

    # ------------------------------------------------
    # YIELD TO MATURITY
    # ------------------------------------------------

    @classmethod
    def yield_to_maturity(
        cls,
        bond: Bond,
        settlement: date,
        target_dirty_price: float,
        tolerance: float = 1e-12,
        max_iterations: int = 250
    ) -> float:
        """
        Calculate YTM using the bisection method.

        Finds the yield for which:

        Calculated Price = Target Market Price
        """

        if (
            not math.isfinite(target_dirty_price)
            or target_dirty_price <= 0
        ):
            raise ValueError("Target price must be positive and finite")

        if tolerance <= 0 or not math.isfinite(tolerance):
            raise ValueError("Tolerance must be positive and finite")

        if (
            isinstance(max_iterations, bool)
            or not isinstance(max_iterations, int)
            or max_iterations <= 0
        ):
            raise ValueError("max_iterations must be a positive integer")

        cls._validate_bond(bond)

        cls._validate_settlement(
            bond,
            settlement
        )

        frequency = bond.coupon_frequency

        lower = -frequency + 1e-10
        upper = 1.0

        def objective(yield_value):

            return (
                cls.dirty_price_from_yield(
                    bond,
                    settlement,
                    yield_value
                )
                - target_dirty_price
            )

        f_lower = objective(lower)
        f_upper = objective(upper)

        while f_lower * f_upper > 0 and upper < 1e6:

            upper = upper * 2 + 0.01

            f_upper = objective(upper)

        if f_lower * f_upper > 0:
            raise ValueError(
                "Unable to bracket YTM for supplied price"
            )

        for _ in range(max_iterations):

            midpoint = (lower + upper) / 2.0

            f_mid = objective(midpoint)

            if abs(f_mid) <= tolerance:
                return midpoint

            if f_mid > 0:
                lower = midpoint
            else:
                upper = midpoint

            if upper - lower <= tolerance:
                return (lower + upper) / 2.0

        raise ArithmeticError(
            "YTM calculation did not converge"
        )

    # ------------------------------------------------
    # DURATION AND CONVEXITY
    # ------------------------------------------------

    @classmethod
    def risk_measures(
        cls,
        bond: Bond,
        settlement: date,
        annual_yield: float,
        bump: float = 0.0001
    ) -> dict:
        """
        Calculate:

        1. Macaulay Duration
        2. Modified Duration
        3. Convexity

        Uses central finite differences for
        modified duration and convexity.
        """

        if not math.isfinite(bump) or bump <= 0:
            raise ValueError("Bump must be positive and finite")

        frequency = bond.coupon_frequency

        cls._validate_yield(
            annual_yield - bump,
            frequency
        )

        cls._validate_yield(
            annual_yield + bump,
            frequency
        )

        price = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield
        )

        price_up = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield + bump
        )

        price_down = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield - bump
        )

        modified_duration = (
            (price_down - price_up)
            / (2.0 * price * bump)
        )

        convexity = (
            price_down + price_up - 2.0 * price
        ) / (
            price * bump ** 2
        )

        macaulay_duration = (
            modified_duration
            * (1.0 + annual_yield / frequency)
        )

        return {
            "macaulay_duration": macaulay_duration,
            "modified_duration": modified_duration,
            "convexity": convexity
        }

    # ------------------------------------------------
    # PRICE SENSITIVITY
    # ------------------------------------------------

    @classmethod
    def price_sensitivity(
        cls,
        bond: Bond,
        settlement: date,
        annual_yield: float,
        yield_change: float
    ) -> dict:
        """
        Calculate price impact due to a yield change.
        """

        if not math.isfinite(yield_change):
            raise ValueError("Yield change must be finite")

        base_price = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield
        )

        new_price = cls.dirty_price_from_yield(
            bond,
            settlement,
            annual_yield + yield_change
        )

        absolute_change = (
            new_price - base_price
        )

        percentage_change = (
            absolute_change / base_price
        ) * 100.0

        return {
            "base_price": base_price,
            "new_price": new_price,
            "absolute_change": absolute_change,
            "percentage_change": percentage_change
        }


# ----------------------------------------------------
# DEMAND ELASTICITY
# ----------------------------------------------------

def demand_after_price_change(
    base_demand: float,
    price_change_pct: float,
    elasticity: float
) -> float:
    """
    Estimate demand using a local linear elasticity model.

    Formula:

    Percentage Change in Demand =
        Elasticity * Percentage Change in Price
    """

    if not all(
        math.isfinite(x)
        for x in (
            base_demand,
            price_change_pct,
            elasticity
        )
    ):
        raise ValueError("Demand inputs must be finite")

    if base_demand < 0:
        raise ValueError("Base demand cannot be negative")

    if price_change_pct <= -100:
        raise ValueError("Price change must exceed -100%")

    demand = (
        base_demand
        * (
            1.0
            + elasticity * price_change_pct / 100.0
        )
    )

    return demand
