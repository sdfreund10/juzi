"""Unit checks for catalog connection locality helpers."""

from __future__ import annotations

import pytest

from api.catalog.errors import CatalogError
from api.catalog.locality import (
    database_host,
    effective_connection_targets,
    require_local_database_url,
)


def test_query_host_overrides_uri_hostname() -> None:
    url = "postgres://juzi:x@localhost:5432/juzi?host=db.example.com"
    assert effective_connection_targets(url) == ["db.example.com"]
    assert database_host(url) == "db.example.com"
    with pytest.raises(CatalogError, match="not local"):
        require_local_database_url(url)


def test_hostaddr_is_the_network_target() -> None:
    url = "postgres://juzi:x@localhost:5432/juzi?hostaddr=8.8.8.8"
    assert effective_connection_targets(url) == ["8.8.8.8"]
    with pytest.raises(CatalogError, match="not local"):
        require_local_database_url(url)


def test_local_socket_and_loopback_are_allowed() -> None:
    assert require_local_database_url("postgres:///juzi_development") == [""]
    assert require_local_database_url(
        "postgres://juzi:x@127.0.0.1:5432/juzi",
    ) == ["127.0.0.1"]
    assert require_local_database_url(
        "postgres://juzi:x@localhost:5432/juzi?host=/var/run/postgresql",
    ) == ["/var/run/postgresql"]


def test_service_name_is_undecidable() -> None:
    with pytest.raises(CatalogError, match="service name"):
        effective_connection_targets("postgres:///juzi?service=prod")


def test_pghost_env_used_when_url_omits_host() -> None:
    url = "postgres:///juzi"
    env = {"PGHOST": "db.example.com"}
    assert effective_connection_targets(url, environ=env) == ["db.example.com"]
    with pytest.raises(CatalogError, match="not local"):
        require_local_database_url(url, environ=env)
