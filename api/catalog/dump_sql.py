"""Write the shared catalog to a local gzip SQL file."""

from __future__ import annotations

import gzip
import tempfile
from pathlib import Path

import psycopg

from api.catalog.dump_copy import copy_table
from api.catalog.dump_queries import (
    CATEGORY_COLUMNS,
    CATEGORY_QUERY,
    EMBEDDING_COLUMNS,
    EMBEDDING_QUERY,
    LINK_COLUMNS,
    LINK_QUERY,
)
from api.catalog.dump_setval import SETVAL
from api.catalog.dump_word_sql import WORD_COLUMNS, WORD_QUERY
from api.catalog.errors import CatalogError
from api.catalog.require_env import require_database_url


def write_catalog_sql(database_url: str, out) -> None:
    """Write uncompressed catalog SQL (COPY + setval) to a binary file object."""
    out.write(b"-- juzi catalog dump. Shared words, embeddings, and unowned categories.\n")
    with psycopg.connect(
        database_url,
        options="-c client_encoding=UTF8 -c DateStyle=ISO,MDY",
    ) as conn:
        # One snapshot for every COPY so words/embeddings/links stay consistent.
        conn.read_only = True
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        with conn.transaction():
            with conn.cursor() as cursor:
                copy_table(cursor, out, "api_word", WORD_COLUMNS, WORD_QUERY)
                copy_table(cursor, out, "api_category", CATEGORY_COLUMNS, CATEGORY_QUERY)
                copy_table(
                    cursor,
                    out,
                    "api_wordembedding",
                    EMBEDDING_COLUMNS,
                    EMBEDDING_QUERY,
                )
                copy_table(cursor, out, "word_category", LINK_COLUMNS, LINK_QUERY)
    out.write(SETVAL.encode())


def _partial_gzip(directory: Path) -> Path:
    opened = tempfile.NamedTemporaryFile(
        prefix="catalog-",
        suffix=".sql.gz",
        dir=directory,
        delete=False,
    )
    partial = Path(opened.name)
    opened.close()
    return partial


def _gzip_catalog(partial: Path, url: str) -> None:
    with gzip.GzipFile(filename=str(partial), mode="wb", mtime=0) as gz:
        write_catalog_sql(url, gz)


def _resolve_output(output: Path) -> Path:
    destination = output.expanduser()
    if not destination.is_absolute():
        destination = Path.cwd() / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    return destination


def dump_catalog_sql(*, output: Path, database_url: str | None = None) -> Path:
    """Dump the catalog to ``output`` (gzip). Returns the path written."""
    url = database_url or require_database_url()
    destination = _resolve_output(output)
    # Write beside the destination, then replace, so a failed dump does not
    # leave a partial catalog.sql.gz.
    partial = _partial_gzip(destination.parent)
    try:
        _gzip_catalog(partial, url)
    except CatalogError:
        partial.unlink(missing_ok=True)
        raise
    except Exception as exc:
        partial.unlink(missing_ok=True)
        raise CatalogError(f"Could not dump the catalog: {exc}") from exc
    partial.replace(destination)
    return destination
