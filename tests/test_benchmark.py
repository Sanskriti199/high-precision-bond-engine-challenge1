
import json

import pytest

import src.benchmark as benchmark


@pytest.fixture
def sample_records():
    return [
        {"bond_id": "BOND001"},
        {"bond_id": "BOND002"},
    ]


def test_benchmark_returns_expected_sections(monkeypatch, sample_records):
    monkeypatch.setattr(
        benchmark,
        "price_bond_batch",
        lambda records: [{"result": True} for _ in records],
    )
    monkeypatch.setattr(
        benchmark,
        "price_single_bond",
        lambda record: {"result": True},
    )

    report = benchmark.benchmark_bonds(
        sample_records,
        iterations=2,
        warmup=0,
    )

    assert "benchmark" in report
    assert "environment" in report
    assert "timestamp_utc" in report


def test_benchmark_counts_processed_bonds(monkeypatch, sample_records):
    monkeypatch.setattr(
        benchmark,
        "price_bond_batch",
        lambda records: [{} for _ in records],
    )
    monkeypatch.setattr(
        benchmark,
        "price_single_bond",
        lambda record: {},
    )

    report = benchmark.benchmark_bonds(
        sample_records,
        iterations=3,
        warmup=0,
    )

    metrics = report["benchmark"]
    assert metrics["bond_count"] == 2
    assert metrics["iterations"] == 3
    assert metrics["total_bonds_processed"] == 6


def test_benchmark_contains_latency_percentiles(
    monkeypatch, sample_records
):
    monkeypatch.setattr(
        benchmark,
        "price_bond_batch",
        lambda records: [{} for _ in records],
    )
    monkeypatch.setattr(
        benchmark,
        "price_single_bond",
        lambda record: {},
    )

    report = benchmark.benchmark_bonds(
        sample_records,
        iterations=2,
        warmup=0,
    )

    latency = report["benchmark"]["individual_latency_ms"]

    assert latency["p50"] >= 0
    assert latency["p95"] >= 0
    assert latency["p99"] >= 0
    assert latency["mean"] >= 0


def test_benchmark_contains_environment_details(
    monkeypatch, sample_records
):
    monkeypatch.setattr(
        benchmark,
        "price_bond_batch",
        lambda records: [{} for _ in records],
    )
    monkeypatch.setattr(
        benchmark,
        "price_single_bond",
        lambda record: {},
    )

    report = benchmark.benchmark_bonds(
        sample_records,
        iterations=1,
        warmup=0,
    )

    environment = report["environment"]

    assert environment["python_version"]
    assert environment["platform"]
    assert environment["numpy_version"]


def test_empty_records_rejected():
    with pytest.raises(ValueError):
        benchmark.benchmark_bonds([])


def test_invalid_iterations_rejected(sample_records):
    with pytest.raises(ValueError):
        benchmark.benchmark_bonds(sample_records, iterations=0)


def test_negative_warmup_rejected(sample_records):
    with pytest.raises(ValueError):
        benchmark.benchmark_bonds(sample_records, warmup=-1)


def test_invalid_record_type_rejected():
    with pytest.raises(TypeError):
        benchmark.benchmark_bonds([{"bond": 1}, "invalid"])


def test_unexpected_batch_result_count_rejected(
    monkeypatch, sample_records
):
    monkeypatch.setattr(
        benchmark,
        "price_bond_batch",
        lambda records: [],
    )

    with pytest.raises(RuntimeError):
        benchmark.benchmark_bonds(
            sample_records,
            iterations=1,
            warmup=0,
        )


def test_save_benchmark_report(tmp_path):
    report = {"benchmark": {"bond_count": 2}}
    output = tmp_path / "reports" / "benchmark.json"

    benchmark.save_benchmark_report(report, output)

    assert output.exists()

    with output.open(encoding="utf-8") as file:
        saved = json.load(file)

    assert saved == report
