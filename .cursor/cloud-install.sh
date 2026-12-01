#!/usr/bin/env bash
# Cloud Agent Build: system packages, Python/Node deps, SPA.
# Idempotent. Do not start long-running processes; disk state is what persists.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

sudo apt-get update
sudo apt-get install -y curl ca-certificates gnupg postgresql postgresql-contrib

pg_major="$(pg_lsclusters --no-header | awk 'NR==1 { print $1 }')"
if [[ -z "${pg_major}" ]]; then
  echo "PostgreSQL did not create a cluster" >&2
  exit 1
fi
sudo apt-get install -y "postgresql-${pg_major}-pgvector"

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
fi

# Match frontend/package.json engines.node (full semver floor, e.g. >=26.13.1).
node_floor="$(sed -n 's/^[[:space:]]*"node": ">=\([0-9][0-9.]*\)".*/\1/p' frontend/package.json | head -n1)"
if [[ -z "${node_floor}" ]]; then
  node_floor="26.13.1"
fi
install_node=0
if ! command -v node >/dev/null 2>&1; then
  install_node=1
else
  node_version="$(node -p 'process.versions.node')"
  # sort -V: if the lowest of {current, floor} is not the floor, current is below it.
  if [[ "$(printf '%s\n%s\n' "${node_version}" "${node_floor}" | sort -V | head -n1)" != "${node_floor}" ]]; then
    install_node=1
  fi
fi
if [[ "${install_node}" -eq 1 ]]; then
  curl -fsSL https://deb.nodesource.com/setup_26.x | sudo -E bash -
  sudo apt-get install -y nodejs
fi

uv sync --locked --group dev
npm --prefix frontend ci
npm --prefix frontend run build

# Apt starts Postgres. Stop it so the Build snapshot is a clean data directory.
sudo service postgresql stop
