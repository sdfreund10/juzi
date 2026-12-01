"""Locality checks for inherited PG* env and empty hostaddr."""

from __future__ import annotations

import pytest

from api.catalog.config import CatalogError
from api.catalog.locality import (
    effective_connection_targets,
    require_local_database_url,
)


def test_pghostaddr_inherited_when_url_has_hostname() -> None:
    url = "postgres://juzi:x@localhost:5432/juzi"
    env = {"PGHOSTADDR": "8.8.8.8"}
    assert effective_connection_targets(url, environ=env) == ["8.8.8.8"]
    with pytest.raises(CatalogError, match="not local"):
        require_local_database_url(url, environ=env)


def test_pgservice_env_refused_when_url_omits_host() -> None:
    url = "postgres:///juzi"
    env = {"PGSERVICE": "cloud-prod"}
    with pytest.raises(CatalogError, match="service name"):
        effective_connection_targets(url, environ=env)


def test_empty_hostaddr_uses_hostname_for_locality() -> None:
    url = "postgres://juzi:x@db.example.com:5432/juzi?hostaddr="
    assert effective_connection_targets(url) == ["db.example.com"]
    with pytest.raises(CatalogError, match="not local"):
        require_local_database_url(url)


def test_empty_hostaddr_without_host_is_refused() -> None:
    url = "postgres:///juzi?hostaddr="
    with pytest.raises(CatalogError, match="empty hostaddr"):
        effective_connection_targets(url)
