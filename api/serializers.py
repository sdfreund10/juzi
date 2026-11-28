from rest_framework import serializers

from api.models import Learner, Word
from api.services.difficulty import KNOWN_DIFFICULTIES
from api.services.scheduling import KNOWN_GRADES


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False, style={"input_type": "password"})

    def validate_email(self, value: str) -> str:
        # Store/lookup emails in lowercase so unique=True is case-safe.
        return value.strip().lower()


class ProficiencyLevelSerializer(serializers.Serializer):
    proficiency_level = serializers.ChoiceField(choices=Learner.ProficiencyLevel.choices)


class BuildDeckSerializer(serializers.Serializer):
    prompt = serializers.CharField(allow_blank=False)
    size = serializers.IntegerField()

    def validate_size(self, value: int) -> int:
        if value < 20 or value > 80:
            raise serializers.ValidationError("Size must be from 20 through 80.")
        return value


class CreateSessionSerializer(serializers.Serializer):
    category_id = serializers.IntegerField(min_value=1)
    difficulties = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )

    def validate_difficulties(self, value: list[str]) -> list[str]:
        unknown = [item for item in value if item not in KNOWN_DIFFICULTIES]
        if unknown:
            raise serializers.ValidationError(
                f"Unknown difficulty values: {', '.join(sorted(set(unknown)))}."
            )
        # Preserve order, drop duplicates.
        seen: set[str] = set()
        ordered: list[str] = []
        for item in value:
            if item not in seen:
                seen.add(item)
                ordered.append(item)
        return ordered


class RateCardSerializer(serializers.Serializer):
    word_id = serializers.IntegerField(min_value=1)
    grade = serializers.CharField()
    last_practiced_at = serializers.DateTimeField()

    def validate_grade(self, value: str) -> str:
        grade = value.strip().lower()
        if grade not in KNOWN_GRADES:
            raise serializers.ValidationError(f"Unknown grade: {value}. Expected hard or easy.")
        return grade


class UserWordProgressSerializer(serializers.Serializer):
    easy_streak = serializers.IntegerField(min_value=0)
    easy_count = serializers.IntegerField(min_value=0)
    due_on = serializers.DateField(allow_null=True)
    last_practiced_at = serializers.DateTimeField(allow_null=True)


class UndoRatingSerializer(serializers.Serializer):
    word_id = serializers.IntegerField(min_value=1)
    last_practiced_at = serializers.DateTimeField()
    previous = UserWordProgressSerializer()


class FlagWordSerializer(serializers.Serializer):
    word_id = serializers.IntegerField(min_value=1)
    reason = serializers.ChoiceField(choices=Word.FlagReason.choices)


class DeckCompletionSerializer(serializers.Serializer):
    difficulties = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )
    client_id = serializers.CharField(max_length=64, trim_whitespace=True)

    def validate_difficulties(self, value: list[str]) -> list[str]:
        unknown = [item for item in value if item not in KNOWN_DIFFICULTIES]
        if unknown:
            raise serializers.ValidationError(
                f"Unknown difficulty values: {', '.join(sorted(set(unknown)))}."
            )
        seen: set[str] = set()
        ordered: list[str] = []
        for item in value:
            if item not in seen:
                seen.add(item)
                ordered.append(item)
        return ordered

    def validate_client_id(self, value: str) -> str:
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value


class LearnerScoreQuerySerializer(serializers.Serializer):
    days = serializers.IntegerField(required=False, min_value=1)
