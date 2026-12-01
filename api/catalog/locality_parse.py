"""Parse libpq URL host and hostaddr values."""

from __future__ import annotations

from urllib.parse import unquote


def query_last(query: dict[str, list[str]], key: str) -> str | None:
    entries = query.get(key)
    if not entries:
        return None
    return entries[-1]


def split_csv(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",")]


def hosts_from_url(parsed, query: dict[str, list[str]]) -> list[str]:
    query_host = query_last(query, "host")
    if query_host is not None:
        return split_csv(query_host)
    if parsed.hostname is not None:
        return [unquote(parsed.hostname)]
    return []


def hostaddrs_from_url(query: dict[str, list[str]]) -> list[str]:
    query_hostaddr = query_last(query, "hostaddr")
    if query_hostaddr is None:
        return []
    return split_csv(query_hostaddr)


def url_names_endpoint(parsed, query: dict[str, list[str]]) -> bool:
    if query_last(query, "host") is not None:
        return True
    if query_last(query, "hostaddr") is not None:
        return True
    return parsed.hostname is not None
