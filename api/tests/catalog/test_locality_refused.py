"""Load refuses non-local or undecidable DATABASE_URL targets."""

from __future__ import annotations

from pathlib import Path

import pytest

from api.models import Word
from api.tests.catalog.assert_commands import assert_refused
from api.tests.catalog.commands import run_load
from api.tests.catalog.constants import (
    _CONFIRM,
    _KEEP,
    _KEEP_EN,
    _KEEP_PINYIN,
    _NOT_LOCAL,
    _REMOTE_HOST,
)
from api.tests.catalog.harness import (
    Harness,
    authority_local_url,
    gzip_line,
    remote_url,
)


def _keep_word() -> None:
    Word.objects.create(chinese=_KEEP, pinyin=_KEEP_PINYIN, english_basic=_KEEP_EN)


def _kept() -> bool:
    return Word.objects.filter(chinese=_KEEP).exists()


@pytest.mark.django_db(transaction=True)
def test_remote_host_is_refused(tmp_path: Path) -> None:
    _keep_word()
    harness = Harness(tmp_path, remote_url())
    psql_log = harness.install_fake_psql()
    harness.catalog().write_bytes(gzip_line("-- empty"))
    outcome = run_load(harness, _CONFIRM)
    assert_refused(outcome)
    assert not psql_log.exists()
    assert _kept()


@pytest.mark.django_db(transaction=True)
def test_query_host_override_is_refused(tmp_path: Path) -> None:
    """URI localhost must not hide a remote libpq host= query target."""
    _keep_word()
    url = authority_local_url(query=f"host={_REMOTE_HOST}")
    harness = Harness(tmp_path, url)
    psql_log = harness.install_fake_psql()
    harness.catalog().write_bytes(gzip_line("-- empty"))
    outcome = run_load(harness, _CONFIRM)
    assert_refused(outcome)
    assert not psql_log.exists()
    assert _kept()


@pytest.mark.django_db(transaction=True)
def test_remote_hostaddr_is_refused(tmp_path: Path) -> None:
    _keep_word()
    url = authority_local_url(query="hostaddr=8.8.8.8")
    harness = Harness(tmp_path, url)
    psql_log = harness.install_fake_psql()
    harness.catalog().write_bytes(gzip_line("-- empty"))
    outcome = run_load(harness, _CONFIRM)
    assert outcome.returncode == 1
    assert "8.8.8.8" in outcome.stdout
    assert _NOT_LOCAL in outcome.stderr
    assert not psql_log.exists()
    assert _kept()


@pytest.mark.django_db(transaction=True)
def test_service_url_is_refused(tmp_path: Path) -> None:
    _keep_word()
    harness = Harness(tmp_path, "postgres:///juzi?service=cloud-prod")
    psql_log = harness.install_fake_psql()
    harness.catalog().write_bytes(gzip_line("-- empty"))
    outcome = run_load(harness, _CONFIRM)
    assert outcome.returncode == 1
    assert "service name" in outcome.stderr
    assert not psql_log.exists()
    assert _kept()
