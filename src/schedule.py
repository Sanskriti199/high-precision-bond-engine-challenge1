
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from calendar import monthrange
from typing import Iterable, Optional


FREQUENCIES = {
    "annual": 1,
    "semiannual": 2,
    "quarterly": 4,
}

BUSINESS_DAY_CONVENTIONS = {
    "following",
    "modified following",
}

STUB_TYPES = {
    "short_first",
    "long_first",
    "short_last",
    "long_last",
}


@dataclass(frozen=True)
class CouponPeriod:
    accrual_start: date
    accrual_end: date
    payment_date: date
    is_stub: bool


def _validate_date(value: date, name: str) -> None:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise TypeError(f"{name} must be datetime.date")


def _is_month_end(d: date) -> bool:
    return d.day == monthrange(d.year, d.month)[1]


def _add_months(
    d: date,
    months: int,
    end_of_month: bool = False,
) -> date:

    total_months = d.year * 12 + (d.month - 1) + months

    year, month_index = divmod(total_months, 12)
    month = month_index + 1

    last_day = monthrange(year, month)[1]

    if end_of_month and _is_month_end(d):
        day = last_day
    else:
        day = min(d.day, last_day)

    return date(year, month, day)


def adjust_business_day(
    d: date,
    convention: str,
    holidays: Optional[Iterable[date]] = None,
) -> date:

    _validate_date(d, "date")

    if not isinstance(convention, str):
        raise TypeError("convention must be a string")

    convention = convention.strip().lower()

    if convention not in BUSINESS_DAY_CONVENTIONS:
        raise ValueError(
            f"Unsupported business-day convention: {convention}"
        )

    holiday_set = frozenset(holidays or ())

    for holiday in holiday_set:
        _validate_date(holiday, "holiday")

    def is_business_day(day: date) -> bool:
        return day.weekday() < 5 and day not in holiday_set

    if is_business_day(d):
        return d

    original_month = d.month

    following = d

    while not is_business_day(following):
        following += timedelta(days=1)

    if (
        convention == "modified following"
        and following.month != original_month
    ):
        preceding = d

        while not is_business_day(preceding):
            preceding -= timedelta(days=1)

        return preceding

    return following


def _generate_backward(
    issue_date: date,
    maturity_date: date,
    months_per_period: int,
    end_of_month: bool,
    stub_type: str,
) -> list[date]:

    dates = [maturity_date]
    current = maturity_date

    while True:
        previous = _add_months(
            current,
            -months_per_period,
            end_of_month,
        )

        if previous <= issue_date:
            break

        dates.append(previous)
        current = previous

    dates.append(issue_date)
    dates.reverse()

    if (
        stub_type == "long_first"
        and len(dates) > 2
        and dates[1] != _add_months(
            dates[0],
            months_per_period,
            end_of_month,
        )
    ):
        dates.pop(1)

    return dates


def _generate_forward(
    issue_date: date,
    maturity_date: date,
    months_per_period: int,
    end_of_month: bool,
    stub_type: str,
) -> list[date]:

    dates = [issue_date]
    current = issue_date

    while True:
        following = _add_months(
            current,
            months_per_period,
            end_of_month,
        )

        if following >= maturity_date:
            break

        dates.append(following)
        current = following

    dates.append(maturity_date)

    if (
        stub_type == "long_last"
        and len(dates) > 2
        and dates[-2] != _add_months(
            dates[-1],
            -months_per_period,
            end_of_month,
        )
    ):
        dates.pop(-2)

    return dates


def generate_schedule(
    issue_date: date,
    maturity_date: date,
    frequency: str = "semiannual",
    business_day_convention: str = "Following",
    end_of_month: bool = False,
    stub_type: str = "short_first",
    holidays: Optional[Iterable[date]] = None,
) -> list[CouponPeriod]:

    _validate_date(issue_date, "issue_date")
    _validate_date(maturity_date, "maturity_date")

    if issue_date >= maturity_date:
        raise ValueError(
            "issue_date must be earlier than maturity_date"
        )

    if not isinstance(frequency, str):
        raise TypeError("frequency must be a string")

    frequency = frequency.strip().lower()

    if frequency not in FREQUENCIES:
        raise ValueError(
            f"Unsupported frequency: {frequency}. "
            f"Supported: {sorted(FREQUENCIES)}"
        )

    if not isinstance(business_day_convention, str):
        raise TypeError(
            "business_day_convention must be a string"
        )

    business_day_convention = (
        business_day_convention.strip().lower()
    )

    if business_day_convention not in BUSINESS_DAY_CONVENTIONS:
        raise ValueError(
            f"Unsupported business-day convention: "
            f"{business_day_convention}"
        )

    if not isinstance(stub_type, str):
        raise TypeError("stub_type must be a string")

    stub_type = stub_type.strip().lower()

    if stub_type not in STUB_TYPES:
        raise ValueError(
            f"Unsupported stub type: {stub_type}"
        )

    if not isinstance(end_of_month, bool):
        raise TypeError(
            "end_of_month must be a boolean"
        )

    holiday_set = frozenset(holidays or ())

    for holiday in holiday_set:
        _validate_date(holiday, "holiday")

    months_per_period = 12 // FREQUENCIES[frequency]

    if stub_type.endswith("first"):
        boundaries = _generate_backward(
            issue_date,
            maturity_date,
            months_per_period,
            end_of_month,
            stub_type,
        )
    else:
        boundaries = _generate_forward(
            issue_date,
            maturity_date,
            months_per_period,
            end_of_month,
            stub_type,
        )

    periods = []

    for start, end in zip(boundaries[:-1], boundaries[1:]):

        if start >= end:
            raise ValueError(
                "Generated schedule contains invalid period"
            )

        payment_date = adjust_business_day(
            end,
            business_day_convention,
            holiday_set,
        )

        expected_end = _add_months(
            start,
            months_per_period,
            end_of_month,
        )

        is_stub = expected_end != end

        periods.append(
            CouponPeriod(
                accrual_start=start,
                accrual_end=end,
                payment_date=payment_date,
                is_stub=is_stub,
            )
        )

    return periods
