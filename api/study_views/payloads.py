from __future__ import annotations

from api.models import Category, UserWord
from api.services.learner_score import LearnerScoreSnapshot
from api.services.sessions import StudySession


def category_list_payload(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "novice_count": category.novice_count,
        "intermediate_count": category.intermediate_count,
        "advanced_count": category.advanced_count,
        "expert_count": category.expert_count,
        "last_practiced_at": (
            category.last_practiced_at.isoformat() if category.last_practiced_at else None
        ),
        "public": category.owner_id is None,
    }


def session_payload(session: StudySession) -> dict:
    return {
        "category": {
            "id": session.category.id,
            "name": session.category.name,
        },
        "difficulties": session.difficulties,
        "total": session.total,
        "cards": [
            {
                "word_id": card.word_id,
                "mode": card.mode,
                "answer_chinese": card.answer_chinese,
                "answer_pinyin": card.answer_pinyin,
                "answer_english": card.answer_english,
                "example_chinese": card.example_chinese,
                "example_pinyin": card.example_pinyin,
                "example_english": card.example_english,
                "progress": {
                    "easy_streak": card.easy_streak,
                    "easy_count": card.easy_count,
                    "due_on": card.due_on.isoformat() if card.due_on else None,
                    "last_practiced_at": (
                        card.last_practiced_at.isoformat() if card.last_practiced_at else None
                    ),
                },
            }
            for card in session.cards
        ],
    }


def user_word_payload(user_word: UserWord) -> dict:
    return {
        "user_word": {
            "id": user_word.id,
            "word_id": user_word.word_id,
            "easy_streak": user_word.easy_streak,
            "easy_count": user_word.easy_count,
            "due_on": user_word.due_on.isoformat() if user_word.due_on else None,
            "last_practiced_at": (
                user_word.last_practiced_at.isoformat() if user_word.last_practiced_at else None
            ),
        },
    }


def learner_score_payload(snapshot: LearnerScoreSnapshot) -> dict:
    return {
        "score": float(snapshot.score),
        "days": [
            {"date": point.date.isoformat(), "score": float(point.score)} for point in snapshot.days
        ],
    }
