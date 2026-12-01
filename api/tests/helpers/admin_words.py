from __future__ import annotations

from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType

from api.models import Word

CHANGE_LIST = "/admin/api/word/"
FLAGGED_QUEUE = "/admin/api/word/?flag_status=flagged"


def word_form_payload(word: Word, **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "chinese": word.chinese,
        "simplified": word.simplified,
        "pinyin": word.pinyin,
        "english_basic": word.english_basic,
        "hsk_level": word.hsk_level,
        "example_sentence_traditional": word.example_sentence_traditional,
        "example_sentence_simplified": word.example_sentence_simplified,
        "example_sentence_pinyin": word.example_sentence_pinyin,
        "example_sentence_english": word.example_sentence_english,
    }
    payload.update(overrides)
    return payload


def change_logs_for(word: Word) -> list[LogEntry]:
    content_type = ContentType.objects.get_for_model(Word)
    return list(
        LogEntry.objects.filter(
            content_type=content_type,
            object_id=str(word.pk),
            action_flag=CHANGE,
        )
    )


def seed_flag_queue_words() -> dict[str, Word | User]:
    reporter = User.objects.create_user(
        "reporter@test.com",
        "reporter@test.com",
        "local-test-password",
    )
    flagged = Word.objects.create(
        chinese="愛",
        simplified="爱",
        pinyin="ài",
        english_basic="to love",
        hsk_level=1,
        flagged_by=reporter,
        flag_reason=Word.FlagReason.BAD_TRANSLATION,
    )
    unflagged = Word.objects.create(
        chinese="書",
        simplified="书",
        pinyin="shū",
        english_basic="book",
        hsk_level=1,
    )
    other_flagged = Word.objects.create(
        chinese="茶",
        simplified="茶",
        pinyin="chá",
        english_basic="tea",
        hsk_level=1,
        flagged_by=reporter,
        flag_reason=Word.FlagReason.WRONG_DECK,
    )
    return {
        "flagged": flagged,
        "unflagged": unflagged,
        "other_flagged": other_flagged,
        "reporter": reporter,
    }
