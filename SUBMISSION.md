# Yubi Engineering Campus Challenge
## Problem 1: High-Precision Bond Pricing Engine

### Candidate Details

- **Candidate Name:** Sanskriti Mittal
- **Institution:** VIT Bhopal University
- **College Roll Number:** 23BAI10988
- **GitHub Repository:** https://github.com/Sanskriti199/high-precision-bond-engine-challenge1
- **Target Commit Hash:** 68b5d4f93484bed0b09a205a8e209c834c3c2796

### 1. Problem Definition

The objective is to build a bond pricing engine that accurately handles fixed-income cash flows, coupon schedules, day-count conventions, yield calculations and risk metrics. The engine must support batch processing, edge cases and reproducible execution.

### 2. Solution Approach

The solution is implemented in Python 3.11, with financial calculations performed using `decimal.Decimal` to avoid binary floating-point errors.

The implementation is divided into independent modules:

- `daycount.py`: Implements 30/360 US, 30/360 Eurobond, ACT/360, ACT/365F and ACT/ACT ISDA.
- `schedule.py`: Generates coupon schedules with configurable frequency, stubs, end-of-month handling, business-day adjustments and holidays.
- `pricing.py`: Calculates clean price, dirty price and accrued interest, and solves yield-to-maturity using Newton-Raphson with a Brent fallback.
- `risk.py`: Calculates Macaulay duration, modified duration, convexity and DV01.
- `elasticity.py`: Estimates demand and price elasticity using a configurable log-linear model with yield-spread sensitivity.
- `engine.py`: Provides single-bond and batch pricing, along with CSV and JSON input/output.
- `benchmark.py`: Measures throughput, execution time and individual-bond latency percentiles.

### 3. User Interface Design

The application exposes a command-line interface. Users provide a CSV or JSON input file and specify an output path. The engine processes the records and writes structured pricing and analytics results.

This interface supports repeatable execution and integration into automated workflows.

### 4. System Architecture and Technical Approach

The architecture follows a modular processing flow:

Input CSV/JSON → Input Validation → Coupon Schedule → Day-Count Calculation → Bond Pricing → Risk and Demand Analytics → Output Serialization.

Financial calculations use Decimal arithmetic for numerical precision. Coupon schedules and cash flows are generated using configurable bond conventions. Yield-to-maturity is solved using Newton-Raphson with a Brent fallback.

The benchmark module independently measures the performance of the batch engine.

### 5. Invariants, Concurrency and Edge Conditions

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

The current implementation processes batches through its Python execution pipeline. Parallel batch execution is a potential future optimization and is not claimed as an implemented concurrency feature.

### 6. Empirical Benchmarks and Performance Metrics

The engine was benchmarked locally on Windows using Python 3.11.4 and NumPy 2.2.6.

**Test configuration:**
- Bonds per batch: 2
- Measured iterations: 3
- Warm-up runs: 1
- Total measured bonds: 6

**Observed results:**
- Throughput: 940.73 bonds/second
- Average batch execution time: 2.126 ms
- p50 individual latency: 1.1953 ms
- p95 individual latency: 1.5138 ms
- p99 individual latency: 1.5576 ms

The test suite completed with **153 passing tests in 6.30 seconds**.

These are preliminary measurements on a small sample dataset, not a large-scale capacity benchmark. Detailed environment information is available in `benchmark_report.json`.

### 7. Trade-off Analysis and Scalability Limits

Decimal arithmetic is prioritized over floating-point vectorization because financial precision is essential. NumPy is used for batch data handling and benchmark statistics, while core valuation remains Decimal-based.

The main scaling bottlenecks are repeated coupon schedule generation, repeated numerical yield solving and per-bond Python execution. Potential improvements include caching reusable schedules, profiling numerical routines, parallel batch execution and optimized cash-flow processing.

The current implementation uses contractual accrual dates for discounting and adjusted payment dates for payment eligibility. It does not separately model the additional time value caused by delayed weekend or holiday payments.

### 8. AI Assistance Audit Log

*AI tools utilized:*

ChatGPT (OpenAI): Used for coding guidance, implementation support, debugging, reviewing test cases and documentation.

Visual Studio Code: Used as the development environment.

Python, pytest and Hypothesis: Used for implementation, automated testing and property-based validation.

Development and Validation: The bond pricing engine was developed as a modular Python application covering day-count conventions, coupon schedules, pricing, yield calculations, risk metrics, demand elasticity and batch processing. Implementation decisions and financial calculations were checked through execution and automated testing.

Example of an Incorrect Logic and Its Correction:

During development, a suggested pricing approach used adjusted payment dates for discounting cash flows instead of contractual cash-flow dates. This resulted in discrepancies in bond valuation around weekends and holidays.

The issue was identified while checking par-bond valuation and price-yield consistency. The calculation was corrected to use contractual dates for discounting, while adjusted payment dates were retained for payment eligibility.

The final implementation was validated using unit tests and property-based tests, with 153 tests passing.

AI suggestions were used as development assistance and were not accepted without technical verification.
