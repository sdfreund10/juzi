from django.conf import settings
from django.db import models

from api.models.word import Word


class Category(models.Model):
    """Named deck of words.

    Operator topic decks and hidden HSK rows have no owner. A learner deck
    sets owner so two people can use the same situation title.
    """

    name = models.CharField(max_length=100)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="owned_categories",
    )
    words = models.ManyToManyField(
        Word,
        through="WordCategory",
        related_name="categories",
        blank=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name"],
                condition=models.Q(owner__isnull=False),
                name="uniq_category_owner_name",
            ),
            models.UniqueConstraint(
                fields=["name"],
                condition=models.Q(owner__isnull=True),
                name="uniq_category_name_unowned",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class WordCategory(models.Model):
    """Join table between words and categories (decks)."""

    word = models.ForeignKey(Word, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)

    class Meta:
        db_table = "word_category"
        constraints = [
            models.UniqueConstraint(
                fields=["word", "category"],
                name="uniq_word_category",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.category_id}:{self.word_id}"
