"""Filesystem defaults for catalog dump and load."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOCAL_ENV = ROOT / ".env"
DEFAULT_DROPLET_ENV = Path("/etc/juzi.env")
DEFAULT_CATALOG_FILE = Path("catalog.sql.gz")
CATALOG_URL_ENV = "JUZI_CATALOG_URL"
