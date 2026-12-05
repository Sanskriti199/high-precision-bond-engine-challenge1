
from datetime import date, timedelta

import pytest
from hypothesis import given, strategies as st

from src.schedule import (
    generate_schedule,
    adjust_business_day,
    _add_months,
)


def test_annual_schedule():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2027, 1, 1),
        frequency="annual",
    )

    assert len(periods) == 3
    assert periods[0].accrual_start == date(2024, 1, 1)
    assert periods[-1].accrual_end == date(2027, 1, 1)
    assert all(not p.is_stub for p in periods)


def test_semiannual_schedule():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2026, 1, 1),
        frequency="semiannual",
    )

    assert len(periods) == 4


def test_quarterly_schedule():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2025, 1, 1),
        frequency="quarterly",
    )

    assert len(periods) == 4


def test_short_first_stub():
    periods = generate_schedule(
        date(2024, 2, 15),
        date(2025, 1, 1),
        frequency="quarterly",
        stub_type="short_first",
    )

    assert periods[0].accrual_start == date(2024, 2, 15)
    assert periods[0].is_stub


def test_long_first_stub():
    periods = generate_schedule(
        date(2024, 2, 15),
        date(2025, 1, 1),
        frequency="quarterly",
        stub_type="long_first",
    )

    assert periods[0].accrual_start == date(2024, 2, 15)
    assert periods[0].accrual_end == date(2024, 7, 1)
    assert periods[0].is_stub


def test_short_last_stub():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2024, 11, 15),
        frequency="quarterly",
        stub_type="short_last",
    )

    assert periods[-1].accrual_end == date(2024, 11, 15)
    assert periods[-1].is_stub


def test_long_last_stub():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2024, 11, 15),
        frequency="quarterly",
        stub_type="long_last",
    )

    assert periods[-1].accrual_start == date(2024, 7, 1)
    assert periods[-1].accrual_end == date(2024, 11, 15)
    assert periods[-1].is_stub


def test_following_convention():
    saturday = date(2024, 6, 1)

    adjusted = adjust_business_day(
        saturday,
        "Following",
    )

    assert adjusted == date(2024, 6, 3)


def test_modified_following():
    saturday = date(2024, 6, 1)

    adjusted = adjust_business_day(
        saturday,
        "Modified Following",
    )

    assert adjusted == date(2024, 6, 3)



def test_holiday_adjustment():
    holiday = date(2024, 6, 3)

    adjusted = adjust_business_day(
        holiday,
        "Following",
        holidays={holiday},
    )

    assert adjusted == date(2024, 6, 4)


def test_eom_roll():
    result = _add_months(
        date(2024, 1, 31),
        1,
        end_of_month=True,
    )

    assert result == date(2024, 2, 29)


def test_eom_roll_without_rule():
    result = _add_months(
        date(2024, 1, 31),
        1,
        end_of_month=False,
    )

    assert result == date(2024, 2, 29)


def test_leap_year_schedule():
    periods = generate_schedule(
        date(2024, 2, 29),
        date(2026, 2, 28),
        frequency="annual",
        end_of_month=True,
    )

    assert periods[0].accrual_start == date(2024, 2, 29)
    assert periods[0].accrual_end == date(2025, 2, 28)


def test_maturity_under_one_period():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2024, 2, 15),
        frequency="semiannual",
    )

    assert len(periods) == 1
    assert periods[0].is_stub


def test_schedule_boundaries_are_contiguous():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2027, 1, 1),
        frequency="quarterly",
    )

    for first, second in zip(periods[:-1], periods[1:]):
        assert first.accrual_end == second.accrual_start


def test_payment_dates_are_business_days():
    periods = generate_schedule(
        date(2024, 1, 1),
        date(2025, 1, 1),
        frequency="quarterly",
    )

    for period in periods:
        assert period.payment_date.weekday() < 5


def test_invalid_dates():
    with pytest.raises(ValueError):
        generate_schedule(
            date(2025, 1, 1),
            date(2024, 1, 1),
        )


def test_invalid_frequency():
    with pytest.raises(ValueError):
        generate_schedule(
            date(2024, 1, 1),
            date(2025, 1, 1),
            frequency="monthly",
        )


def test_invalid_stub():
    with pytest.raises(ValueError):
        generate_schedule(
            date(2024, 1, 1),
            date(2025, 1, 1),
            stub_type="irregular",
        )


# ---------------- HYPOTHESIS TESTS ----------------

valid_dates = st.dates(
    min_value=date(1950, 1, 1),
    max_value=date(2090, 12, 31),
)


@pytest.mark.parametrize(
    "frequency",
    ["annual", "semiannual", "quarterly"],
)
@given(
    issue=valid_dates,
    days=st.integers(min_value=1, max_value=3650),
)
def test_generated_schedule_is_ordered(frequency, issue, days):
    maturity = issue + timedelta(days=days)

    periods = generate_schedule(
        issue,
        maturity,
        frequency=frequency,
    )

    assert periods

    assert periods[0].accrual_start == issue
    assert periods[-1].accrual_end == maturity

    for period in periods:
        assert period.accrual_start < period.accrual_end


@pytest.mark.parametrize(
    "stub_type",
    [
        "short_first",
        "long_first",
        "short_last",
        "long_last",
    ],
)
@given(
    issue=valid_dates,
    days=st.integers(min_value=1, max_value=3650),
)
def test_all_stub_types_preserve_maturity(
    stub_type, issue, days
):
    maturity = issue + timedelta(days=days)

    periods = generate_schedule(
        issue,
        maturity,
        frequency="quarterly",
        stub_type=stub_type,
    )

    assert periods[0].accrual_start == issue
    assert periods[-1].accrual_end == maturity


@given(
    d=st.dates(
        min_value=date(1950, 1, 1),
        max_value=date(2090, 12, 31),
    ),
    months=st.integers(min_value=-120, max_value=120),
)
def test_month_shift_always_produces_valid_date(d, months):
    result = _add_months(d, months)

    assert isinstance(result, date)
    assert 1 <= result.day <= 31


@given(d=valid_dates)
def test_following_returns_business_day(d):
    adjusted = adjust_business_day(d, "Following")

    assert adjusted.weekday() < 5
    assert adjusted >= d


@given(d=valid_dates)
def test_modified_following_returns_business_day(d):
    adjusted = adjust_business_day(d, "Modified Following")

    assert adjusted.weekday() < 5

    if adjusted > d:
        assert adjusted.month == d.month
    else:
        assert adjusted <= d


def test_long_first_has_fewer_periods_than_short_first():
    issue = date(2024, 2, 15)
    maturity = date(2025, 1, 1)

    short = generate_schedule(
        issue, maturity,
        frequency="quarterly",
        stub_type="short_first",
    )

    long = generate_schedule(
        issue, maturity,
        frequency="quarterly",
        stub_type="long_first",
    )

    assert len(long) == len(short) - 1
