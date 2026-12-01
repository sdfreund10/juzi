from django.conf import settings
from django.db import models
from pgvector.django import VectorField

EMBEDDING_DIMENSIONS = 1536
CHINESE_MAX_LENGTH = 64
PINYIN_MAX_LENGTH = 128
ENGLISH_MAX_LENGTH = 255
FLAG_REASON_MAX_LENGTH = 32
MODEL_NAME_MAX_LENGTH = 100


class WordQuerySet(models.QuerySet):
    def active(self):
        """Words that are not archived and still show up in practice."""
        return self.filter(archived_at__isnull=True)


class Word(models.Model):
    """Vocabulary entry: traditional Chinese, pinyin with tone marks, and basic English."""

    class FlagReason(models.TextChoices):  # noqa: WPS431
        WRONG_DECK = "wrong_deck", "Wrong deck"
        BAD_TRANSLATION = "bad_translation", "Bad translation"
        BAD_EXAMPLE = "bad_example", "Bad example"
        OTHER = "other", "Other"

    chinese = models.CharField(max_length=CHINESE_MAX_LENGTH)
    simplified = models.CharField(max_length=CHINESE_MAX_LENGTH, blank=True, default="")
    pinyin = models.CharField(max_length=PINYIN_MAX_LENGTH)
    english_basic = models.CharField(max_length=ENGLISH_MAX_LENGTH)
    hsk_level = models.IntegerField(default=0)
    example_sentence_traditional = models.CharField(
        max_length=ENGLISH_MAX_LENGTH,
        blank=True,
        default="",
    )
    example_sentence_simplified = models.CharField(
        max_length=ENGLISH_MAX_LENGTH,
        blank=True,
        default="",
    )
    example_sentence_pinyin = models.CharField(
        max_length=ENGLISH_MAX_LENGTH,
        blank=True,
        default="",
    )
    example_sentence_english = models.CharField(
        max_length=ENGLISH_MAX_LENGTH,
        blank=True,
        default="",
    )
    flagged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="flagged_words",
    )
    flag_reason = models.CharField(
        max_length=FLAG_REASON_MAX_LENGTH,
        choices=FlagReason.choices,
        blank=True,
        default="",
    )
    archived_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Archived words are hidden from practice.",
    )

    objects = WordQuerySet.as_manager()  # noqa: WPS110

    class Meta:
        ordering = ["chinese"]

    def __str__(self) -> str:
        return self.chinese


class WordEmbedding(models.Model):
    """The stored vector for one word. Deleting the word deletes this row."""

    word = models.OneToOneField(
        Word,
        on_delete=models.CASCADE,
        related_name="embedding",
    )
    model_name = models.CharField(max_length=MODEL_NAME_MAX_LENGTH)
    source_text = models.TextField()
    vector = VectorField(dimensions=EMBEDDING_DIMENSIONS)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.word_id}:{self.model_name}"
