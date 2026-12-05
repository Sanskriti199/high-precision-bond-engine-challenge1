
import argparse
import csv
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from src.pricing import price_bond
from src.risk import calculate_bond_risk
from src.elasticity import analyze_demand


D = Decimal

BOND_DEFAULTS = {
    "frequency": "semiannual",
    "face_value": "100",
    "day_count": "ACT/ACT ISDA",
    "business_day_convention": "Following",
    "end_of_month": False,
    "stub_type": "short_first",
}

REQUIRED_FIELDS = {
    "issue_date",
    "maturity_date",
    "settlement_date",
    "coupon_rate",
    "yield_rate",
}


def _parse_date(value: Any, field_name: str) -> date:
    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be an ISO date string")

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"{field_name} must use YYYY-MM-DD format"
        ) from exc


def _to_decimal(value: Any, field_name: str) -> Decimal:
    if isinstance(value, float):
        raise TypeError(f"{field_name} must not be a float")

    try:
        result = value if isinstance(value, Decimal) else D(str(value))
    except Exception as exc:
        raise TypeError(
            f"{field_name} must be a valid decimal number"
        ) from exc

    if not result.is_finite():
        raise ValueError(f"{field_name} must be finite")

    return result


def _normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise TypeError("Each bond record must be a dictionary")

    missing = REQUIRED_FIELDS - record.keys()

    if missing:
        raise ValueError(
            f"Missing required bond fields: {sorted(missing)}"
        )

    normalized = dict(BOND_DEFAULTS)
    normalized.update(record)

    for field in (
        "issue_date",
        "maturity_date",
        "settlement_date",
    ):
        normalized[field] = _parse_date(
            normalized[field],
            field,
        )

    for field in (
        "coupon_rate",
        "yield_rate",
        "face_value",
    ):
        normalized[field] = _to_decimal(
            normalized[field],
            field,
        )

    if "holidays" in normalized and normalized["holidays"] is not None:
        normalized["holidays"] = [
            _parse_date(item, "holiday")
            for item in normalized["holidays"]
        ]

    return normalized


def _pricing_arguments(bond: dict[str, Any]) -> dict[str, Any]:
    fields = (
        "issue_date",
        "maturity_date",
        "settlement_date",
        "coupon_rate",
        "yield_rate",
        "frequency",
        "face_value",
        "day_count",
        "business_day_convention",
        "end_of_month",
        "stub_type",
        "holidays",
    )

    return {
        field: bond[field]
        for field in fields
        if field in bond
    }


def _risk_arguments(bond: dict[str, Any]) -> dict[str, Any]:
    return _pricing_arguments(bond)


def _extract_price_fields(price_result: Any) -> dict[str, Decimal]:
    """
    Normalize the pricing module's result into consistent engine keys.
    """

    if not isinstance(price_result, dict):
        raise TypeError("price_bond must return a dictionary")

    aliases = {
        "clean_price": (
            "clean_price",
            "clean",
        ),
        "dirty_price": (
            "dirty_price",
            "dirty",
        ),
        "accrued_interest": (
            "accrued_interest",
            "accrued",
        ),
    }

    normalized = {}

    for output_name, possible_names in aliases.items():
        value = next(
            (
                price_result[name]
                for name in possible_names
                if name in price_result
            ),
            None,
        )

        if value is None:
            raise KeyError(
                f"Pricing result is missing {output_name}"
            )

        normalized[output_name] = _to_decimal(
            value,
            output_name,
        )

    return normalized


