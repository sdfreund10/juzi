"""Resolve PGHOST / PGHOSTADDR and pick connection targets."""

from __future__ import annotations

from collections.abc import Mapping

from api.catalog.locality_parse import split_csv


def pghost_list(environ: Mapping[str, str]) -> list[str]:
    pghost = environ.get("PGHOST")
    if pghost is None:
        return []
    return split_csv(pghost)


def pghostaddr_list(environ: Mapping[str, str]) -> list[str]:
    pghostaddr = environ.get("PGHOSTADDR")
    if pghostaddr is None:
        return []
    return split_csv(pghostaddr)


def choose_targets(hosts: list[str], hostaddrs: list[str]) -> list[str]:
    # hostaddr is the TCP target when present; otherwise host (empty = socket).
    if hostaddrs:
        return hostaddrs
    if hosts:
        return hosts
    return [""]
