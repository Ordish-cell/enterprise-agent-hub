.PHONY: install seed dev test docker

install:
	cd backend && pip install -r requirements.txt

seed:
	cd backend && python scripts/seed_demo_data.py

dev:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	cd backend && pytest -q

docker:
	docker compose up --build
