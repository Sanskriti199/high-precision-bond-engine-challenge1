
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from src.pricing import price_bond, solve_ytm


ISSUE = date(2024, 1, 1)
MATURITY = date(2029, 1, 1)
SETTLEMENT = date(2024, 1, 1)


def price(**overrides):
    params = {
        "issue_date": ISSUE,
        "maturity_date": MATURITY,
        "settlement_date": SETTLEMENT,
        "coupon_rate": "0.05",
        "yield_rate": "0.05",
        "frequency": "annual",
        "face_value": "100",
        "day_count": "ACT/ACT ISDA",
    }

    params.update(overrides)
    return price_bond(**params)


def test_par_bond():
    result = price()

    assert abs(result["clean_price"] - Decimal("100")) < Decimal("1e-25")


def test_clean_plus_accrued_equals_dirty():
    result = price(
        settlement_date=date(2024, 6, 1),
        frequency="annual",
    )

    assert (
        result["clean_price"] + result["accrued_interest"]
        == result["dirty_price"]
    )


def test_zero_coupon_closed_form():
    result = price(
        coupon_rate="0",
        yield_rate="0.05",
        frequency="annual",
        maturity_date=date(2026, 1, 1),
    )

    expected = Decimal("100") / (Decimal("1.05") ** 2)

    assert abs(result["dirty_price"] - expected) < Decimal("1e-20")


def test_negative_yield():
    result = price(yield_rate="-0.01")

    assert result["clean_price"] > Decimal("100")


def test_price_decreases_with_yield():
    low = price(yield_rate="0.03")
    high = price(yield_rate="0.07")

    assert low["clean_price"] > high["clean_price"]


def test_settlement_on_coupon_date():
    result = price(
        settlement_date=date(2025, 1, 1),
        frequency="annual",
    )

    assert result["accrued_interest"] == Decimal("0")


def test_settlement_after_issue():
    result = price(
        settlement_date=date(2024, 7, 1),
    )

    assert result["accrued_interest"] > Decimal("0")


def test_short_maturity():
    result = price(
        maturity_date=date(2024, 2, 1),
        coupon_rate="0.05",
        yield_rate="0.05",
        frequency="semiannual",
    )

    assert result["dirty_price"] > Decimal("0")


def test_very_long_maturity():
    result = price(
        maturity_date=date(2074, 1, 1),
        coupon_rate="0.05",
        yield_rate="0.06",
        frequency="annual",
    )

    assert result["clean_price"] > Decimal("0")


def test_custom_face_value():
    result = price(face_value="1000")

    assert abs(result["clean_price"] - Decimal("100")) < Decimal("1e-25")


def test_float_input_rejected():
    with pytest.raises(TypeError):
        price(coupon_rate=0.05)


def test_yield_must_be_above_compounding_limit():
    with pytest.raises(ValueError):
        price(yield_rate="-1.0")


def test_settlement_before_issue_rejected():
    with pytest.raises(ValueError):
        price(settlement_date=date(2023, 12, 1))


def test_settlement_at_maturity_rejected():
    with pytest.raises(ValueError):
        price(settlement_date=MATURITY)


def test_ytm_round_trip():
    original_yield = Decimal("0.065")

    result = price(yield_rate=original_yield)

    recovered_yield = solve_ytm(
        target_clean_price=result["clean_price"],
        issue_date=ISSUE,
        maturity_date=MATURITY,
        settlement_date=SETTLEMENT,
        coupon_rate="0.05",
        frequency="annual",
        face_value="100",
        day_count="ACT/ACT ISDA",
    )

    assert abs(recovered_yield - original_yield) < Decimal("1e-8")


def test_ytm_negative_yield():
    original_yield = Decimal("-0.01")

    result = price(yield_rate=original_yield)

    recovered = solve_ytm(
        result["clean_price"],
        ISSUE,
        MATURITY,
        SETTLEMENT,
        "0.05",
        frequency="annual",
        day_count="ACT/ACT ISDA",
    )

    assert abs(recovered - original_yield) < Decimal("1e-8")


# ---------------- HYPOTHESIS PROPERTY TESTS ----------------

@given(
    coupon=st.decimals(
        min_value="0.01",
        max_value="0.15",
        allow_nan=False,
        allow_infinity=False,
        places=4,
    ),
    yield_rate=st.decimals(
        min_value="-0.02",
        max_value="0.20",
        allow_nan=False,
        allow_infinity=False,
        places=4,
    ),
)
def test_price_ytm_round_trip(coupon, yield_rate):
    result = price(
        coupon_rate=coupon,
        yield_rate=yield_rate,
    )

    recovered = solve_ytm(
        result["clean_price"],
        ISSUE,
        MATURITY,
        SETTLEMENT,
        coupon,
        frequency="annual",
        day_count="ACT/ACT ISDA",
    )

    assert abs(recovered - yield_rate) < Decimal("1e-8")


@given(
    yield_1=st.decimals(
        min_value="-0.01",
        max_value="0.10",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
    spread=st.decimals(
        min_value="0.0001",
        max_value="0.05",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_price_monotonicity(yield_1, spread):
    yield_2 = yield_1 + spread

    low_yield = price(yield_rate=yield_1)
    high_yield = price(yield_rate=yield_2)

    assert low_yield["dirty_price"] > high_yield["dirty_price"]


@given(
    coupon=st.decimals(
        min_value="0",
        max_value="0.15",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_par_bond_property(coupon):
    result = price(
        coupon_rate=coupon,
        yield_rate=coupon,
    )

    assert abs(result["clean_price"] - Decimal("100")) < Decimal("1e-20")


@given(
    settlement_day=st.integers(min_value=2, max_value=364),
)
def test_accrued_interest_is_non_negative(settlement_day):
    settlement = date(2024, 1, 1).fromordinal(
        date(2024, 1, 1).toordinal() + settlement_day
    )

    result = price(
        settlement_date=settlement,
    )

    assert result["accrued_interest"] >= Decimal("0")


@given(
    yield_rate=st.decimals(
        min_value="-0.02",
        max_value="0.20",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_clean_dirty_identity(yield_rate):
    result = price(
        settlement_date=date(2024, 6, 1),
        yield_rate=yield_rate,
    )

    assert (
        result["clean_price"] + result["accrued_interest"]
        == result["dirty_price"]
    )
