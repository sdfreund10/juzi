from __future__ import annotations

from django.urls import reverse

from api.models import Word
from api.tests.helpers.admin_words import change_logs_for, word_form_payload


def change_url(word: Word) -> str:
    return reverse("admin:api_word_change", args=[word.pk])


def post_save(client, word: Word, **overrides):
    return client.post(
        change_url(word),
        {**word_form_payload(word, **overrides), "_save": "Save"},
    )


def post_unflag(client, word: Word, **overrides):
    return client.post(
        change_url(word),
        {**word_form_payload(word, **overrides), "_save_and_unflag": "Save and unflag"},
    )


def assert_flag_cleared(word: Word) -> None:
    word.refresh_from_db()
    assert word.flagged_by_id is None
    assert word.flag_reason == ""


def assert_unflag_logged(word: Word) -> None:
    logs = change_logs_for(word)
    assert logs
    assert any("flagged_by" in entry.change_message for entry in logs)
    assert any("flag_reason" in entry.change_message for entry in logs)


def assert_flagged_form_offers_unflag(body: str, reporter_name: str) -> None:
    assert 'name="_save_and_unflag"' in body
    assert reporter_name in body
    assert "Reason" in body
    assert "Bad translation" in body
    assert 'name="flag_reason"' not in body


def assert_add_form_hides_actions(body: str) -> None:
    assert 'name="_save_and_unflag"' not in body
    assert 'name="_save_and_archive"' not in body
