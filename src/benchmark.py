
import argparse
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.engine import load_input_file, price_bond_batch, price_single_bond


def _percentile(values: list[float], percentile: int) -> float:
    if not values:
        raise ValueError("Cannot calculate latency percentiles without measurements")
    return float(np.percentile(np.asarray(values, dtype=float), percentile))


def benchmark_bonds(
    records: list[dict[str, Any]],
    iterations: int = 3,
    warmup: int = 1,
) -> dict[str, Any]:
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")

    if iterations < 1:
        raise ValueError("iterations must be at least 1")

    if warmup < 0:
        raise ValueError("warmup cannot be negative")

    if any(not isinstance(record, dict) for record in records):
        raise TypeError("Every bond record must be a dictionary")

    # Warm-up runs are excluded from the measurements.
    for _ in range(warmup):
        price_bond_batch(records)

    batch_durations = []

    for _ in range(iterations):
        start = time.perf_counter()
        results = price_bond_batch(records)
        elapsed = time.perf_counter() - start
        batch_durations.append(elapsed)

        if len(results) != len(records):
            raise RuntimeError("Batch engine returned an unexpected result count")

    total_batch_time = sum(batch_durations)
    total_bonds = len(records) * iterations

    if total_batch_time <= 0:
        raise RuntimeError("Invalid benchmark duration")

    # Measure individual bond latency separately.
    individual_latencies = []

    for _ in range(iterations):
        for record in records:
            start = time.perf_counter()
            price_single_bond(record)
            elapsed_ms = (time.perf_counter() - start) * 1000
            individual_latencies.append(elapsed_ms)

    average_batch_time = statistics.mean(batch_durations)
    throughput = total_bonds / total_batch_time

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "benchmark": {
            "bond_count": len(records),
            "iterations": iterations,
            "warmup_runs": warmup,
            "total_bonds_processed": total_bonds,
            "average_batch_time_seconds": average_batch_time,
            "total_batch_time_seconds": total_batch_time,
            "bonds_per_second": throughput,
            "individual_latency_ms": {
                "p50": _percentile(individual_latencies, 50),
                "p95": _percentile(individual_latencies, 95),
                "p99": _percentile(individual_latencies, 99),
                "mean": statistics.mean(individual_latencies),
                "min": min(individual_latencies),
                "max": max(individual_latencies),
            },
        },
        "environment": {
            "python_version": sys.version,
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "processor": platform.processor() or "Not reported",
            "numpy_version": np.__version__,
        },
    }


def save_benchmark_report(
    report: dict[str, Any],
    output_path: str | Path,
) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark the Yubi bond pricing engine"
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Input bond file in CSV or JSON format",
    )
    parser.add_argument(
        "--output",
        default="benchmark_report.json",
        help="Output JSON report path",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=3,
        help="Number of measured benchmark iterations",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        help="Number of warm-up batch runs",
    )

    args = parser.parse_args()

    records = load_input_file(args.input)
    report = benchmark_bonds(
        records,
        iterations=args.iterations,
        warmup=args.warmup,
    )
    save_benchmark_report(report, args.output)

    metrics = report["benchmark"]

    print(f"Benchmark completed for {metrics['bond_count']} bonds.")
    print(f"Throughput: {metrics['bonds_per_second']:.2f} bonds/second")
    print(
        "Latency (ms): "
        f"p50={metrics['individual_latency_ms']['p50']:.4f}, "
        f"p95={metrics['individual_latency_ms']['p95']:.4f}, "
        f"p99={metrics['individual_latency_ms']['p99']:.4f}"
    )
    print(f"Report saved to: {args.output}")


if __name__ == "__main__":
    main()
