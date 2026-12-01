from __future__ import annotations

import pytest
from django.urls import reverse

from api.tests.helpers.admin_client import assert_ok_body, logged_client
from api.tests.helpers.admin_filter_asserts import (
    assert_all_list_contents,
    assert_flagged_queue_contents,
    assert_review_fields,
    assert_review_link,
    assert_unflagged_filter_contents,
)
from api.tests.helpers.admin_users import create_superuser
from api.tests.helpers.admin_words import CHANGE_LIST, FLAGGED_QUEUE, seed_flag_queue_words


@pytest.mark.django_db
def test_word_changelist_filters_by_flag_status() -> None:
    client = logged_client(create_superuser())
    words = seed_flag_queue_words()
    assert_flagged_queue_contents(assert_ok_body(client.get(FLAGGED_QUEUE)), words)
    assert_unflagged_filter_contents(
        assert_ok_body(client.get(f"{CHANGE_LIST}?flag_status=unflagged")),
        words,
    )
    assert_all_list_contents(assert_ok_body(client.get(CHANGE_LIST)), words)


@pytest.mark.django_db
def test_word_changelist_combines_flag_status_with_search_and_reporter() -> None:
    client = logged_client(create_superuser())
    words = seed_flag_queue_words()
    reporter_id = words["reporter"].id
    body = assert_ok_body(
        client.get(f"{CHANGE_LIST}?flag_status=flagged&flagged_by__id__exact={reporter_id}&q=愛")
    )
    assert words["flagged"].chinese in body
    assert words["other_flagged"].chinese not in body
    assert words["unflagged"].chinese not in body


@pytest.mark.django_db
def test_word_changelist_shows_review_fields_and_edit_link() -> None:
    client = logged_client(create_superuser())
    words = seed_flag_queue_words()
    word = words["flagged"]
    body = assert_ok_body(client.get(FLAGGED_QUEUE))
    assert_review_fields(body, word, words["reporter"].username)
    assert_review_link(body, word, reverse("admin:api_word_change", args=[word.pk]))
