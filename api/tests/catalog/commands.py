"""Thin wrappers around catalog CLI invocations."""

from __future__ import annotations

import subprocess

from api.tests.catalog.constants import _OUTPUT
from api.tests.catalog.harness import Harness


def run_dump(harness: Harness) -> subprocess.CompletedProcess[str]:
    return harness.invoke(["dump-sql", _OUTPUT, str(harness.catalog())], "")


def run_download(harness: Harness) -> subprocess.CompletedProcess[str]:
    return harness.invoke(["download", _OUTPUT, str(harness.catalog())], "")


def run_load(
    harness: Harness,
    stdin: str | None,
) -> subprocess.CompletedProcess[str]:
    return harness.invoke(["load", str(harness.catalog())], stdin)
