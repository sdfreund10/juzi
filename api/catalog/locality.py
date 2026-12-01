"""Resolve effective libpq hosts for catalog load safety checks."""

from __future__ import annotations

import os
from collections.abc import Mapping
from urllib.parse import parse_qs, unquote, urlparse

from api.catalog.config import CatalogError

_LOCAL_HOSTS = frozenset(("", "localhost", "127.0.0.1", "::1"))
_SERVICE = "refusing to load; DATABASE_URL uses a service name whose host cannot be checked."
_EMPTY_ADDR = "refusing to load; empty hostaddr cannot be checked for locality."


def _query_last(query: dict[str, list[str]], key: str) -> str | None:
    entries = query.get(key)
    if not entries:
        return None
    return entries[-1]


def _split_csv(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",")]


def _hosts_and_addrs(
    parsed,
    query: dict[str, list[str]],
    environ: Mapping[str, str],
) -> tuple[list[str], list[str]]:
    """Return (hosts, hostaddrs) from URL params, hostname, then PG* env."""
    query_host = _query_last(query, "host")
    if query_host is not None:
        hosts = _split_csv(query_host)
    elif parsed.hostname is not None:
        hosts = [unquote(parsed.hostname)]
    else:
        hosts = []
        pghost = environ.get("PGHOST")
        if pghost is not None:
            hosts = _split_csv(pghost)

    query_hostaddr = _query_last(query, "hostaddr")
    if query_hostaddr is not None:
        return hosts, _split_csv(query_hostaddr)
    # Hostname in the URL does not suppress inherited PGHOSTADDR.
    pghostaddr = environ.get("PGHOSTADDR")
    if pghostaddr is not None:
        return hosts, _split_csv(pghostaddr)
    return hosts, []


def _resolve_targets(hosts: list[str], hostaddrs: list[str]) -> list[str]:
    if not hostaddrs:
        return hosts if hosts else [""]
    if "" not in hostaddrs:
        return hostaddrs
    # Empty hostaddr falls back to a single non-empty host (libpq behavior).
    if len(hosts) != 1 or hosts[0] == "":
        raise CatalogError(_EMPTY_ADDR)
    return [hosts[0] if addr == "" else addr for addr in hostaddrs]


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
    env: Mapping[str, str] = os.environ if environ is None else environ
    if _query_last(query, "service") is not None:
        raise CatalogError(_SERVICE)
    # Inherited PGSERVICE supplies hosts we cannot validate from the URL alone.
    if env.get("PGSERVICE") and not (
        _query_last(query, "host") is not None
        or _query_last(query, "hostaddr") is not None
        or parsed.hostname is not None
    ):
        raise CatalogError(_SERVICE)
    return _resolve_targets(*_hosts_and_addrs(parsed, query, env))


def database_host(url: str, environ: Mapping[str, str] | None = None) -> str:
    """Best single label for messages: first effective connection target."""
    return effective_connection_targets(url, environ=environ)[0]


def require_local_database_url(
    url: str,
    environ: Mapping[str, str] | None = None,
) -> list[str]:
    """Refuse non-local or undecidable libpq targets. Returns targets checked."""
    targets = effective_connection_targets(url, environ=environ)
    for target in targets:
        normalized = target.lower().strip()
        if normalized in _LOCAL_HOSTS or normalized.startswith("/"):
            continue
        label = target if target else "a local socket"
        raise CatalogError(
            f"refusing to load; DATABASE_URL host '{label}' is not local.",
        )
    return targets
