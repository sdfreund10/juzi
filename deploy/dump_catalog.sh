#!/usr/bin/env bash
# Dump the shared catalog gzip on the droplet after embeddings change.
# Upload the file to DigitalOcean Spaces as a public object (control panel),
# then set JUZI_CATALOG_URL to that HTTPS URL for download/pull/cloud boot.
# Not an app startup hook and not a full database backup.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
export ENV_FILE="${ENV_FILE:-/etc/juzi.env}"
exec uv run python -m api.catalog dump-sql "$@"
