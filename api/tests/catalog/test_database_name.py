"""Effective database name for load confirmation messages."""

from __future__ import annotations

from api.catalog.config import database_name


def test_dbname_query_overrides_uri_path() -> None:
    url = "postgres://localhost/juzi_development?dbname=other_database"
    assert database_name(url) == "other_database"


def test_path_used_when_dbname_omitted() -> None:
    assert database_name("postgres://localhost/juzi_development") == "juzi_development"
