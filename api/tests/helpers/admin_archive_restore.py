from __future__ import annotations

from django.contrib.auth.models import User

from api.models import Category, UserWord, WordCategory
from api.tests.helpers.admin_client import logged_client, response_body
from api.tests.helpers.admin_unflag import change_url
from api.tests.helpers.admin_users import create_superuser
from api.tests.helpers.admin_words import change_logs_for, seed_flag_queue_words, word_form_payload


def _seed_progress(word):
    learner = User.objects.create_user("alice@test.com", "alice@test.com", "local-test-password")
    category = Category.objects.create(name="Food")
    membership = WordCategory.objects.create(word=word, category=category)
    progress = UserWord.objects.create(user=learner, word=word, easy_streak=2, easy_count=3)
    return category, membership, progress


def assert_archive_restore_preserves() -> None:
    words = seed_flag_queue_words()
    word = words["flagged"]
    links = _seed_progress(word)
    client = logged_client(create_superuser())
    _archive_word(client, word, words["reporter"].id)
    _restore_word(client, word)
    _assert_progress_intact(word, links, words["reporter"].id)


def _archive_word(client, word, reporter_id) -> None:
    url = change_url(word)
    assert 'name="_save_and_archive"' in response_body(client.get(url))
    archived = client.post(
        url,
        {
            **word_form_payload(word, english_basic="to adore"),
            "_save_and_archive": "Save and archive",
        },
    )
    assert archived.status_code == 302
    word.refresh_from_db()
    assert word.archived_at is not None
    assert word.english_basic == "to adore"
    assert word.flagged_by_id == reporter_id


def _restore_word(client, word) -> None:
    url = change_url(word)
    change_body = response_body(client.get(url))
    assert 'name="_save_and_restore"' in change_body
    assert 'name="_save_and_archive"' not in change_body
    restored = client.post(
        url, {**word_form_payload(word), "_save_and_restore": "Save and restore"}
    )
    assert restored.status_code == 302


def _assert_progress_intact(word, links, reporter_id) -> None:
    category, membership, progress = links
    word.refresh_from_db()
    progress.refresh_from_db()
    membership.refresh_from_db()
    assert word.archived_at is None
    assert word.flagged_by_id == reporter_id
    assert (progress.easy_streak, progress.easy_count) == (2, 3)
    assert membership.category_id == category.pk
    _assert_archive_logs(word)


def _assert_archive_logs(word) -> None:
    logs = change_logs_for(word)
    assert len(logs) == 2
    assert all("archived_at" in entry.change_message for entry in logs)
