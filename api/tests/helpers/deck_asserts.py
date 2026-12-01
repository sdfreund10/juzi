from __future__ import annotations

import pytest
from rest_framework import status

from api.models import Category, WordCategory
from api.tests.helpers.deck_http import Provider


def saved_word_ids(category: Category) -> list[int]:
    return list(
        WordCategory.objects.filter(category=category)
        .order_by("id")
        .values_list("word_id", flat=True)
    )


def deck_log_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == "api.services.deck"]


def deck_log_text(caplog: pytest.LogCaptureFixture) -> str:
    return "\n".join(deck_log_lines(caplog))


def assert_no_categories() -> None:
    assert Category.objects.count() == 0


def assert_created(response) -> None:
    assert response.status_code == status.HTTP_201_CREATED


def assert_service_unavailable(response) -> None:
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE


def first_chat_message(provider: Provider) -> str:
    call = provider.chat_calls[0]
    messages = call["json"]["messages"]
    return messages[1]["content"]
