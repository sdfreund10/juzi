.PHONY: makemigrations migrate showmigrations seed-hsk seed-users embed-words \
	dump-catalog-sql download-catalog load-catalog pull-catalog lint

makemigrations:
	uv run python manage.py makemigrations

migrate:
	uv run python manage.py migrate

showmigrations:
	uv run python manage.py showmigrations

seed-hsk:
	uv run python manage.py seed_hsk

embed-words:
	uv run python manage.py embed_words

dump-catalog-sql:
	uv run python -m api.catalog dump-sql

download-catalog:
	uv run python -m api.catalog download

# Load a local catalog.sql.gz. Asks for an explicit yes. Refuses non-local hosts.
load-catalog:
	uv run python -m api.catalog load

# Download then load. Same as bash deploy/load_catalog.sh.
pull-catalog:
	uv run python -m api.catalog pull

seed-users:
	uv run python manage.py seed_users

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run flake8 . --select=WPS,JUZ
	npm --prefix frontend run lint
