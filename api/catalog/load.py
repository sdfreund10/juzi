"""Load a local catalog gzip into a migrated local database."""

from __future__ import annotations

import gzip
import os
import subprocess
import sys
from pathlib import Path

from api.catalog.config import (
    CatalogError,
    database_name,
    require_command,
    require_database_url,
)
from api.catalog.locality import database_host, require_local_database_url

_STOPPED = "Stopped. No changes were made."
_OWNED = (
    "refusing to load; owned categories already exist. "
    "Load targets an empty shared catalog (no learner decks)."
)

# Lock categories, recheck ownership, then truncate + COPY in one transaction.
HEADER = (
    "BEGIN;\n"
    "SET LOCAL client_min_messages TO warning;\n"
    "LOCK TABLE api_category IN ACCESS EXCLUSIVE MODE;\n"
    "LOCK TABLE api_word IN ACCESS EXCLUSIVE MODE;\n"
    "DO $$\n"
    "BEGIN\n"
    "  IF EXISTS (SELECT 1 FROM api_category WHERE owner_id IS NOT NULL) THEN\n"
    f"    RAISE EXCEPTION '%', '{_OWNED}';\n"
    "  END IF;\n"
    "END $$;\n"
    "TRUNCATE TABLE api_word CASCADE;\n"
    "TRUNCATE TABLE api_category CASCADE;\n"
)
FOOTER = "COMMIT;\n"


def _announce(url: str, *, assume_yes: bool) -> None:
    db_host = database_host(url)
    db_name = database_name(url)
    db_where = "a local socket" if db_host == "" else db_host
    sys.stdout.write(f"Target database: {db_name} on {db_where}\n")
    sys.stdout.write(
        "This replaces the shared catalog. Refuses if owned categories exist.\n",
    )
    if not (assume_yes or os.environ.get("JUZI_LOAD_CATALOG_YES", "").strip() == "1"):
        sys.stdout.write("Type yes to continue: ")
        sys.stdout.flush()
        answer = sys.stdin.readline()
        if answer.rstrip("\n") != "yes":
            raise CatalogError(_STOPPED)
    require_local_database_url(url)


def _script_from_gzip(path: Path) -> bytes:
    try:
        body = gzip.decompress(path.read_bytes()).decode()
    except OSError as exc:
        raise CatalogError(f"Could not read {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise CatalogError(f"Could not read {path}: {exc}") from exc
    return (HEADER + body + FOOTER).encode()


def _apply_sql(url: str, script: bytes) -> None:
    env = os.environ.copy()
    env["PGCLIENTENCODING"] = "UTF8"
    env["PGDATESTYLE"] = "ISO,MDY"
    completed = subprocess.run(
        ["psql", url, "-v", "ON_ERROR_STOP=1", "-q", "-X", "-P", "pager=off", "-f", "-"],
        input=script,
        env=env,
        check=False,
        capture_output=True,
    )
    if completed.returncode == 0:
        return
    detail = completed.stderr or completed.stdout or b""
    text = detail.decode(errors="replace").strip()
    message = f"Catalog load failed. {text}" if text else "Catalog load failed."
    raise CatalogError(message)


def load_catalog(
    path: Path,
    *,
    database_url: str | None = None,
    assume_yes: bool = False,
) -> None:
    """Replace the shared catalog from ``path``. Refuses non-local hosts."""
    require_command("psql")
    catalog_path = path.expanduser()
    if not catalog_path.is_file():
        raise CatalogError(f"{catalog_path} not found.")

    url = database_url or require_database_url()
    _announce(url, assume_yes=assume_yes)
    # Truncate shared tables, then apply the dump COPY + setval as-is.
    # Ownership is rechecked inside the restore transaction under table locks.
    _apply_sql(url, _script_from_gzip(catalog_path))
