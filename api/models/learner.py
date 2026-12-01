from django.conf import settings
from django.db import models

PROFICIENCY_MAX_LENGTH = 20


class Learner(models.Model):
    """Per-user learner state."""

    class ProficiencyLevel(models.TextChoices):  # noqa: WPS431
        NOVICE = "novice", "Novice"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"
        EXPERT = "expert", "Expert"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learner",
    )
    proficiency_level = models.CharField(
        max_length=PROFICIENCY_MAX_LENGTH,
        choices=ProficiencyLevel.choices,
        null=True,
        blank=True,
    )

    def __str__(self) -> str:
        level = self.proficiency_level or "unset"
        return f"{self.user_id}:{level}"


class LearnerScore(models.Model):
    """Learner score for one calendar day when practice was recorded.

    Rows exist only on dates a deck completion was posted. ``starting_score`` is
    the previous row's score minus daily decay across the gap; ``score`` grows as
    more decks finish that same day.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learner_scores",
    )
    date = models.DateField()
    starting_score = models.DecimalField(max_digits=8, decimal_places=2)
    score = models.DecimalField(max_digits=8, decimal_places=2)
    # Applied deck completions for this day: [{"client_id": str, "points": number}, ...]
    completions = models.JSONField(default=list, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                name="uniq_learnerscore_user_date",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "date"]),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}:{self.date}:{self.score}"
