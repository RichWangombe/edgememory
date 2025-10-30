SHELL := /bin/bash

up:
	docker compose up --build -d

down:
	docker compose down -v

logs:
	docker compose logs -f app

seed:
	docker compose exec app python -m edge_memory.scripts.seed

test:
	docker compose exec app pytest -q
