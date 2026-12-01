from __future__ import annotations

from unittest.mock import patch

from django.utils import timezone

from api.tests.helpers.card_review_support_a import _null_suggestions, _superuser, _word
from api.tests.helpers.card_review_support_b import (
    _change_url,
    _client_for,
    _openrouter_response,
    _review_payload,
)


def run_remove_verdict_archive_copy() -> None:
    active = _word()
    archived = _word(chinese="愛人", archived_at=timezone.now())
    client = _client_for(_superuser())
    active_body, archived_body = _fetch_removal_bodies(client, active, archived)
    assert "Use Save and archive to remove it from practice." in active_body
    assert "Use Save and archive" not in archived_body


def _fetch_removal_bodies(client, active, archived):
    payload = _review_payload(
        verdict="remove",
        findings=[{"aspect": "usage", "explanation": "Rare in Taiwan."}],
        suggestions=_null_suggestions(),
    )
    with patch(
        "api.services.openrouter.client.requests.post",
        side_effect=[
            _openrouter_response(message_body=payload),
            _openrouter_response(message_body=payload),
        ],
    ):
        active_body = client.get(f"{_change_url(active)}?include_analysis=true").content.decode()
        archived_body = client.get(
            f"{_change_url(archived)}?include_analysis=true"
        ).content.decode()
    return active_body, archived_body
