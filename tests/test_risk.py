
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from src.risk import calculate_bond_risk


ISSUE = date(2024, 1, 1)
MATURITY = date(2029, 1, 1)
SETTLEMENT = date(2024, 1, 1)


def risk(**overrides):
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

    return calculate_bond_risk(**params)


def test_all_risk_metrics_are_returned():
    result = risk()

    expected_keys = {
        "dirty_price",
        "macaulay_duration",
        "modified_duration",
        "convexity",
        "dv01",
    }

    assert set(result.keys()) == expected_keys


def test_risk_metrics_are_positive():
    result = risk()

    assert result["dirty_price"] > 0
    assert result["macaulay_duration"] > 0
    assert result["modified_duration"] > 0
    assert result["convexity"] > 0
    assert result["dv01"] > 0


def test_macaulay_duration_exceeds_modified_duration():
    result = risk()

    assert (
        result["macaulay_duration"]
        > result["modified_duration"]
    )


def test_modified_duration_relationship():
    result = risk()

    expected = (
        result["macaulay_duration"]
        / (Decimal("1") + Decimal("0.05"))
    )

    assert abs(
        result["modified_duration"] - expected
    ) < Decimal("1e-25")


def test_zero_coupon_duration():
    result = risk(
        coupon_rate="0",
        yield_rate="0.05",
        maturity_date=date(2026, 1, 1),
    )

    expected_duration = Decimal("2")

    assert abs(
        result["macaulay_duration"] - expected_duration
    ) < Decimal("1e-20")


def test_zero_coupon_convexity():
    result = risk(
        coupon_rate="0",
        yield_rate="0.05",
        maturity_date=date(2026, 1, 1),
    )

    expected = (
        Decimal("2")
        * Decimal("3")
        / (Decimal("1.05") ** 2)
    )

    assert abs(
        result["convexity"] - expected
    ) < Decimal("1e-20")


def test_dv01_relationship():
    result = risk()

    expected = (
        result["modified_duration"]
        * result["dirty_price"]
        * Decimal("0.0001")
    )

    assert abs(result["dv01"] - expected) < Decimal("1e-25")


def test_longer_maturity_has_higher_duration():
    short = risk(
        maturity_date=date(2026, 1, 1),
    )

    long = risk(
        maturity_date=date(2034, 1, 1),
    )

    assert (
        long["macaulay_duration"]
        > short["macaulay_duration"]
    )


def test_higher_coupon_has_lower_duration():
    low_coupon = risk(coupon_rate="0.02")
    high_coupon = risk(coupon_rate="0.10")

    assert (
        low_coupon["macaulay_duration"]
        > high_coupon["macaulay_duration"]
    )


def test_negative_yield():
    result = risk(yield_rate="-0.01")

    assert result["modified_duration"] > 0
    assert result["convexity"] > 0


def test_quarterly_frequency():
    result = risk(
        frequency="quarterly",
        maturity_date=date(2028, 1, 1),
    )

    assert result["macaulay_duration"] > 0


def test_semiannual_frequency():
    result = risk(
        frequency="semiannual",
    )

    assert result["dv01"] > 0


def test_custom_face_value():
    standard = risk(face_value="100")
    custom = risk(face_value="1000")

    assert abs(
        standard["dirty_price"] - custom["dirty_price"]
    ) < Decimal("1e-25")

    assert abs(
        standard["dv01"] - custom["dv01"]
    ) < Decimal("1e-25")


def test_float_yield_rejected():
    with pytest.raises(TypeError):
        risk(yield_rate=0.05)


def test_invalid_frequency_rejected():
    with pytest.raises(ValueError):
        risk(frequency="monthly")


def test_yield_below_compounding_limit_rejected():
    with pytest.raises(ValueError):
        risk(yield_rate="-1.0")


def test_settlement_before_issue_rejected():
    with pytest.raises(ValueError):
        risk(settlement_date=date(2023, 12, 1))


@given(
    yield_rate=st.decimals(
        min_value="-0.02",
        max_value="0.20",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_risk_metrics_positive_for_valid_yields(yield_rate):
    result = risk(yield_rate=yield_rate)

    assert result["macaulay_duration"] > 0
    assert result["modified_duration"] > 0
    assert result["convexity"] > 0
    assert result["dv01"] > 0


@given(
    coupon=st.decimals(
        min_value="0",
        max_value="0.15",
        places=4,
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_risk_metrics_valid_for_different_coupons(coupon):
    result = risk(coupon_rate=coupon)

    assert result["macaulay_duration"] > 0
    assert result["modified_duration"] > 0
    assert result["dv01"] > 0
