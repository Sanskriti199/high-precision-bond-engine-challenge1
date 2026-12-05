
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from src.elasticity import (
    estimate_demand,
    calculate_price_elasticity,
    analyze_demand,
)


D = Decimal


def test_reference_point_returns_base_demand():
    demand = estimate_demand(
        price="100",
        yield_spread="0.01",
        base_demand="1000",
    )

    assert abs(demand - D("1000")) < D("1e-25")


def test_reference_point_returns_base_elasticity():
    elasticity = calculate_price_elasticity(
        yield_spread="0.01",
        price_elasticity="-1.2",
    )

    assert elasticity == D("-1.2")


def test_higher_price_reduces_demand():
    low_price = estimate_demand(
        price="95",
        yield_spread="0.01",
    )

    high_price = estimate_demand(
        price="105",
        yield_spread="0.01",
    )

    assert low_price > high_price


def test_lower_price_increases_demand():
    reference = estimate_demand(
        price="100",
        yield_spread="0.01",
    )

    lower_price = estimate_demand(
        price="90",
        yield_spread="0.01",
    )

    assert lower_price > reference


def test_higher_spread_increases_demand():
    low_spread = estimate_demand(
        price="100",
        yield_spread="0.01",
    )

    high_spread = estimate_demand(
        price="100",
        yield_spread="0.02",
    )

    assert high_spread > low_spread


def test_spread_changes_price_elasticity_with_interaction():
    elasticity = calculate_price_elasticity(
        yield_spread="0.02",
        reference_spread="0.01",
        price_elasticity="-1.2",
        interaction="-5",
    )

    assert elasticity == D("-1.25")


def test_zero_interaction_keeps_elasticity_constant():
    first = calculate_price_elasticity(
        yield_spread="0.01",
        interaction="0",
    )

    second = calculate_price_elasticity(
        yield_spread="0.05",
        interaction="0",
    )

    assert first == second


def test_demand_changes_with_interaction():
    demand_without_interaction = estimate_demand(
        price="110",
        yield_spread="0.03",
        interaction="0",
    )

    demand_with_interaction = estimate_demand(
        price="110",
        yield_spread="0.03",
        interaction="-5",
    )

    assert demand_without_interaction != demand_with_interaction


def test_analyze_demand_returns_both_metrics():
    result = analyze_demand(
        price="100",
        yield_spread="0.01",
    )

    assert "estimated_demand" in result
    assert "price_elasticity" in result

    assert result["estimated_demand"] == D("1000")
    assert result["price_elasticity"] == D("-1.2")


@pytest.mark.parametrize(
    "kwargs",
    [
        {
            "price": "0",
            "yield_spread": "0.01",
        },
        {
            "price": "-10",
            "yield_spread": "0.01",
        },
        {
            "price": "100",
            "yield_spread": "0.01",
            "reference_price": "0",
        },
        {
            "price": "100",
            "yield_spread": "0.01",
            "base_demand": "0",
        },
        {
            "price": "100",
            "yield_spread": "0.01",
            "base_demand": "-100",
        },
    ],
)
def test_invalid_demand_inputs(kwargs):
    with pytest.raises(ValueError):
        estimate_demand(**kwargs)


def test_float_price_is_rejected():
    with pytest.raises(TypeError):
        estimate_demand(
            price=100.0,
            yield_spread="0.01",
        )


def test_float_spread_is_rejected():
    with pytest.raises(TypeError):
        calculate_price_elasticity(
            yield_spread=0.02,
        )


def test_non_finite_values_are_rejected():
    with pytest.raises(ValueError):
        estimate_demand(
            price="NaN",
            yield_spread="0.01",
        )


@given(
    price=st.decimals(
        min_value=D("50"),
        max_value=D("150"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    ),
    spread=st.decimals(
        min_value=D("0"),
        max_value=D("0.10"),
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_demand_is_always_positive(price, spread):
    demand = estimate_demand(
        price=price,
        yield_spread=spread,
    )

    assert demand > 0
    assert demand.is_finite()


@given(
    spread=st.decimals(
        min_value=D("0"),
        max_value=D("0.10"),
        places=4,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_elasticity_is_finite(spread):
    result = calculate_price_elasticity(
        yield_spread=spread,
        interaction="-2",
    )

    assert result.is_finite()


def test_custom_reference_values():
    demand = estimate_demand(
        price="95",
        yield_spread="0.025",
        base_demand="500",
        reference_price="95",
        reference_spread="0.025",
    )

    assert demand == D("500")


def test_positive_elasticity_is_supported():
    elasticity = calculate_price_elasticity(
        yield_spread="0.01",
        price_elasticity="0.5",
    )

    assert elasticity == D("0.5")
