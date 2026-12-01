from __future__ import annotations

import pytest
from django.urls import reverse

from api.models import Word
from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_unflag import (
    assert_add_form_hides_actions,
    assert_flag_cleared,
    assert_flagged_form_offers_unflag,
    assert_unflag_logged,
    change_url,
    post_save,
    post_unflag,
)
from api.tests.helpers.admin_users import (
    create_superuser,
)
from api.tests.helpers.admin_words import change_logs_for, seed_flag_queue_words


@pytest.mark.django_db
def test_word_change_form_offers_save_and_unflag_only_when_flagged() -> None:
    words = seed_flag_queue_words()
    client = logged_client(create_superuser())
    flagged = client.get(change_url(words["flagged"]))
    assert flagged.status_code == 200
    assert_flagged_form_offers_unflag(response_body(flagged), words["reporter"].username)
    unflagged = client.get(change_url(words["unflagged"]))
    assert unflagged.status_code == 200
    assert 'name="_save_and_unflag"' not in response_body(unflagged)
    add = client.get(reverse("admin:api_word_add"))
    assert add.status_code == 200
    assert_add_form_hides_actions(response_body(add))


@pytest.mark.django_db
def test_ordinary_save_keeps_flag_and_updates_content() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    response = post_save(logged_client(create_superuser()), word, english_basic="to love deeply")
    assert response.status_code == 302
    word.refresh_from_db()
    assert word.english_basic == "to love deeply"
    assert word.flagged_by_id == words["reporter"].id
    assert word.flag_reason == Word.FlagReason.BAD_TRANSLATION


@pytest.mark.django_db
def test_save_and_unflag_clears_flag_atomically_with_content() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    response = post_unflag(logged_client(create_superuser()), word, english_basic="affection")
    assert response.status_code == 302
    word.refresh_from_db()
    assert word.english_basic == "affection"
    assert_flag_cleared(word)
    assert_unflag_logged(word)


@pytest.mark.django_db
def test_invalid_save_and_unflag_leaves_content_and_flag_unchanged() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    original = word.english_basic
    response = post_unflag(logged_client(create_superuser()), word, english_basic="x" * 300)
    assert response.status_code == 200
    word.refresh_from_db()
    assert word.english_basic == original
    assert word.flagged_by_id == words["reporter"].id
    assert word.flag_reason == Word.FlagReason.BAD_TRANSLATION
    assert not change_logs_for(word)
