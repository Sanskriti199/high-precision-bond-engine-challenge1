
import csv
import json
from decimal import Decimal

import pytest

from src import engine


D = Decimal


def sample_bond(**overrides):
    bond = {
        "issue_date": "2024-01-01",
        "maturity_date": "2026-01-01",
        "settlement_date": "2024-06-01",
        "coupon_rate": "0.05",
        "yield_rate": "0.04",
        "frequency": "semiannual",
        "face_value": "100",
        "day_count": "ACT/ACT ISDA",
    }

    bond.update(overrides)
    return bond


def mock_financial_modules(monkeypatch):
    def fake_price_bond(**kwargs):
        return {
            "clean_price": D("101.25"),
            "dirty_price": D("103.75"),
            "accrued_interest": D("2.50"),
        }

    def fake_risk(**kwargs):
        return {
            "dirty_price": D("103.75"),
            "macaulay_duration": D("1.85"),
            "modified_duration": D("1.78"),
            "convexity": D("4.20"),
            "dv01": D("0.0185"),
        }

    monkeypatch.setattr(
        engine,
        "price_bond",
        fake_price_bond,
    )

    monkeypatch.setattr(
        engine,
        "calculate_bond_risk",
        fake_risk,
    )


def test_price_single_bond(monkeypatch):
    mock_financial_modules(monkeypatch)

    result = engine.price_single_bond(sample_bond())

    assert result["clean_price"] == D("101.25")
    assert result["dirty_price"] == D("103.75")
    assert result["accrued_interest"] == D("2.50")
    assert result["macaulay_duration"] == D("1.85")
    assert result["modified_duration"] == D("1.78")
    assert result["convexity"] == D("4.20")
    assert result["dv01"] == D("0.0185")
    assert result["estimated_demand"] > 0


def test_batch_processes_multiple_bonds(monkeypatch):
    mock_financial_modules(monkeypatch)

    records = [
        sample_bond(),
        sample_bond(coupon_rate="0.06"),
        sample_bond(yield_rate="0.045"),
    ]

    results = engine.price_bond_batch(records)

    assert len(results) == 3

    for result in results:
        assert result["dirty_price"] == D("103.75")
        assert result["estimated_demand"] > 0


def test_empty_batch_returns_empty_list():
    assert engine.price_bond_batch([]) == []


def test_batch_rejects_dictionary():
    with pytest.raises(TypeError):
        engine.price_bond_batch(sample_bond())


def test_batch_rejects_non_dictionary_record():
    with pytest.raises(TypeError):
        engine.price_bond_batch(["invalid"])


def test_batch_rejects_nested_array():
    with pytest.raises(ValueError):
        engine.price_bond_batch([
            [sample_bond()],
        ])


def test_missing_required_field():
    bond = sample_bond()
    del bond["yield_rate"]

    with pytest.raises(ValueError):
        engine.price_single_bond(bond)


def test_invalid_date():
    bond = sample_bond(issue_date="not-a-date")

    with pytest.raises(ValueError):
        engine.price_single_bond(bond)


def test_float_money_input_is_rejected():
    bond = sample_bond(coupon_rate=0.05)

    with pytest.raises(TypeError):
        engine.price_single_bond(bond)


def test_invalid_decimal_is_rejected():
    bond = sample_bond(yield_rate="NaN")

    with pytest.raises(ValueError):
        engine.price_single_bond(bond)


def test_decimal_serialization():
    data = {
        "price": D("101.123456"),
        "date": engine._parse_date(
            "2026-01-01",
            "date",
        ),
    }

    result = engine._serialize(data)

    assert result["price"] == "101.123456"
    assert result["date"] == "2026-01-01"


def test_json_input_loading(tmp_path):
    path = tmp_path / "input.json"

    records = [
        sample_bond(),
        sample_bond(coupon_rate="0.06"),
    ]

    path.write_text(
        json.dumps(records),
        encoding="utf-8",
    )

    loaded = engine.load_input_file(path)

    assert len(loaded) == 2
    assert loaded[0]["coupon_rate"] == "0.05"


def test_json_object_input_loading(tmp_path):
    path = tmp_path / "input.json"

    path.write_text(
        json.dumps({
            "bonds": [sample_bond()],
        }),
        encoding="utf-8",
    )

    loaded = engine.load_input_file(path)

    assert len(loaded) == 1


def test_invalid_json_structure(tmp_path):
    path = tmp_path / "input.json"
    path.write_text('{"invalid": []}', encoding="utf-8")

    with pytest.raises(ValueError):
        engine.load_input_file(path)


def test_csv_input_loading(tmp_path):
    path = tmp_path / "input.csv"

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "issue_date",
                "maturity_date",
                "settlement_date",
                "coupon_rate",
                "yield_rate",
                "end_of_month",
            ],
        )

        writer.writeheader()
        writer.writerow({
            "issue_date": "2024-01-01",
            "maturity_date": "2026-01-01",
            "settlement_date": "2024-06-01",
            "coupon_rate": "0.05",
            "yield_rate": "0.04",
            "end_of_month": "true",
        })

    loaded = engine.load_input_file(path)

    assert len(loaded) == 1
    assert loaded[0]["end_of_month"] is True


def test_json_output_saving(tmp_path):
    path = tmp_path / "output.json"

    results = [
        {
            "clean_price": D("101.25"),
            "dv01": D("0.0185"),
        }
    ]

    engine.save_output_file(results, path)

    loaded = json.loads(path.read_text(encoding="utf-8"))

    assert loaded[0]["clean_price"] == "101.25"
    assert loaded[0]["dv01"] == "0.0185"


def test_csv_output_saving(tmp_path):
    path = tmp_path / "output.csv"

    results = [
        {
            "clean_price": D("101.25"),
            "dv01": D("0.0185"),
        }
    ]

    engine.save_output_file(results, path)

    with path.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["clean_price"] == "101.25"
    assert rows[0]["dv01"] == "0.0185"


def test_empty_json_output(tmp_path):
    path = tmp_path / "empty.json"

    engine.save_output_file([], path)

    assert json.loads(path.read_text(encoding="utf-8")) == []


def test_empty_csv_output(tmp_path):
    path = tmp_path / "empty.csv"

    engine.save_output_file([], path)

    assert path.read_text(encoding="utf-8") == ""


def test_unsupported_input_extension(tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("data", encoding="utf-8")

    with pytest.raises(ValueError):
        engine.load_input_file(path)


def test_missing_input_file(tmp_path):
    path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        engine.load_input_file(path)


def test_unsupported_output_extension(tmp_path):
    path = tmp_path / "output.txt"

    with pytest.raises(ValueError):
        engine.save_output_file([], path)


def test_optional_holidays_are_parsed(monkeypatch):
    mock_financial_modules(monkeypatch)

    bond = sample_bond(
        holidays=["2024-12-25"],
    )

    result = engine.price_single_bond(bond)

    assert result["dirty_price"] == D("103.75")
