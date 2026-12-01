"""Assertions for catalog CLI command results."""

from __future__ import annotations

import subprocess
from types import SimpleNamespace

from django.db import connection

from api.tests.catalog.constants import (
    _HOST,
    _NOT_LOCAL,
    _PASSWORD,
    _REMOTE_HOST,
    _REPLACE,
)


def assert_commands(story: SimpleNamespace) -> None:
    for completed in story.runs:
        assert completed.returncode == 0, completed.stderr


def assert_loaded(story: SimpleNamespace) -> None:
    loaded = story.loaded
    db_name = connection.settings_dict["NAME"]
    assert f"Target database: {db_name} on {_HOST}" in loaded.stdout
    assert _REPLACE in loaded.stdout


def assert_refused(outcome: subprocess.CompletedProcess[str]) -> None:
    combined = outcome.stdout + outcome.stderr
    assert outcome.returncode == 1
    assert _PASSWORD not in combined
    assert f"Target database: juzi on {_REMOTE_HOST}" in outcome.stdout
    assert _REPLACE in outcome.stdout
    assert _NOT_LOCAL in outcome.stderr
