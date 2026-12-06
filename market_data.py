
"""
market_data.py
---------------
Market Data Management Module for the Yubi Bond Pricing Engine.

Responsibilities:
1. Validate market data inputs.
2. Store market quotes.
3. Represent zero-coupon yield curves.
4. Interpolate zero interest rates.
5. Calculate discount factors.
6. Handle extrapolation beyond available curve pillars.
"""

from dataclasses import dataclass
from datetime import date
from bisect import bisect_right
import math


# --------------------------------------------------
# MARKET QUOTE MODEL
# --------------------------------------------------

@dataclass(frozen=True)
class MarketQuote:
    """
    Represents a market quote for a financial instrument.
    """

    instrument: str
    bid: float
    ask: float
    timestamp: str
    currency: str = "USD"

    def __post_init__(self):

        if not self.instrument:
            raise ValueError("Instrument name cannot be empty")

        if not math.isfinite(self.bid) or not math.isfinite(self.ask):
            raise ValueError("Bid and ask must be finite numbers")

        if self.bid < 0 or self.ask < 0:
            raise ValueError("Market prices cannot be negative")

        if self.bid > self.ask:
            raise ValueError("Bid price cannot exceed ask price")

        if not self.timestamp:
            raise ValueError("Timestamp is required")

    @property
    def mid_price(self):
        """
        Calculate the midpoint between bid and ask.
        """
        return (self.bid + self.ask) / 2.0

    @property
    def spread(self):
        """
        Calculate bid-ask spread.
        """
        return self.ask - self.bid


# --------------------------------------------------
# ZERO COUPON YIELD CURVE
# --------------------------------------------------

@dataclass(frozen=True)
class ZeroCurve:
    """
    Represents a zero-coupon yield curve.

    pillars:
        Dates for which market zero rates are available.

    zero_rates:
        Corresponding annual continuously compounded
        zero interest rates.

    Rates must be expressed as decimals.
    Example: 5% = 0.05
    """

    pillars: tuple[date, ...]

    zero_rates: tuple[float, ...]

    def __post_init__(self):

        if len(self.pillars) < 2:
            raise ValueError(
                "At least two curve pillars are required"
            )

        if len(self.pillars) != len(self.zero_rates):
            raise ValueError(
                "Pillars and zero rates must have equal lengths"
            )

        if tuple(sorted(self.pillars)) != self.pillars:
            raise ValueError(
                "Curve pillars must be in ascending order"
            )

        if len(set(self.pillars)) != len(self.pillars):
            raise ValueError(
                "Duplicate curve pillars are not allowed"
            )

        for rate in self.zero_rates:

            if not math.isfinite(rate):
                raise ValueError(
                    "Zero rates must be finite numbers"
                )

    # --------------------------------------------------
    # YEAR FRACTION
    # --------------------------------------------------

    @staticmethod
    def year_fraction(
        valuation_date: date,
        maturity_date: date
    ) -> float:

        if maturity_date < valuation_date:
            raise ValueError(
                "Maturity date cannot precede valuation date"
            )

        return (
            maturity_date - valuation_date
        ).days / 365.0

    # --------------------------------------------------
    # INTERPOLATION
    # --------------------------------------------------

    def zero_rate(
        self,
        when: date,
        valuation_date: date
    ) -> float:
        """
        Calculate the zero rate for a given date.

        Uses linear interpolation between available
        market curve points.

        Uses flat-rate extrapolation outside the
        available curve range.
        """

        if when < valuation_date:
            raise ValueError(
                "Cannot calculate rate for a past date"
            )

        # Convert maturity dates into year fractions.

        times = [
            self.year_fraction(
                valuation_date,
                pillar
            )
            for pillar in self.pillars
        ]

        target_time = self.year_fraction(
            valuation_date,
            when
        )

        # Left-side extrapolation.

        if target_time <= times[0]:
            return self.zero_rates[0]

        # Right-side extrapolation.

        if target_time >= times[-1]:
            return self.zero_rates[-1]

        # Find interpolation interval.

        index = bisect_right(
            times,
            target_time
        ) - 1

        t1 = times[index]
        t2 = times[index + 1]

        r1 = self.zero_rates[index]
        r2 = self.zero_rates[index + 1]

        # Linear interpolation.

        weight = (
            (target_time - t1) /
            (t2 - t1)
        )

        interpolated_rate = (
            r1 + weight * (r2 - r1)
        )

        return interpolated_rate

    # --------------------------------------------------
    # DISCOUNT FACTOR
    # --------------------------------------------------

    def discount_factor(
        self,
        when: date,
        valuation_date: date
    ) -> float:
        """
        Calculate discount factor using
        continuous compounding.

        Formula:

        DF(t) = exp(-r(t) * t)

        where:
            r(t) = interpolated zero rate
            t    = time to maturity
        """

        if when < valuation_date:
            raise ValueError(
                "Cannot discount a past cash flow"
            )

        if when == valuation_date:
            return 1.0

        rate = self.zero_rate(
            when,
            valuation_date
        )

        time = self.year_fraction(
            valuation_date,
            when
        )

        discount = math.exp(
            -rate * time
        )

        return discount