def price_single_bond(record: dict[str, Any]) -> dict[str, Any]:
    """
    Price one bond and calculate its risk and demand metrics.

    The input record must include:
        issue_date, maturity_date, settlement_date,
        coupon_rate, yield_rate

    Optional demand fields:
        market_price, yield_spread, base_demand,
        reference_price, reference_spread,
        price_elasticity, spread_sensitivity, interaction
    """

    bond = _normalize_record(record)

    pricing_args = _pricing_arguments(bond)

    price_result = price_bond(**pricing_args)
    price_metrics = _extract_price_fields(price_result)

    risk_result = calculate_bond_risk(**_risk_arguments(bond))

    if not isinstance(risk_result, dict):
        raise TypeError(
            "calculate_bond_risk must return a dictionary"
        )

    result = {
        **price_metrics,
    }

    for key in (
        "macaulay_duration",
        "modified_duration",
        "convexity",
        "dv01",
    ):
        if key not in risk_result:
            raise KeyError(
                f"Risk result is missing {key}"
            )

        result[key] = _to_decimal(
            risk_result[key],
            key,
        )

    market_price = bond.get(
        "market_price",
        price_metrics["clean_price"],
    )

    yield_spread = bond.get("yield_spread", "0.01")

    demand_result = analyze_demand(
        price=market_price,
        yield_spread=yield_spread,
        base_demand=bond.get("base_demand", "1000"),
        reference_price=bond.get("reference_price", "100"),
        reference_spread=bond.get("reference_spread", "0.01"),
        price_elasticity=bond.get("price_elasticity", "-1.2"),
        spread_sensitivity=bond.get("spread_sensitivity", "15"),
        interaction=bond.get("interaction", "0"),
    )

    result.update({
        "estimated_demand": demand_result["estimated_demand"],
        "price_elasticity": demand_result["price_elasticity"],
    })

    return result


def price_bond_batch(
    records: Iterable[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Process multiple bonds and return one result per bond.

    NumPy is used for efficient batch-level input validation.
    Financial calculations remain Decimal-based.
    """

    if isinstance(records, dict):
        raise TypeError(
            "records must be an iterable of bond dictionaries"
        )

    batch = list(records)

    if not batch:
        return []

    record_array = np.asarray(batch, dtype=object)

    if record_array.ndim != 1:
        raise ValueError(
            "Each batch item must be a single bond dictionary"
        )

    for index, record in enumerate(record_array):
        if not isinstance(record, dict):
            raise TypeError(
                f"Bond at index {index} must be a dictionary"
            )

    results = []

    for record in record_array:
        results.append(price_single_bond(record))

    return results


def _serialize(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            key: _serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]

    return value


def load_input_file(path: str | Path) -> list[dict[str, Any]]:
    """
    Load bond records from a CSV or JSON file.
    """

    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    extension = file_path.suffix.lower()

    if extension == ".json":
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            data = data.get("bonds")

        if not isinstance(data, list):
            raise ValueError(
                "JSON input must be a list or an object containing 'bonds'"
            )

        return data

    if extension == ".csv":
        with file_path.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV file has no header")

            records = []

            for row in reader:
                record = dict(row)

                if "end_of_month" in record:
                    value = record["end_of_month"].strip().lower()

                    if value in ("true", "1", "yes"):
                        record["end_of_month"] = True
                    elif value in ("false", "0", "no", ""):
                        record["end_of_month"] = False
                    else:
                        raise ValueError(
                            "end_of_month must be true or false"
                        )

                records.append(record)

            return records

    raise ValueError("Input file must be CSV or JSON")


def save_output_file(
    results: list[dict[str, Any]],
    path: str | Path,
) -> None:
    """
    Save results as JSON or CSV.
    Decimal values are serialized as strings.
    """

    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    extension = file_path.suffix.lower()

    serialized = [
        _serialize(result)
        for result in results
    ]

    if extension == ".json":
        with file_path.open("w", encoding="utf-8") as file:
            json.dump(
                serialized,
                file,
                indent=4,
                ensure_ascii=False,
            )
        return

    if extension == ".csv":
        if not serialized:
            file_path.write_text("", encoding="utf-8")
            return

        fieldnames = list(serialized[0].keys())

        with file_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
            )

            writer.writeheader()
            writer.writerows(serialized)

        return

    raise ValueError("Output file must be CSV or JSON")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="High-Precision Bond Pricing Engine"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Input CSV or JSON file",
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Output CSV or JSON file",
    )

    args = parser.parse_args()

    records = load_input_file(args.input)

    results = price_bond_batch(records)

    save_output_file(results, args.output)

    print(f"Successfully processed {len(results)} bonds.")
    print(f"Output saved to: {args.output}")


if __name__ == "__main__":
    main()
