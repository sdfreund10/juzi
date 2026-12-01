"""Require catalog-related environment values and tools."""

from __future__ import annotations

import os
import shutil
from urllib.parse import unquote, urlparse

from api.catalog.errors import CatalogError
from api.catalog.paths import CATALOG_URL_ENV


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
    parsed = urlparse(url)
    path = parsed.path.lstrip("/")
    return unquote(path) if path else ""
