"""Resolve effective libpq hosts for catalog load safety checks."""

from __future__ import annotations

import os
from collections.abc import Mapping
from urllib.parse import parse_qs, urlparse

from api.catalog.errors import CatalogError
from api.catalog.locality_env import choose_targets, pghost_list, pghostaddr_list
from api.catalog.locality_parse import (
    hostaddrs_from_url,
    hosts_from_url,
    query_last,
    url_names_endpoint,
)

_LOCAL_HOSTS = frozenset(("", "localhost", "127.0.0.1", "::1"))


def effective_connection_targets(
    url: str,
    environ: Mapping[str, str] | None = None,
) -> list[str]:
    """Return the host/hostaddr values libpq would use for ``url``.

    Raises CatalogError when locality cannot be established (for example a
    ``service`` name whose host lives outside the URL).
    """
    parsed = urlparse(url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    if query_last(query, "service") is not None:
        raise CatalogError(
            "refusing to load; DATABASE_URL uses a service name whose host cannot be checked.",
        )

    if environ is None:
        env: Mapping[str, str] = os.environ
    else:
        env = environ
    if url_names_endpoint(parsed, query):
        hosts = hosts_from_url(parsed, query)
        hostaddrs = hostaddrs_from_url(query)
    else:
        hosts = pghost_list(env)
        hostaddrs = pghostaddr_list(env)
    return choose_targets(hosts, hostaddrs)


def database_host(url: str, environ: Mapping[str, str] | None = None) -> str:
    """Best single label for messages: first effective connection target."""
    return effective_connection_targets(url, environ=environ)[0]


def host_is_local(host: str) -> bool:
    normalized = host.lower().strip()
    if normalized in _LOCAL_HOSTS:
        return True
    # Unix-domain socket directory.
    return normalized.startswith("/")


def require_local_database_url(
    url: str,
    environ: Mapping[str, str] | None = None,
) -> list[str]:
    """Refuse non-local or undecidable libpq targets. Returns targets checked."""
    targets = effective_connection_targets(url, environ=environ)
    for target in targets:
        if host_is_local(target):
            continue
        label = target if target else "a local socket"
        raise CatalogError(
            f"refusing to load; DATABASE_URL host '{label}' is not local.",
        )
    return targets
