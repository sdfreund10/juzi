from __future__ import annotations

from unittest.mock import patch

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from api.models import Category, WordCategory
from api.tests.helpers.card_review_support_a import (
    _null_suggestions,
    _staff_with_word_change,
    _staff_with_word_view,
    _superuser,
    _word,
)
from api.tests.helpers.card_review_support_b import (
    _change_url,
    _client_for,
    _openrouter_response,
    _review_payload,
    _word_state,
)


def run_change_form_analysis_visibility() -> None:
    word = _word()
    bodies = _fetch_change_bodies(_change_url(word))
    assert 'href="?include_analysis=true">Analyze card</a>' in bodies["change"]
    assert 'id="card-review"' not in bodies["add"]
    assert 'id="card-review"' not in bodies["viewer"]


def _fetch_change_bodies(change_url: str) -> dict[str, str]:
    editor = _client_for(_staff_with_word_change())
    viewer = _client_for(_staff_with_word_view())
    admin = _client_for(_superuser())
    with patch("api.services.openrouter.client.requests.post") as mocked_post:
        bodies = {
            "change": editor.get(change_url).content.decode(),
            "add": admin.get(reverse("admin:api_word_add")).content.decode(),
            "viewer": viewer.get(f"{change_url}?include_analysis=true").content.decode(),
        }
        mocked_post.assert_not_called()
    return bodies


def run_include_analysis_escapes() -> None:
    word, before = _seed_escape_word()
    client = _client_for(_superuser())
    payload = _escape_payload()
    with patch(
        "api.services.openrouter.client.requests.post",
        return_value=_openrouter_response(message_body=payload),
    ):
        response = client.get(f"{_change_url(word)}?include_analysis=true")
    _assert_escaped_body(response, word, before)


def _seed_escape_word():
    reporter = User.objects.create_user(
        "reporter@test.com",
        "reporter@test.com",
        "local-test-password",
    )
    word = _word(flagged_by=reporter, archived_at=timezone.now())
    WordCategory.objects.create(word=word, category=Category.objects.create(name="Food"))
    return word, _word_state(word)


def _escape_payload():
    return _review_payload(suggestions=_null_suggestions(english_basic="<script>alert(1)</script>"))


def _assert_escaped_body(response, word, before) -> None:
    body = response.content.decode()
    assert response.status_code == 200
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<script>alert(1)</script>" not in body
    assert _word_state(word) == before
