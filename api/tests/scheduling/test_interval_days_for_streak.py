from __future__ import annotations

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from api.models import UserWord, Word
from api.services.scheduling import (
    GRADE_EASY,
    GRADE_HARD,
    interval_days_for_streak,
    rate_user_word,
)

User = get_user_model()


@pytest.mark.parametrize(
    ("streak", "expected_days"),
    [
        (1, 1),
        (3, 3),
        (4, 3),
        (6, 7),
        (9, 7),
        (10, 14),
        (20, 14),
    ],
)
def test_interval_days_for_streak(streak: int, expected_days: int) -> None:
    assert interval_days_for_streak(streak) == expected_days


@pytest.mark.django_db
def test_rate_hard_resets_streak_keeps_count(user: User, words: dict[str, Word]) -> None:
    today = timezone.localdate()
    row = UserWord.objects.create(
        user=user,
        word=words["novice"],
        easy_streak=4,
        easy_count=7,
        due_on=today + timedelta(days=3),
    )
    rate_user_word(
        user=user,
        word_id=row.word_id,
        grade=GRADE_HARD,
    )

    row.refresh_from_db()
    assert row.easy_streak == 0
    assert row.easy_count == 7
    assert row.due_on == today
    assert row.last_practiced_at is not None


@pytest.mark.django_db
def test_rate_easy_advances_streak_count_and_due(user: User, words: dict[str, Word]) -> None:
    today = timezone.localdate()
    row = UserWord.objects.create(
        user=user,
        word=words["novice"],
        easy_streak=0,
        easy_count=0,
        due_on=today,
    )

    rate_user_word(
        user=user,
        word_id=row.word_id,
        grade=GRADE_EASY,
    )

    row.refresh_from_db()
    assert row.easy_streak == 1
    assert row.easy_count == 1
    assert row.due_on == today + timedelta(days=1)
    assert row.last_practiced_at is not None
