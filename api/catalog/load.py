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
SETVAL_PREFIX = "DO $$\nBEGIN\n  PERFORM setval("

HEADER = (
    "BEGIN;\n"
    "SET LOCAL client_min_messages TO warning;\n"
    "TRUNCATE TABLE api_word CASCADE;\n"
    "DELETE FROM api_category WHERE owner_id IS NULL;\n"
    "CREATE TEMP TABLE catalog_category (\n"
    "  id integer NOT NULL,\n"
    "  name varchar(100) NOT NULL,\n"
    "  owner_id integer\n"
    ");\n"
    "CREATE TEMP TABLE catalog_word_category (\n"
    "  id integer NOT NULL,\n"
    "  word_id integer NOT NULL,\n"
    "  category_id integer NOT NULL\n"
    ");\n"
    "CREATE TEMP TABLE catalog_category_remap (\n"
    "  old_id integer PRIMARY KEY,\n"
    "  new_id integer NOT NULL\n"
    ");\n"
)

REMAP = (
    "DO $$\n"
    "DECLARE\n"
    "  staged record;\n"
    "  new_id integer;\n"
    "BEGIN\n"
    "  FOR staged IN\n"
    "    SELECT id, name, owner_id FROM catalog_category ORDER BY id\n"
    "  LOOP\n"
    "    INSERT INTO api_category (name, owner_id)\n"
    "    VALUES (staged.name, staged.owner_id)\n"
    "    RETURNING id INTO new_id;\n"
    "    INSERT INTO catalog_category_remap (old_id, new_id)\n"
    "    VALUES (staged.id, new_id);\n"
    "  END LOOP;\n"
    "END $$;\n"
    "INSERT INTO word_category (word_id, category_id)\n"
    "SELECT staged.word_id, remap.new_id\n"
    "FROM catalog_word_category AS staged\n"
    "JOIN catalog_category_remap AS remap ON remap.old_id = staged.category_id\n"
    "ORDER BY staged.id;\n"
)

SETVAL = (
    "DO $$\n"
    "BEGIN\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_word', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_word), 1), "
    "(SELECT MAX(id) FROM api_word) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_category', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_category), 1), "
    "(SELECT MAX(id) FROM api_category) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('api_wordembedding', 'id'), "
    "COALESCE((SELECT MAX(id) FROM api_wordembedding), 1), "
    "(SELECT MAX(id) FROM api_wordembedding) IS NOT NULL);\n"
    "  PERFORM setval("
    "pg_get_serial_sequence('word_category', 'id'), "
    "COALESCE((SELECT MAX(id) FROM word_category), 1), "
    "(SELECT MAX(id) FROM word_category) IS NOT NULL);\n"
    "END $$;\n"
)

FOOTER = "COMMIT;\n"


def _announce(url: str, *, assume_yes: bool) -> None:
    db_host = database_host(url)
    db_name = database_name(url)
    db_where = "a local socket" if db_host == "" else db_host
    sys.stdout.write(f"Target database: {db_name} on {db_where}\n")
    sys.stdout.write("This replaces the catalog and deletes local practice rows.\n")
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
    staged = body.replace("COPY api_category (", "COPY catalog_category (")
    staged = staged.replace("COPY word_category (", "COPY catalog_word_category (")
    setval_at = staged.find(SETVAL_PREFIX)
    if setval_at != -1:
        staged = staged[:setval_at]
    return (HEADER + staged + REMAP + SETVAL + FOOTER).encode()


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
    # Truncate words in this transaction so a failed copy leaves the database
    # unchanged. CASCADE clears embeddings, category links, and practice rows.
    # Unowned categories survive that truncate, so delete them before the copy
    # replaces the shared decks. Owned categories and users stay. Shared
    # category rows stage into temp tables and remap onto fresh ids so they
    # cannot collide with owned category primary keys.
    _apply_sql(url, _script_from_gzip(catalog_path))
