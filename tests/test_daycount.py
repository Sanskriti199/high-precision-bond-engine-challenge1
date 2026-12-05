
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from src.daycount import day_count_fraction


def test_same_date():
    d = date(2024, 1, 1)

    assert day_count_fraction(d, d, "ACT/360") == Decimal("0")


def test_act_360():
    start = date(2024, 1, 1)
    end = date(2024, 7, 1)

    expected = Decimal(182) / Decimal(360)

    assert day_count_fraction(start, end, "ACT/360") == expected


def test_act_365f():
    start = date(2023, 1, 1)
    end = date(2024, 1, 1)

    expected = Decimal(365) / Decimal(365)

    assert day_count_fraction(start, end, "ACT/365F") == expected


def test_30_360_us():
    start = date(2024, 1, 31)
    end = date(2024, 2, 29)

    expected = Decimal(29) / Decimal(360)

    assert day_count_fraction(start, end, "30/360 US") == expected


def test_30_360_eurobond():
    start = date(2024, 1, 31)
    end = date(2024, 2, 29)

    assert day_count_fraction(start, end, "30/360 Eurobond") == (
        Decimal(29) / Decimal(360)
    )


def test_february_end_us():
    start = date(2024, 2, 29)
    end = date(2024, 3, 31)

    expected = Decimal(30) / Decimal(360)

    assert day_count_fraction(start, end, "30/360 US") == expected


def test_leap_year_act_act_isda():
    start = date(2024, 1, 1)
    end = date(2025, 1, 1)

    assert day_count_fraction(start, end, "ACT/ACT ISDA") == Decimal(1)


def test_act_act_crosses_leap_year():
    start = date(2023, 7, 1)
    end = date(2024, 7, 1)

    expected = (
        Decimal(184) / Decimal(365)
        + Decimal(182) / Decimal(366)
    )

    assert day_count_fraction(start, end, "ACT/ACT ISDA") == expected


def test_february_29_is_counted():
    start = date(2024, 2, 28)
    end = date(2024, 3, 1)

    assert day_count_fraction(start, end, "ACT/365F") == (
        Decimal(2) / Decimal(365)
    )


def test_reverse_interval():
    start = date(2024, 1, 1)
    end = date(2024, 7, 1)

    forward = day_count_fraction(start, end, "ACT/360")
    backward = day_count_fraction(end, start, "ACT/360")

    assert forward == -backward


def test_unsupported_convention():
    with pytest.raises(ValueError):
        day_count_fraction(
            date(2024, 1, 1),
            date(2024, 2, 1),
            "ACT/ACT ICMA"
        )


def test_invalid_date_type():
    with pytest.raises(TypeError):
        day_count_fraction(
            datetime(2024, 1, 1),
            date(2024, 2, 1),
            "ACT/360"
        )


def test_invalid_convention_type():
    with pytest.raises(TypeError):
        day_count_fraction(
            date(2024, 1, 1),
            date(2024, 2, 1),
            None
        )


# ---------------- HYPOTHESIS PROPERTY TESTS ----------------

date_strategy = st.dates(
    min_value=date(1900, 1, 1),
    max_value=date(2099, 12, 31)
)


@pytest.mark.parametrize(
    "convention",
    [
        "30/360 US",
        "30/360 Eurobond",
        "ACT/360",
        "ACT/365F",
        "ACT/ACT ISDA",
    ]
)
@given(start=date_strategy, end=date_strategy)
def test_reverse_symmetry(convention, start, end):
    forward = day_count_fraction(start, end, convention)
    backward = day_count_fraction(end, start, convention)

    assert forward == -backward


@pytest.mark.parametrize(
    "convention",
    [
        "ACT/360",
        "ACT/365F",
        "ACT/ACT ISDA",
    ]
)
@given(start=date_strategy)
def test_actual_conventions_are_non_negative_for_forward_dates(
    convention, start
):
    end = start + timedelta(days=1)

    result = day_count_fraction(start, end, convention)

    assert result > Decimal("0")


@pytest.mark.parametrize(
    "convention",
    [
        "30/360 US",
        "30/360 Eurobond",
        "ACT/360",
        "ACT/365F",
        "ACT/ACT ISDA",
    ]
)
@given(d=date_strategy)
def test_same_date_always_zero(convention, d):
    assert day_count_fraction(d, d, convention) == Decimal("0")


@given(
    start=st.dates(
        min_value=date(1900, 1, 1),
        max_value=date(2098, 12, 31)
    ),
    days=st.integers(min_value=1, max_value=365)
)
def test_act_360_matches_actual_days(start, days):
    end = start + timedelta(days=days)

    actual = day_count_fraction(start, end, "ACT/360")
    expected = Decimal(days) / Decimal(360)

    assert actual == expected


@given(
    start=st.dates(
        min_value=date(1900, 1, 1),
        max_value=date(2098, 12, 31)
    ),
    days=st.integers(min_value=1, max_value=365)
)
def test_act_365f_matches_actual_days(start, days):
    end = start + timedelta(days=days)

    actual = day_count_fraction(start, end, "ACT/365F")
    expected = Decimal(days) / Decimal(365)

    assert actual == expected


def test_act_act_full_calendar_year():
    for year in range(2000, 2100):
        start = date(year, 1, 1)
        end = date(year + 1, 1, 1)

        assert day_count_fraction(
            start, end, "ACT/ACT ISDA"
        ) == Decimal("1")
