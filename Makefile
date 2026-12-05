
.PHONY: install run test benchmark clean

install:
	python -m pip install -r requirements.txt

run:
	python -m src.engine --input sample_bonds.json --output results.json

test:
	python -m pytest -v

benchmark:
	python -m src.benchmark --input sample_bonds.json --output benchmark_report.json --iterations 3 --warmup 1

clean:
	python -c "from pathlib import Path; [Path(f).unlink(missing_ok=True) for f in ['results.json', 'benchmark_report.json']]"
