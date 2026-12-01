from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import Category, UserWord, Word
from api.services.sessions import EmptySessionError, build_session
from api.tests.helpers.scheduling_flows import run_lazy_difficulty_scoped_rows
from api.tests.helpers.scheduling_support import _prefer_zh_to_en

User = get_user_model()


def test_build_session_lazily_creates_difficulty_scoped_rows(
    user: User,
    topic: Category,
    words: dict[str, Word],
) -> None:
    run_lazy_difficulty_scoped_rows(user, topic, words)


def test_build_session_one_card_per_word_and_unlocked_mode(
    user: User,
    topic: Category,
    words: dict[str, Word],
) -> None:
    UserWord.objects.create(
        user=user,
        word=words["novice"],
        easy_count=10,
        due_on=timezone.localdate(),
    )

    with patch(
        "api.services.sessions.random.choice",
        side_effect=_prefer_zh_to_en,
    ):
        session = build_session(
            user=user,
            category=topic,
            difficulties=["novice"],
        )

    assert session.total == 1
    card = session.cards[0]
    assert card.word_id == words["novice"].id
    assert card.mode == UserWord.Mode.ZH_TO_EN


def test_build_session_excludes_future_due(
    user: User,
    topic: Category,
    words: dict[str, Word],
) -> None:
    UserWord.objects.create(
        user=user,
        word=words["novice"],
        due_on=timezone.localdate() + timedelta(days=1),
    )

    with pytest.raises(EmptySessionError):
        build_session(
            user=user,
            category=topic,
            difficulties=["novice"],
        )
