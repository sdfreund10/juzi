"""Shared catalog error type, path defaults, and required env/tools."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse


class CatalogError(Exception):
    """User-facing failure for a catalog step."""


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOCAL_ENV = ROOT / ".env"
DEFAULT_DROPLET_ENV = Path("/etc/juzi.env")
DEFAULT_CATALOG_FILE = Path("catalog.sql.gz")
CATALOG_URL_ENV = "JUZI_CATALOG_URL"


def require_database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise CatalogError("DATABASE_URL is not set.")
    return url


def require_catalog_url() -> str:
    """Public DigitalOcean Spaces HTTPS URL for the catalog gzip."""
    url = os.environ.get(CATALOG_URL_ENV, "").strip()
    if not url:
        raise CatalogError(f"{CATALOG_URL_ENV} is not set.")
    return url


def require_command(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise CatalogError(f"{name} is required.")
    return path


def database_name(url: str) -> str:
    """Effective libpq database name (``dbname`` query overrides the URI path)."""
    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    entries = query.get("dbname")
    if entries:
        return unquote(entries[-1])
    path = parsed.path.lstrip("/")
    return unquote(path) if path else ""
