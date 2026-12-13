.PHONY: install test simulate api docker
install:
	pip install -e ".[server,dev]"
test:
	pytest -q
simulate:
	python scripts/run_simulation.py
api:
	uvicorn palacio.api.app:create_app --factory --port 8000
docker:
	docker compose up --build
