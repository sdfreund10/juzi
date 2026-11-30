"""Build a shuffled due-word study session for a category and difficulty bands."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date

from django.contrib.auth.models import AbstractBaseUser
from django.utils import timezone

from api.models import Category, Learner, UserWord
from api.services.session_cards import SessionCard, card_from_user_word
from api.services.session_unlock import (
    study_level_for_proficiency,
    unlocked_modes_for_level,
)
from api.services.session_words import EmptySessionError as EmptySessionError
from api.services.session_words import (
    active_words,
    due_user_words,
    ensure_user_words,
)

# Private aliases kept for existing test imports.
_card_from_user_word = card_from_user_word
_study_level_for_proficiency = study_level_for_proficiency
_unlocked_modes_for_level = unlocked_modes_for_level


@dataclass(frozen=True)
class StudySession:
    category: Category
    difficulties: list[str]
    cards: list[SessionCard]

    @property
    def total(self) -> int:
        return len(self.cards)


def build_session(
    *,
    user: AbstractBaseUser,
    category: Category,
    difficulties: list[str],
) -> StudySession:
    """Build a shuffled queue for due words in category × difficulty bands.

    TODO: add custom Sentry tracing around session build; this path can get
    expensive as vocabulary and user_word rows grow.
    """
    due_rows = _ordered_due_rows(user, active_words(category, difficulties))
    proficiency = _user_proficiency(user)
    cards = [card_from_user_word(row, proficiency) for row in due_rows]
    return StudySession(category=category, difficulties=list(difficulties), cards=cards)


def _ordered_due_rows(user: AbstractBaseUser, words: list) -> list[UserWord]:
    today = timezone.localdate()
    ensure_user_words(user=user, words=words, as_of=today)
    due_rows = due_user_words(user, words, today)
    due_rows.sort(key=lambda row: _overdue_shuffle_key(row, today=today))
    return due_rows


def _user_proficiency(user: AbstractBaseUser) -> Learner.ProficiencyLevel | None:
    try:
        return user.learner.proficiency_level
    except Learner.DoesNotExist:
        return None


def _overdue_shuffle_key(row: UserWord, *, today: date) -> float:
    """Bias older-due words toward the front while keeping order random-ish."""
    due = date.min if row.due_on is None else row.due_on
    return -((today - due).days + random.random() * 7)
