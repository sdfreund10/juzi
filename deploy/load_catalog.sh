#!/usr/bin/env bash
# Download the public catalog dump and load it into a migrated local database.
# Does not create schema. Run make migrate first. Requires JUZI_CATALOG_URL.
# Not an app startup hook. Asks for an explicit yes unless --yes is passed
# (or JUZI_LOAD_CATALOG_YES=1).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
export ENV_FILE="${ENV_FILE:-${root}/.env}"
exec uv run python -m api.catalog pull "$@"
