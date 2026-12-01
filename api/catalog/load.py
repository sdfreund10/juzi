"""Load a local catalog gzip into a migrated local database."""

from __future__ import annotations

from pathlib import Path

from api.catalog.errors import CatalogError
from api.catalog.load_apply import apply_sql, read_gzip
from api.catalog.load_prompt import announce
from api.catalog.require_env import require_command, require_database_url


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
    announce(url, assume_yes=assume_yes)
    # Truncate words in this transaction so a failed copy leaves the database
    # unchanged. CASCADE clears embeddings, category links, and practice rows.
    # Unowned categories survive that truncate, so delete them before the copy
    # replaces the shared decks. Owned categories and users stay. Shared
    # category rows stage into temp tables and remap onto fresh ids so they
    # cannot collide with owned category primary keys.
    apply_sql(url, read_gzip(catalog_path))
