from rest_framework import serializers

from api.serializers.difficulties import ordered_known_difficulties

DECK_SIZE_MIN = 20
DECK_SIZE_MAX = 80
CLIENT_ID_MAX_LENGTH = 64


class BuildDeckSerializer(serializers.Serializer):
    prompt = serializers.CharField(allow_blank=False)
    size = serializers.IntegerField()

    def validate_size(self, value: int) -> int:
        if value < DECK_SIZE_MIN or value > DECK_SIZE_MAX:
            raise serializers.ValidationError("Size must be from 20 through 80.")
        return value


class DeckCompletionSerializer(serializers.Serializer):
    difficulties = serializers.ListField(
        child=serializers.CharField(),
        allow_empty=False,
    )
    client_id = serializers.CharField(max_length=CLIENT_ID_MAX_LENGTH, trim_whitespace=True)

    def validate_difficulties(self, value: list[str]) -> list[str]:
        return ordered_known_difficulties(value)

    def validate_client_id(self, value: str) -> str:
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value


class LearnerScoreQuerySerializer(serializers.Serializer):
    days = serializers.IntegerField(required=False, min_value=1)