# --------------------------------------------------
# MARKET DATA MANAGER
# --------------------------------------------------

class MarketDataManager:
    """
    Manages market quotes and yield curve data.
    """

    def __init__(self):

        self.quotes = {}

        self.yield_curves = {}

    # --------------------------------------------------
    # ADD MARKET QUOTE
    # --------------------------------------------------

    def add_quote(self, quote: MarketQuote):

        self.quotes[quote.instrument] = quote

    # --------------------------------------------------
    # RETRIEVE MARKET QUOTE
    # --------------------------------------------------

    def get_quote(self, instrument: str):

        if instrument not in self.quotes:
            raise KeyError(
                f"Market quote not found: {instrument}"
            )

        return self.quotes[instrument]

    # --------------------------------------------------
    # ADD YIELD CURVE
    # --------------------------------------------------

    def add_yield_curve(
        self,
        name: str,
        curve: ZeroCurve
    ):

        if not name:
            raise ValueError(
                "Yield curve name cannot be empty"
            )

        self.yield_curves[name] = curve

    # --------------------------------------------------
    # RETRIEVE YIELD CURVE
    # --------------------------------------------------

    def get_yield_curve(self, name: str):

        if name not in self.yield_curves:
            raise KeyError(
                f"Yield curve not found: {name}"
            )

        return self.yield_curves[name]

    # --------------------------------------------------
    # CALCULATE DISCOUNT FACTOR
    # --------------------------------------------------

    def get_discount_factor(
        self,
        curve_name: str,
        valuation_date: date,
        maturity_date: date
    ):

        curve = self.get_yield_curve(
            curve_name
        )

        return curve.discount_factor(
            maturity_date,
            valuation_date
        )


# --------------------------------------------------
# SAMPLE EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    valuation_date = date(2026, 1, 1)

    # Sample market quotes.

    quote = MarketQuote(
        instrument="GOVT_BOND_5Y",
        bid=99.50,
        ask=99.75,
        timestamp="2026-01-01T10:00:00Z"
    )

    # Sample zero-coupon yield curve.

    curve = ZeroCurve(
        pillars=(
            date(2027, 1, 1),
            date(2028, 1, 1),
            date(2030, 1, 1),
            date(2031, 1, 1)
        ),

        zero_rates=(
            0.040,
            0.042,
            0.045,
            0.047
        )
    )

    # Initialize manager.

    manager = MarketDataManager()

    manager.add_quote(quote)

    manager.add_yield_curve(
        "USD_GOVERNMENT",
        curve
    )

    # Retrieve market quote.

    market_quote = manager.get_quote(
        "GOVT_BOND_5Y"
    )

    print("MARKET DATA REPORT")
    print("-" * 40)

    print("Instrument:", market_quote.instrument)

    print("Bid:", market_quote.bid)

    print("Ask:", market_quote.ask)

    print("Mid Price:", market_quote.mid_price)

    print("Bid-Ask Spread:", market_quote.spread)

    # Calculate interpolated zero rate.

    maturity = date(2029, 1, 1)

    rate = curve.zero_rate(
        maturity,
        valuation_date
    )

    print("\nInterpolated Zero Rate:", rate)

    # Calculate discount factor.

    discount = manager.get_discount_factor(
        "USD_GOVERNMENT",
        valuation_date,
        maturity
    )

    print("Discount Factor:", discount)
