from rest_framework import serializers

from api.models import Word
from api.serializers.difficulties import ordered_known_difficulties
from api.services.scheduling import KNOWN_GRADES


class CreateSessionSerializer(serializers.Serializer):
    category_id = serializers.IntegerField(min_value=1)
    difficulties = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )

    def validate_difficulties(self, value: list[str]) -> list[str]:
        return ordered_known_difficulties(value)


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
