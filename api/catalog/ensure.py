"""Ensure the local DB has the shared catalog (cloud boot / empty DB)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg

from api.catalog.config import CATALOG_URL_ENV, DEFAULT_CATALOG_FILE, require_database_url
from api.catalog.download import download_catalog
from api.catalog.load import load_catalog


def _embedding_count(database_url: str) -> int:
    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM api_wordembedding")
                row = cursor.fetchone()
    except psycopg.Error:
        return 0
    if row is None:
        return 0
    return int(row[0])


def ensure_catalog(*, output: Path | None = None) -> str:
    """Download+load when embeddings are missing and ``JUZI_CATALOG_URL`` is set.

    Skips when embeddings already exist or the catalog URL is unset. Reuses an
    on-disk gzip when present. Always loads with ``assume_yes`` (cloud/boot).
    """
    database_url = require_database_url()
    count = _embedding_count(database_url)
    if count > 0:
        return f"Catalog embeddings already present ({count}); skipping restore."

    catalog_url = os.environ.get(CATALOG_URL_ENV, "").strip()
    if not catalog_url:
        return f"{CATALOG_URL_ENV} unset; skipping catalog restore."

    if output is None:
        override = os.environ.get("JUZI_CATALOG_FILE", "").strip()
        destination = Path(override) if override else DEFAULT_CATALOG_FILE
    else:
        destination = output

    if not destination.is_file() or destination.stat().st_size == 0:
        download_catalog(destination)
        sys.stdout.write(f"Downloaded {destination}\n")
    load_catalog(destination, assume_yes=True)
    return "Catalog loaded."
