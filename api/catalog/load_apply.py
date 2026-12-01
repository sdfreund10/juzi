"""Build and apply the catalog load SQL script via psql."""

from __future__ import annotations

import gzip
import os
import subprocess
from pathlib import Path

from api.catalog.errors import CatalogError
from api.catalog.load_sql import FOOTER, HEADER, REMAP, SETVAL, SETVAL_PREFIX


def stage_dump_body(body: str) -> str:
    """Point category COPY at temp tables and drop the dump's setval block."""
    staged = body.replace("COPY api_category (", "COPY catalog_category (")
    staged = staged.replace("COPY word_category (", "COPY catalog_word_category (")
    setval_at = staged.find(SETVAL_PREFIX)
    if setval_at != -1:
        staged = staged[:setval_at]
    return staged


def read_gzip(path: Path) -> bytes:
    try:
        body = gzip.decompress(path.read_bytes()).decode()
    except OSError as exc:
        raise CatalogError(f"Could not read {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise CatalogError(f"Could not read {path}: {exc}") from exc
    return (HEADER + stage_dump_body(body) + REMAP + SETVAL + FOOTER).encode()


def psql_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PGCLIENTENCODING"] = "UTF8"
    env["PGDATESTYLE"] = "ISO,MDY"
    return env


def psql_failure(completed: subprocess.CompletedProcess[bytes]) -> str:
    detail = completed.stderr or completed.stdout or b""
    text = detail.decode(errors="replace").strip()
    if not text:
        return "Catalog load failed."
    return f"Catalog load failed. {text}"


def apply_sql(url: str, script: bytes) -> None:
    completed = subprocess.run(
        ["psql", url, "-v", "ON_ERROR_STOP=1", "-q", "-X", "-P", "pager=off", "-f", "-"],
        input=script,
        env=psql_env(),
        check=False,
        capture_output=True,
    )
    if completed.returncode != 0:
        raise CatalogError(psql_failure(completed))
