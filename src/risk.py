
from datetime import date
from decimal import Decimal, localcontext
from typing import Optional

from src.daycount import day_count_fraction
from src.pricing import (
    _prepare_bond,
    _calculate_dirty_price,
    _decimal,
)

D = Decimal


def calculate_bond_risk(
    issue_date: date,
    maturity_date: date,
    settlement_date: date,
    coupon_rate,
    yield_rate,
    frequency: str = "semiannual",
    face_value="100",
    day_count: str = "ACT/ACT ISDA",
    business_day_convention: str = "Following",
    end_of_month: bool = False,
    stub_type: str = "short_first",
    holidays: Optional[set[date]] = None,
) -> dict[str, Decimal]:
    """
    Calculate bond risk measures.

    Returns:
        macaulay_duration: Weighted average time to cash flows in years.
        modified_duration: Sensitivity to annual yield changes.
        convexity: Second-order price sensitivity.
        dv01: Approximate price change for a 1 basis point yield change.

    All prices and risk calculations are quoted per 100 face value.
    """

    yield_rate = _decimal(yield_rate, "yield_rate")

    if not isinstance(frequency, str):
        raise TypeError("frequency must be a string")

    frequency_map = {
        "annual": 1,
        "semiannual": 2,
        "quarterly": 4,
    }

    frequency_key = frequency.strip().lower()

    if frequency_key not in frequency_map:
        raise ValueError(f"Unsupported frequency: {frequency}")

    frequency_number = frequency_map[frequency_key]

    if yield_rate <= D(-frequency_number):
        raise ValueError(
            "Yield must be greater than negative compounding frequency"
        )

    (
        coupon_rate,
        face_value,
        frequency_number,
        accrued,
        cashflows,
    ) = _prepare_bond(
        issue_date,
        maturity_date,
        settlement_date,
        coupon_rate,
        frequency,
        face_value,
        day_count,
        business_day_convention,
        end_of_month,
        stub_type,
        holidays,
    )

    base = D("1") + yield_rate / D(frequency_number)

    with localcontext() as ctx:
        ctx.prec = 40

        dirty_price = _calculate_dirty_price(
            yield_rate,
            settlement_date,
            cashflows,
            frequency_number,
            day_count,
            face_value,
        )

        if dirty_price <= 0:
            raise ValueError("Dirty price must be positive")

        weighted_time = D("0")
        duration_derivative = D("0")
        convexity_numerator = D("0")

        for payment_date, cashflow in cashflows:

            year_fraction = day_count_fraction(
                settlement_date,
                payment_date,
                day_count,
            )

            periods = D(frequency_number) * year_fraction

            discount_factor = (
                periods * base.ln()
            ).exp()

            present_value = cashflow / discount_factor

            # Macaulay duration numerator.
            weighted_time += present_value * year_fraction

            # First derivative with respect to annual yield.
            duration_derivative += (
                present_value
                * year_fraction
                / base
            )

            # Second derivative with respect to annual yield.
            convexity_numerator += (
                present_value
                * periods
                * (periods + D("1"))
                / (D(frequency_number) ** 2)
                / (base ** 2)
            )

        macaulay_duration = weighted_time / dirty_price

        modified_duration = duration_derivative / dirty_price

        convexity = convexity_numerator / dirty_price

        dv01 = modified_duration * dirty_price * D("0.0001") * D("100") / face_value

        return {
            "dirty_price": dirty_price,
            "macaulay_duration": macaulay_duration,
            "modified_duration": modified_duration,
            "convexity": convexity,
            "dv01": dv01,
        }
