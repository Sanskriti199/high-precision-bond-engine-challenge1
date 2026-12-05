
from datetime import date, datetime
from decimal import Decimal, localcontext
from typing import Optional

from src.daycount import day_count_fraction
from src.schedule import generate_schedule, CouponPeriod


D = Decimal
PRICE_QUANTUM = D("0.000000000000000000000001")


def _decimal(value, name: str) -> Decimal:
    if isinstance(value, float):
        raise TypeError(
            f"{name} must not be a float. Use Decimal or a string."
        )

    try:
        result = D(str(value))
    except Exception as exc:
        raise ValueError(f"Invalid {name}: {value}") from exc

    if not result.is_finite():
        raise ValueError(f"{name} must be finite")

    return result


def _validate_date(value, name: str) -> None:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise TypeError(f"{name} must be datetime.date")


def _validate_frequency(frequency: str) -> int:
    frequencies = {
        "annual": 1,
        "semiannual": 2,
        "quarterly": 4,
    }

    if not isinstance(frequency, str):
        raise TypeError("frequency must be a string")

    key = frequency.strip().lower()

    if key not in frequencies:
        raise ValueError(f"Unsupported frequency: {frequency}")

    return frequencies[key]


def _decimal_power(base: Decimal, exponent: Decimal) -> Decimal:
    if base <= 0:
        raise ValueError("Discount base must be positive")

    return (exponent * base.ln()).exp()


def _coupon_amount(
    face_value: Decimal,
    coupon_rate: Decimal,
    period: CouponPeriod,
    day_count: str,
) -> Decimal:
    year_fraction = day_count_fraction(
        period.accrual_start,
        period.accrual_end,
        day_count,
    )

    return face_value * coupon_rate * year_fraction


def _get_accrued_interest(
    settlement_date: date,
    schedule: list[CouponPeriod],
    face_value: Decimal,
    coupon_rate: Decimal,
    day_count: str,
) -> Decimal:

    for period in schedule:
        if settlement_date == period.accrual_end:
            return D("0")

        if period.accrual_start < settlement_date < period.accrual_end:
            elapsed_fraction = day_count_fraction(
                period.accrual_start,
                settlement_date,
                day_count,
            )

            return face_value * coupon_rate * elapsed_fraction

    if settlement_date == schedule[0].accrual_start:
        return D("0")

    raise ValueError(
        "Settlement date does not belong to a coupon accrual period"
    )


def _future_cashflows(
    settlement_date: date,
    schedule: list[CouponPeriod],
    face_value: Decimal,
    coupon_rate: Decimal,
    day_count: str,
) -> list[tuple[date, Decimal]]:

    cashflows = []

    for index, period in enumerate(schedule):

        # Use the adjusted date to determine payment eligibility.
        if period.payment_date <= settlement_date:
            continue

        coupon = _coupon_amount(
            face_value,
            coupon_rate,
            period,
            day_count,
        )

        if index == len(schedule) - 1:
            coupon += face_value

        # Use contractual accrual end for discounting.
        cashflows.append((period.accrual_end, coupon))

    return cashflows


def _calculate_dirty_price(
    yield_rate: Decimal,
    settlement_date: date,
    cashflows: list[tuple[date, Decimal]],
    frequency: int,
    day_count: str,
    face_value: Decimal,
) -> Decimal:

    if yield_rate <= D(-frequency):
        raise ValueError(
            "Yield must be greater than negative compounding frequency"
        )

    base = D("1") + yield_rate / D(frequency)
    total = D("0")

    with localcontext() as ctx:
        ctx.prec = 40

        for payment_date, cashflow in cashflows:

            # A delayed payment after a contractual coupon date
            # is treated as occurring at the contractual date.
            discount_date = max(payment_date, settlement_date)

            time_fraction = day_count_fraction(
                settlement_date,
                discount_date,
                day_count,
            )

            exponent = D(frequency) * time_fraction

            discount_factor = _decimal_power(
                base,
                exponent,
            )

            total += cashflow / discount_factor

        return total * D("100") / face_value


