.PHONY: install test cycle api docker

install:
	pip install -e ".[dev]"

test:
	pytest -q

cycle:
	python scripts/run_simulation_cycle.py BTCUSDT

api:
	uvicorn api.main:get_app --factory --reload --port 8000

docker:
	docker compose up --build
