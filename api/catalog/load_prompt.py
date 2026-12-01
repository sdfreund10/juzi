"""Interactive confirmation before catalog load."""

from __future__ import annotations

import os
import sys

from api.catalog.errors import CatalogError
from api.catalog.locality import database_host, require_local_database_url
from api.catalog.require_env import database_name

_STOPPED = "Stopped. No changes were made."


def confirm_or_stop(*, assume_yes: bool) -> None:
    if assume_yes or os.environ.get("JUZI_LOAD_CATALOG_YES", "").strip() == "1":
        return
    sys.stdout.write("Type yes to continue: ")
    sys.stdout.flush()
    answer = sys.stdin.readline()
    if answer.rstrip("\n") != "yes":
        raise CatalogError(_STOPPED)


def announce(url: str, *, assume_yes: bool) -> None:
    db_host = database_host(url)
    db_name = database_name(url)
    db_where = "a local socket" if db_host == "" else db_host
    sys.stdout.write(f"Target database: {db_name} on {db_where}\n")
    sys.stdout.write("This replaces the catalog and deletes local practice rows.\n")
    confirm_or_stop(assume_yes=assume_yes)
    require_local_database_url(url)
