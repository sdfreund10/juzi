from __future__ import annotations

import pytest

from api.tests.helpers.admin_archive_filters import assert_archive_filters
from api.tests.helpers.admin_archive_restore import assert_archive_restore_preserves
from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_delete_guard import assert_hard_delete_disabled
from api.tests.helpers.admin_unflag import change_url
from api.tests.helpers.admin_users import staff_with_word_view
from api.tests.helpers.admin_words import seed_flag_queue_words, word_form_payload


@pytest.mark.django_db
def test_word_changelist_defaults_to_active_and_filters_archive_status() -> None:
    assert_archive_filters()


@pytest.mark.django_db
def test_word_admin_disables_hard_delete() -> None:
    assert_hard_delete_disabled()


@pytest.mark.django_db
def test_archive_and_restore_word_preserves_flag_progress_and_decks() -> None:
    assert_archive_restore_preserves()


@pytest.mark.django_db
def test_archive_requires_change_permission() -> None:
    word = seed_flag_queue_words()["flagged"]
    url = change_url(word)
    client = logged_client(staff_with_word_view())
    denied = client.post(url, {**word_form_payload(word), "_save_and_archive": "Save and archive"})
    assert 'name="_save_and_archive"' not in response_body(client.get(url))
    assert denied.status_code == 403
    word.refresh_from_db()
    assert word.archived_at is None
