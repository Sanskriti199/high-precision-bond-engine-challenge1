
from datetime import date, datetime
from decimal import Decimal, localcontext


SUPPORTED_CONVENTIONS = {
    "30/360 US",
    "30/360 EUROBOND",
    "ACT/360",
    "ACT/365F",
    "ACT/ACT ISDA",
}


def _validate_dates(start: date, end: date) -> None:
    if isinstance(start, datetime) or isinstance(end, datetime):
        raise TypeError("Use datetime.date, not datetime.datetime")

    if not isinstance(start, date) or not isinstance(end, date):
        raise TypeError("start and end must be datetime.date objects")


def _is_last_day_of_february(d: date) -> bool:
    return d.month == 2 and d.day == 29 if _is_leap_year(d.year) else (
        d.month == 2 and d.day == 28
    )


def _is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_30_360_us(start: date, end: date) -> int:
    """
    US/NASD 30/360 convention.
    """
    d1 = start.day
    d2 = end.day

    start_feb_end = _is_last_day_of_february(start)
    end_feb_end = _is_last_day_of_february(end)

    if start_feb_end:
        d1 = 30

    if end_feb_end and start_feb_end:
        d2 = 30

    if d2 == 31 and d1 >= 30:
        d2 = 30

    if d1 == 31:
        d1 = 30

    return (
        360 * (end.year - start.year)
        + 30 * (end.month - start.month)
        + d2 - d1
    )


def _days_30_360_eurobond(start: date, end: date) -> int:
    """
    European 30E/360 convention.
    """
    d1 = min(start.day, 30)
    d2 = min(end.day, 30)

    return (
        360 * (end.year - start.year)
        + 30 * (end.month - start.month)
        + d2 - d1
    )


def _act_act_isda(start: date, end: date) -> Decimal:
    """
    ACT/ACT ISDA.

    Each calendar-year portion is divided by:
    - 365 for a normal year
    - 366 for a leap year
    """
    result = Decimal("0")
    current = start

    with localcontext() as ctx:
        ctx.prec = 28

        while current < end:
            year = current.year

            if year == 9999:
                next_year = end
            else:
                next_year = date(year + 1, 1, 1)

            segment_end = min(end, next_year)
            actual_days = (segment_end - current).days

            denominator = 366 if _is_leap_year(year) else 365

            result += Decimal(actual_days) / Decimal(denominator)
            current = segment_end

    return result


def day_count_fraction(
    start: date,
    end: date,
    convention: str
) -> Decimal:
    """
    Calculate the year fraction between two dates.

    Supported conventions:
        30/360 US
        30/360 Eurobond
        ACT/360
        ACT/365F
        ACT/ACT ISDA

    Returns:
        Decimal year fraction.

    Raises:
        TypeError: Invalid date inputs.
        ValueError: Unsupported day-count convention.
    """
    _validate_dates(start, end)

    if not isinstance(convention, str):
        raise TypeError("convention must be a string")

    convention = convention.strip().upper()

    if convention not in SUPPORTED_CONVENTIONS:
        raise ValueError(
            f"Unsupported convention: {convention}. "
            f"Supported: {sorted(SUPPORTED_CONVENTIONS)}"
        )

    if start == end:
        return Decimal("0")

    if start > end:
        return -day_count_fraction(end, start, convention)

    if convention == "30/360 US":
        days = _days_30_360_us(start, end)
        denominator = 360

    elif convention == "30/360 EUROBOND":
        days = _days_30_360_eurobond(start, end)
        denominator = 360

    elif convention == "ACT/360":
        days = (end - start).days
        denominator = 360

    elif convention == "ACT/365F":
        days = (end - start).days
        denominator = 365

    elif convention == "ACT/ACT ISDA":
        return _act_act_isda(start, end)

    return Decimal(days) / Decimal(denominator)
