from __future__ import annotations

from django.contrib.auth.models import User

from api.models import Category, UserWord, WordCategory
from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_unflag import assert_flag_cleared, change_url, post_unflag
from api.tests.helpers.admin_users import (
    create_superuser,
    staff_with_word_change,
    staff_with_word_view,
)
from api.tests.helpers.admin_words import seed_flag_queue_words, word_form_payload


def _seed_links(word):
    learner = User.objects.create_user("alice@test.com", "alice@test.com", "local-test-password")
    category = Category.objects.create(name="Food")
    membership = WordCategory.objects.create(word=word, category=category)
    progress = UserWord.objects.create(user=learner, word=word, easy_streak=2, easy_count=3)
    return category, membership, progress


def assert_unflag_preserves_links() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    links = _seed_links(word)
    response = post_unflag(logged_client(create_superuser()), word, pinyin="ài")
    assert response.status_code == 302
    _assert_links(word, links)


def _assert_links(word, links) -> None:
    category, membership, progress = links
    word_id = word.pk
    word.refresh_from_db()
    progress.refresh_from_db()
    membership.refresh_from_db()
    assert word.pk == word_id
    assert_flag_cleared(word)
    assert (progress.word_id, progress.easy_streak, progress.easy_count) == (word_id, 2, 3)
    assert membership.word_id == word_id
    assert membership.category_id == category.pk


def assert_unflag_requires_change_permission() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    _assert_viewer_blocked(word, words["reporter"].id)
    _assert_editor_allowed(word)


def _assert_viewer_blocked(word, reporter_id) -> None:
    url = change_url(word)
    viewer = logged_client(staff_with_word_view())
    viewer_get = viewer.get(url)
    viewer_post = viewer.post(
        url,
        {**word_form_payload(word, english_basic="blocked"), "_save_and_unflag": "Save and unflag"},
    )
    assert viewer_get.status_code == 200
    assert 'name="_save_and_unflag"' not in response_body(viewer_get)
    assert viewer_post.status_code == 403
    word.refresh_from_db()
    assert word.english_basic == "to love"
    assert word.flagged_by_id == reporter_id


def _assert_editor_allowed(word) -> None:
    editor_post = post_unflag(
        logged_client(staff_with_word_change()),
        word,
        english_basic="allowed",
    )
    assert editor_post.status_code == 302
    word.refresh_from_db()
    assert word.english_basic == "allowed"
    assert_flag_cleared(word)
