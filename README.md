
# Yubi Bond Pricing Engine

A Python-based bond pricing and analytics engine developed for the Yubi Engineering Campus Challenge — Problem 1: High-Precision Bond Pricing Engine.

The system supports fixed-income cash-flow scheduling, multiple day-count conventions, bond valuation, yield calculation, risk measurement, demand elasticity estimation, batch processing and performance benchmarking.

## Features

- Day-count conventions:
  - 30/360 US
  - 30/360 Eurobond
  - ACT/360
  - ACT/365F
  - ACT/ACT ISDA
- Coupon schedule generation:
  - Annual, semiannual and quarterly frequencies
  - Short and long stub periods
  - End-of-month handling
  - Following and Modified Following business-day adjustments
  - Configurable holiday calendars
- Bond pricing:
  - Clean price
  - Dirty price
  - Accrued interest
  - Yield-to-maturity calculation
  - Newton-Raphson with Brent fallback
- Risk analytics:
  - Macaulay duration
  - Modified duration
  - Convexity
  - DV01
- Demand analytics:
  - Log-linear demand estimation
  - Price elasticity
  - Yield-spread sensitivity
- Batch processing through a command-line interface
- JSON and CSV input/output
- Benchmarking with throughput and latency percentiles

## Project Structure

```text
yubi-challenge-1/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── Makefile
├── requirements.txt
├── sample_bonds.json
├── src/
│   ├── __init__.py
│   ├── daycount.py
│   ├── schedule.py
│   ├── pricing.py
│   ├── risk.py
│   ├── elasticity.py
│   ├── engine.py
│   └── benchmark.py
└── tests/
    ├── test_daycount.py
    ├── test_schedule.py
    ├── test_pricing.py
    ├── test_risk.py
    ├── test_elasticity.py
    ├── test_engine.py
    └── test_benchmark.py
```

## Technology Stack

- Python 3.11
- Decimal for financial calculations
- NumPy for batch data handling and benchmark statistics
- SciPy for numerical root-finding fallback
- pytest for unit and integration testing
- Hypothesis for property-based testing
- Docker for reproducible execution

## Installation

Clone the repository and enter its root directory.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Engine

The sample input file is `sample_bonds.json`.

Run the pricing engine:

```bash
python -m src.engine --input sample_bonds.json --output results.json
```

The engine processes the supplied bonds and writes the results to the specified output file.

CSV input and output are also supported:

```bash
python -m src.engine --input sample_bonds.csv --output results.csv
```

Use the same field names and data types as the supplied sample input when preparing additional records.

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

Run an individual module's tests:

```bash
python -m pytest tests/test_pricing.py -v
```

The test suite covers calculation correctness, validation, edge cases and property-based invariants.

## Benchmarking

Run the benchmark:

```bash
python -m src.benchmark --input sample_bonds.json --output benchmark_report.json --iterations 3 --warmup 1
```

The report includes:

- Bonds processed per second
- Average and total batch execution time
- Individual bond latency: p50, p95 and p99
- Python, platform and NumPy environment information

Benchmark results depend on the execution environment and should be reported with the generated environment details.

## Docker Execution

Build and run the complete sample workflow:

```bash
docker build -t yubi-bond-engine .
docker run --rm -v "${PWD}:/app" -w /app yubi-bond-engine
```

Alternatively, use:

```bash
make run
```

The container uses Python 3.11 and the pinned dependencies in `requirements.txt`.

## Financial Precision and Design Decisions

All financial inputs and calculations use Python's `decimal.Decimal` rather than binary floating-point arithmetic.

NumPy is used for batch data handling and benchmark statistics. Core financial calculations remain Decimal-based to preserve numerical precision.

The demand model is configurable and analytical. Its parameters are assumptions, not estimates calibrated from historical market data.

For pricing, contractual accrual dates are used for discounting, while adjusted payment dates determine cash-flow payment eligibility. The additional time value from delayed weekend or holiday payments is not separately modeled.

## Limitations and Future Improvements

- Calibrate demand elasticity using historical market observations.
- Add market-specific business calendars and conventions.
- Improve large-batch throughput through profiling and optimized cash-flow processing.
- Add support for additional bond types and compounding conventions.
- Extend benchmark testing to larger datasets and concurrent workloads.

