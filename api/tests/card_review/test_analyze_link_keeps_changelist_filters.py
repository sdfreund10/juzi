from unittest.mock import patch

import pytest

from api.tests.helpers.card_review_analysis import run_include_analysis_escapes
from api.tests.helpers.card_review_remove import run_remove_verdict_archive_copy
from api.tests.helpers.card_review_support_a import (
    REVIEW_SETTINGS,
    _staff_with_word_change,
    _superuser,
    _word,
)
from api.tests.helpers.card_review_support_b import (
    _change_url,
    _client_for,
    _openrouter_response,
    _word_state,
)


@pytest.mark.django_db
def test_analyze_link_keeps_changelist_filters() -> None:
    word = _word()
    client = _client_for(_staff_with_word_change())

    body = client.get(
        _change_url(word), {"_changelist_filters": "flag_status=flagged"}
    ).content.decode()

    assert "?_changelist_filters=flag_status%3Dflagged&amp;include_analysis=true" in body


@pytest.mark.django_db
@REVIEW_SETTINGS
def test_include_analysis_escapes_suggestions_and_does_not_save_the_word() -> None:
    run_include_analysis_escapes()


@pytest.mark.django_db
@REVIEW_SETTINGS
def test_remove_verdict_points_active_words_to_archive() -> None:
    run_remove_verdict_archive_copy()


@pytest.mark.django_db
@REVIEW_SETTINGS
def test_include_analysis_shows_review_errors_without_mutating_the_word() -> None:
    word = _word()
    before = _word_state(word)
    client = _client_for(_superuser())

    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=_openrouter_response(message_body="not-json"),
    ):
        response = client.get(f"{_change_url(word)}?include_analysis=true")

    body = response.content.decode()
    assert response.status_code == 200
    assert "The review response was invalid." in body
    assert 'href="?include_analysis=true">Try again</a>' in body
    assert _word_state(word) == before
