
from decimal import Decimal, localcontext
from typing import Any


D = Decimal


def _to_decimal(value: Any, name: str) -> Decimal:
    if isinstance(value, float):
        raise TypeError(f"{name} must not be a float")

    try:
        result = value if isinstance(value, Decimal) else D(str(value))
    except Exception as exc:
        raise TypeError(
            f"{name} must be a valid decimal number"
        ) from exc

    if not result.is_finite():
        raise ValueError(f"{name} must be finite")

    return result


def estimate_demand(
    price,
    yield_spread,
    base_demand="1000",
    reference_price="100",
    reference_spread="0.01",
    price_elasticity="-1.2",
    spread_sensitivity="15",
    interaction="0",
) -> Decimal:
    """
    Estimate bond demand using a log-linear demand model.

    Q = Q0 * exp(
        (alpha + gamma * spread_change) * ln(price/reference_price)
        + beta * spread_change
    )

    Yield spreads are expressed as decimal yield differences.
    For example, 0.01 represents 100 basis points.
    """

    price = _to_decimal(price, "price")
    yield_spread = _to_decimal(yield_spread, "yield_spread")
    base_demand = _to_decimal(base_demand, "base_demand")
    reference_price = _to_decimal(reference_price, "reference_price")
    reference_spread = _to_decimal(reference_spread, "reference_spread")
    alpha = _to_decimal(price_elasticity, "price_elasticity")
    beta = _to_decimal(spread_sensitivity, "spread_sensitivity")
    gamma = _to_decimal(interaction, "interaction")

    if price <= 0:
        raise ValueError("price must be positive")

    if reference_price <= 0:
        raise ValueError("reference_price must be positive")

    if base_demand <= 0:
        raise ValueError("base_demand must be positive")

    with localcontext() as ctx:
        ctx.prec = 40

        spread_change = yield_spread - reference_spread

        log_price_ratio = (
            price / reference_price
        ).ln()

        effective_elasticity = (
            alpha + gamma * spread_change
        )

        exponent = (
            effective_elasticity * log_price_ratio
            + beta * spread_change
        )

        demand = base_demand * exponent.exp()

        if not demand.is_finite():
            raise ArithmeticError(
                "Demand calculation produced a non-finite result"
            )

        return +demand


def calculate_price_elasticity(
    yield_spread,
    reference_spread="0.01",
    price_elasticity="-1.2",
    interaction="0",
) -> Decimal:
    """
    Calculate point price elasticity of demand.

    Ep = alpha + gamma * (yield_spread - reference_spread)

    Negative elasticity means demand decreases as price increases.
    """

    yield_spread = _to_decimal(
        yield_spread, "yield_spread"
    )

    reference_spread = _to_decimal(
        reference_spread, "reference_spread"
    )

    alpha = _to_decimal(
        price_elasticity, "price_elasticity"
    )

    gamma = _to_decimal(
        interaction, "interaction"
    )

    with localcontext() as ctx:
        ctx.prec = 40

        elasticity = (
            alpha
            + gamma * (yield_spread - reference_spread)
        )

        return +elasticity


def analyze_demand(
    price,
    yield_spread,
    base_demand="1000",
    reference_price="100",
    reference_spread="0.01",
    price_elasticity="-1.2",
    spread_sensitivity="15",
    interaction="0",
) -> dict[str, Decimal]:
    """
    Calculate estimated demand and price elasticity together.
    """

    demand = estimate_demand(
        price=price,
        yield_spread=yield_spread,
        base_demand=base_demand,
        reference_price=reference_price,
        reference_spread=reference_spread,
        price_elasticity=price_elasticity,
        spread_sensitivity=spread_sensitivity,
        interaction=interaction,
    )

    elasticity = calculate_price_elasticity(
        yield_spread=yield_spread,
        reference_spread=reference_spread,
        price_elasticity=price_elasticity,
        interaction=interaction,
    )

    return {
        "estimated_demand": demand,
        "price_elasticity": elasticity,
    }

