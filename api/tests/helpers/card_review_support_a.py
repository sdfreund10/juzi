from django.contrib.auth.models import Permission, User
from django.test import override_settings

from api.models import Word
from api.services.card_review import (
    SUGGESTION_FIELDS,
)

REVIEW_SETTINGS = override_settings(OPENROUTER_API_KEY="test-openrouter-key")


def _superuser() -> User:
    return User.objects.create_superuser(
        "admin@test.com",
        "admin@test.com",
        "local-test-password",
    )


def _staff_with_word_view() -> User:
    user = User.objects.create_user(
        "viewer@test.com",
        "viewer@test.com",
        "local-test-password",
        is_staff=True,
    )
    user.user_permissions.add(Permission.objects.get(codename="view_word"))
    return user


def _staff_with_word_change() -> User:
    user = User.objects.create_user(
        "editor@test.com",
        "editor@test.com",
        "local-test-password",
        is_staff=True,
    )
    user.user_permissions.add(
        Permission.objects.get(codename="view_word"),
        Permission.objects.get(codename="change_word"),
    )
    return user


def _word(**overrides: object) -> Word:
    fields = {
        "chinese": "愛",
        "simplified": "爱",
        "pinyin": "ài",
        "english_basic": "to love",
        "hsk_level": 1,
        "example_sentence_traditional": "我愛你。",
        "example_sentence_simplified": "我爱你。",
        "example_sentence_pinyin": "Wǒ ài nǐ.",
        "example_sentence_english": "I love you.",
    }
    fields.update(overrides)
    return Word.objects.create(**fields)


def _null_suggestions(**overrides: object) -> dict[str, object]:
    suggestions: dict[str, object] = {field: None for field in SUGGESTION_FIELDS}
    suggestions.update(overrides)
    return suggestions
