
# Yubi Engineering Campus Challenge
## Problem 1: High-Precision Bond Pricing Engine

### 1. Problem Definition

The objective is to build a bond pricing engine that accurately handles fixed-income cash flows, coupon schedules, day-count conventions, yield calculations and risk metrics. The engine must support batch processing, edge cases and reproducible execution.

### 2. Solution Approach

The solution is implemented in Python 3.11 with financial calculations performed using `decimal.Decimal` to avoid binary floating-point errors.

The implementation is divided into independent modules:

- `daycount.py`: Implements 30/360 US, 30/360 Eurobond, ACT/360, ACT/365F and ACT/ACT ISDA.
- `schedule.py`: Generates coupon schedules with configurable frequency, stubs, end-of-month handling, business-day adjustments and holidays.
- `pricing.py`: Calculates clean price, dirty price and accrued interest, and solves yield-to-maturity using Newton-Raphson with a Brent fallback.
- `risk.py`: Calculates Macaulay duration, modified duration, convexity and DV01.
- `elasticity.py`: Estimates demand and price elasticity using a configurable log-linear model with yield-spread sensitivity.
- `engine.py`: Provides single-bond and batch pricing, along with CSV and JSON input/output.
- `benchmark.py`: Measures throughput, execution time and individual-bond latency percentiles.

### 3. User Interface

The application exposes a command-line interface. Users provide a CSV or JSON input file and specify an output path. The engine processes the records and writes structured pricing and analytics results.

This interface supports repeatable execution and integration into automated workflows.

### 4. System Architecture

The architecture follows a modular processing flow:

Input CSV/JSON → Input Validation → Coupon Schedule → Day-Count Calculation → Bond Pricing → Risk and Demand Analytics → Output Serialization.

The benchmark module independently measures the performance of the batch engine.

### 5. Invariants and Edge Cases

The implementation is tested against important financial and numerical properties:

- Price and yield round-trip consistency.
- Par bond valuation when coupon rate equals yield.
- Closed-form zero-coupon valuation.
- Bond price decreases as yield increases.
- Clean price plus accrued interest equals dirty price.
- Leap years and February 29.
- End-of-month schedule generation.
- Negative yields and coupon-date settlement.
- Short and long stub periods.
- Very short and long maturities.

Unit tests and Hypothesis property-based tests are used to validate behavior across generated inputs.

### 6. Benchmarks

The benchmark module reports:

- Bonds processed per second.
- Average and total batch execution time.
- p50, p95 and p99 individual-bond latency.
- Runtime environment details.

Measured values are provided in the generated `benchmark_report.json`, rather than assumed in advance.

### 7. Trade-offs and 10x Scaling Bottlenecks

Decimal arithmetic is prioritized over floating-point vectorization because financial precision is essential. NumPy is used for batch data handling and benchmark statistics, while core valuation remains Decimal-based.

The main scaling bottlenecks are repeated coupon schedule generation, repeated numerical yield solving and per-bond Python execution. Potential improvements include caching reusable schedules, profiling numerical routines, parallel batch execution and optimized cash-flow processing.

The current implementation uses contractual accrual dates for discounting and adjusted payment dates for payment eligibility. It does not separately model the additional time value caused by delayed weekend or holiday payments.


### 8. Benchmarks

The engine was benchmarked locally on Windows using Python 3.11.4 and NumPy 2.2.6.

Test configuration:
- Bonds per batch: 2
- Measured iterations: 3
- Warm-up runs: 1
- Total measured bonds: 6

Observed results:
- Throughput: 940.73 bonds/second
- Average batch execution time: 2.126 ms
- p50 individual latency: 1.1953 ms
- p95 individual latency: 1.5138 ms
- p99 individual latency: 1.5576 ms

These are preliminary measurements on a small sample dataset, not a large-scale capacity benchmark. Detailed environment information is available in benchmark_report.json.
