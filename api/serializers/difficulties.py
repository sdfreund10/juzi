from rest_framework import serializers

from api.services.difficulty import KNOWN_DIFFICULTIES


def ordered_known_difficulties(value: list[str]) -> list[str]:
    unknown = [entry for entry in value if entry not in KNOWN_DIFFICULTIES]
    if unknown:
        labels = ", ".join(sorted(set(unknown)))
        raise serializers.ValidationError(f"Unknown difficulty values: {labels}.")
    # Preserve order, drop duplicates.
    seen: set[str] = set()
    ordered: list[str] = []
    for entry in value:
        if entry not in seen:
            seen.add(entry)
            ordered.append(entry)
    return ordered
