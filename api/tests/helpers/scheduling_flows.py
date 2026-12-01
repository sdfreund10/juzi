from __future__ import annotations

from django.utils import timezone

from api.models import UserWord
from api.services.sessions import build_session


def run_lazy_difficulty_scoped_rows(user, topic, words) -> None:
    session = build_session(
        user=user,
        category=topic,
        difficulties=["novice"],
    )
    _assert_lazy_session(session, user, words)


def _assert_lazy_session(session, user, words) -> None:
    assert session.total == 1
    assert session.cards[0].word_id == words["novice"].id
    assert UserWord.objects.filter(user=user).count() == 1
    _assert_lazy_rows(user, words)


def _assert_lazy_rows(user, words) -> None:
    row = UserWord.objects.get(user=user, word=words["novice"])
    assert row.due_on == timezone.localdate()
    assert not UserWord.objects.filter(user=user, word=words["intermediate"]).exists()
    assert not UserWord.objects.filter(user=user, word=words["advanced"]).exists()
