#!/usr/bin/env bash
# Cloud Agent boot: Postgres, schema, catalog restore, and DEBUG login accounts.
# Processes started here do not survive into the next Build.
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")/.."

sudo service postgresql start
ready=0
for _ in $(seq 1 30); do
  if sudo -u postgres pg_isready -q; then
    ready=1
    break
  fi
  sleep 1
done
if [[ "${ready}" -ne 1 ]]; then
  echo "PostgreSQL did not become ready" >&2
  exit 1
fi

if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='juzi'" | grep -q 1; then
  sudo -u postgres createuser -s juzi
fi
sudo -u postgres psql -c "ALTER USER juzi WITH PASSWORD 'juzi' SUPERUSER CREATEDB;"

for db in juzi_development juzi_test; do
  if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${db}'" | grep -q 1; then
    sudo -u postgres createdb -O juzi "${db}"
  fi
  sudo -u postgres psql -d "${db}" -c "CREATE EXTENSION IF NOT EXISTS vector;"
done

# Dashboard env (including JUZI_CATALOG_URL) is already in the process environment.
# Catalog CLI load_dotenv does not override ambient values.
if [[ ! -f .env ]]; then
  cat > .env <<'EOF'
DJANGO_SECRET_KEY=django-insecure-cloud-agent-dev-only
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=*
DATABASE_URL=postgres://juzi:juzi@localhost:5432/juzi_development
POSTGRES_TEST_DB=juzi_test
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
EOF
fi

uv run python manage.py migrate
uv run python -m api.catalog ensure
uv run python manage.py seed_users
