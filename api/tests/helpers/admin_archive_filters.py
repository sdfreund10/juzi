from __future__ import annotations

from django.utils import timezone

from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_users import create_superuser
from api.tests.helpers.admin_words import CHANGE_LIST, FLAGGED_QUEUE, seed_flag_queue_words


def assert_archive_filters() -> None:
    words = seed_flag_queue_words()
    flagged = words["flagged"]
    flagged.archived_at = timezone.now()
    flagged.save(update_fields=["archived_at"])
    client = logged_client(create_superuser())
    _assert_default_hides_archived(client, words, flagged)
    _assert_archived_filter(client, words, flagged)
    _assert_flagged_queue_hides_archived(client, words, flagged)


def _assert_default_hides_archived(client, words, flagged) -> None:
    default_body = response_body(client.get(CHANGE_LIST))
    assert words["unflagged"].chinese in default_body
    assert flagged.chinese not in default_body


def _assert_archived_filter(client, words, flagged) -> None:
    archived_body = response_body(client.get(f"{CHANGE_LIST}?archived=yes"))
    assert flagged.chinese in archived_body
    assert words["unflagged"].chinese not in archived_body


def _assert_flagged_queue_hides_archived(client, words, flagged) -> None:
    flagged_body = response_body(client.get(FLAGGED_QUEUE))
    assert words["other_flagged"].chinese in flagged_body
    assert flagged.chinese not in flagged_body
