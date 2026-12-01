from django.conf import settings
from django.db import models

from api.models.word import Word


class UserWord(models.Model):
    """Per-user practice state for a vocabulary word (all quiz modes share one row)."""

    class Mode(models.TextChoices):  # noqa: WPS431
        PINYIN_TO_EN = "pinyin_to_en", "Pinyin to English"
        EN_TO_ZH = "en_to_zh", "English to Chinese"
        ZH_TO_EN = "zh_to_en", "Chinese to English"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_words",
    )
    word = models.ForeignKey(
        Word,
        on_delete=models.CASCADE,
        related_name="user_words",
    )
    easy_streak = models.PositiveIntegerField(default=0)
    easy_count = models.PositiveIntegerField(default=0)
    due_on = models.DateField(null=True, blank=True)
    last_practiced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "word"],
                name="uniq_userword_user_word",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "due_on"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}:{self.word_id}"
