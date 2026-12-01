from __future__ import annotations

from django.urls import reverse


def rate(client, progress, grade, rated_at) -> None:
    response = client.post(
        reverse("ratings-create"),
        {
            "word_id": progress.word_id,
            "grade": grade,
            "last_practiced_at": rated_at.isoformat(),
        },
        format="json",
    )
    assert response.status_code == 200


def undo(client, progress, rated_at, previous):
    return client.post(
        reverse("ratings-undo"),
        {
            "word_id": progress.word_id,
            "last_practiced_at": rated_at.isoformat(),
            "previous": {
                "easy_streak": previous.easy_streak,
                "easy_count": previous.easy_count,
                "due_on": previous.due_on.isoformat() if previous.due_on else None,
                "last_practiced_at": (
                    previous.last_practiced_at.isoformat() if previous.last_practiced_at else None
                ),
            },
        },
        format="json",
    )
