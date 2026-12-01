"""Load dotenv files for catalog CLI steps."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from api.catalog.errors import CatalogError
from api.catalog.paths import (
    CATALOG_URL_ENV,
    DEFAULT_DROPLET_ENV,
    DEFAULT_LOCAL_ENV,
)


def load_env_file(path: Path) -> None:
    if not path.is_file():
        raise CatalogError(f"{path} not found.")
    # Keep a non-empty ambient catalog URL if .env only has an empty placeholder.
    prior_catalog = os.environ.get(CATALOG_URL_ENV, "").strip()
    load_dotenv(path, override=True)
    if prior_catalog and not os.environ.get(CATALOG_URL_ENV, "").strip():
        os.environ[CATALOG_URL_ENV] = prior_catalog


def default_env_for_dump() -> Path:
    """Droplet dump defaults to /etc/juzi.env; fall back to the repo .env."""
    override = os.environ.get("ENV_FILE")
    if override:
        return Path(override)
    if DEFAULT_DROPLET_ENV.is_file():
        return DEFAULT_DROPLET_ENV
    return DEFAULT_LOCAL_ENV


def default_env_for_pull() -> Path:
    override = os.environ.get("ENV_FILE")
    if override:
        return Path(override)
    return DEFAULT_LOCAL_ENV
