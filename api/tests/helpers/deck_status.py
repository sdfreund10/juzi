from __future__ import annotations

from rest_framework import status

from api.models import WordCategory


def assert_unprocessable(response) -> None:
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def assert_unavailable_detail(response) -> None:
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {"detail": "Could not build a deck. Try again."}


def assert_no_memberships() -> None:
    assert WordCategory.objects.count() == 0
