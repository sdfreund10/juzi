from __future__ import annotations

import pytest

from api.tests.helpers.admin_unflag_perms import (
    assert_unflag_preserves_links,
    assert_unflag_requires_change_permission,
)


@pytest.mark.django_db
def test_save_and_unflag_preserves_identity_progress_and_decks() -> None:
    assert_unflag_preserves_links()


@pytest.mark.django_db
def test_save_and_unflag_requires_change_permission() -> None:
    assert_unflag_requires_change_permission()