def _prepare_bond(
    issue_date: date,
    maturity_date: date,
    settlement_date: date,
    coupon_rate,
    frequency: str,
    face_value,
    day_count: str,
    business_day_convention: str,
    end_of_month: bool,
    stub_type: str,
    holidays: Optional[set[date]],
):

    _validate_date(issue_date, "issue_date")
    _validate_date(maturity_date, "maturity_date")
    _validate_date(settlement_date, "settlement_date")

    if issue_date >= maturity_date:
        raise ValueError("Issue date must precede maturity date")

    if settlement_date < issue_date:
        raise ValueError("Settlement cannot precede issue date")

    if settlement_date >= maturity_date:
        raise ValueError("Settlement must precede maturity")

    coupon_rate = _decimal(coupon_rate, "coupon_rate")
    face_value = _decimal(face_value, "face_value")

    if coupon_rate < 0:
        raise ValueError("Coupon rate cannot be negative")

    if face_value <= 0:
        raise ValueError("Face value must be positive")

    frequency_number = _validate_frequency(frequency)

    schedule = generate_schedule(
        issue_date=issue_date,
        maturity_date=maturity_date,
        frequency=frequency,
        business_day_convention=business_day_convention,
        end_of_month=end_of_month,
        stub_type=stub_type,
        holidays=holidays,
    )

    with localcontext() as ctx:
        ctx.prec = 40

        accrued = _get_accrued_interest(
            settlement_date,
            schedule,
            face_value,
            coupon_rate,
            day_count,
        )

    cashflows = _future_cashflows(
        settlement_date,
        schedule,
        face_value,
        coupon_rate,
        day_count,
    )

    if not cashflows:
        raise ValueError("No future cash flows remain")

    return (
        coupon_rate,
        face_value,
        frequency_number,
        accrued * D("100") / face_value,
        cashflows,
    )


def price_bond(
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

    yield_rate = _decimal(yield_rate, "yield_rate")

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

    with localcontext() as ctx:
        ctx.prec = 40

        dirty_raw = _calculate_dirty_price(
            yield_rate,
            settlement_date,
            cashflows,
            frequency_number,
            day_count,
            face_value,
        )

        dirty = dirty_raw.quantize(PRICE_QUANTUM)
        accrued = accrued.quantize(PRICE_QUANTUM)
        clean = (dirty - accrued).quantize(PRICE_QUANTUM)

    return {
        "clean_price": clean,
        "dirty_price": dirty,
        "accrued_interest": accrued,
    }


def _price_residual(
    yield_rate: Decimal,
    target_dirty: Decimal,
    settlement_date: date,
    cashflows: list[tuple[date, Decimal]],
    frequency: int,
    day_count: str,
    face_value: Decimal,
) -> Decimal:

    calculated = _calculate_dirty_price(
        yield_rate,
        settlement_date,
        cashflows,
        frequency,
        day_count,
        face_value,
    )

    return calculated - target_dirty


def _brent_fallback(
    objective,
    lower: Decimal,
    upper: Decimal,
    tolerance: Decimal,
) -> Decimal:

    from scipy.optimize import brentq

    def float_objective(x):
        return float(objective(D(str(x))))

    root = brentq(
        float_objective,
        float(lower),
        float(upper),
        xtol=1e-13,
        rtol=1e-14,
        maxiter=200,
    )

    result = D(str(root))

    if abs(objective(result)) > tolerance:
        raise ArithmeticError(
            "Brent solver did not meet the price tolerance"
        )

    return result


def solve_ytm(
    target_clean_price,
    issue_date: date,
    maturity_date: date,
    settlement_date: date,
    coupon_rate,
    frequency: str = "semiannual",
    face_value="100",
    day_count: str = "ACT/ACT ISDA",
    business_day_convention: str = "Following",
    end_of_month: bool = False,
    stub_type: str = "short_first",
    holidays: Optional[set[date]] = None,
    initial_guess="0.05",
    tolerance="1e-12",
    max_iterations: int = 100,
) -> Decimal:

    target_clean = _decimal(
        target_clean_price,
        "target_clean_price",
    )

    guess = _decimal(initial_guess, "initial_guess")
    tolerance = _decimal(tolerance, "tolerance")

    if target_clean <= 0:
        raise ValueError("Target clean price must be positive")

    if tolerance <= 0:
        raise ValueError("Tolerance must be positive")

    if max_iterations <= 0:
        raise ValueError("max_iterations must be positive")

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

    target_dirty = target_clean + accrued

    def objective(y):
        return _price_residual(
            y,
            target_dirty,
            settlement_date,
            cashflows,
            frequency_number,
            day_count,
            face_value,
        )

    lower = D(-frequency_number) + D("1e-12")
    upper = D("1.0")

    while objective(lower) * objective(upper) > 0:
        upper *= D("2")

        if upper > D("100"):
            raise ValueError(
                "Unable to bracket a valid YTM solution"
            )

    if not lower < guess < upper:
        guess = D("0.05")

    with localcontext() as ctx:
        ctx.prec = 40

        for _ in range(max_iterations):

            residual = objective(guess)

            if abs(residual) <= tolerance:
                return +guess

            step = D("0.000001")

            left = max(lower, guess - step)
            right = min(upper, guess + step)

            if left == right:
                break

            derivative = (
                objective(right) - objective(left)
            ) / (right - left)

            if derivative == 0:
                break

            candidate = guess - residual / derivative

            if not lower < candidate < upper:
                break

            if abs(candidate - guess) <= D("1e-24"):
                guess = candidate

                if abs(objective(guess)) <= tolerance:
                    return +guess

                break

            guess = candidate

    return _brent_fallback(
        objective,
        lower,
        upper,
        tolerance,
    )
