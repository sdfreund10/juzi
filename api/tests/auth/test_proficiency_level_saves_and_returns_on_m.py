import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory

from api.models import Learner, UserWord, Word
from api.tests.helpers.auth_support import _csrf_headers

User = get_user_model()


@api_view(["GET"])
def _anonymous_probe(request):
    return Response({"ok": True})


@pytest.mark.django_db
def test_proficiency_level_saves_and_returns_on_me(client: APIClient, user: User) -> None:
    Word.objects.create(
        chinese="學",
        simplified="学",
        pinyin="xué",
        english_basic="study",
    )
    headers = _csrf_headers(client)
    client.post(
        reverse("auth-login"),
        {"email": "alice@example.com", "password": "s3cret-alice"},
        format="json",
        **headers,
    )
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-proficiency-level"),
        {"proficiency_level": "expert"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "authenticated": True,
        "email": "alice@example.com",
        "proficiency_level": "expert",
    }
    assert Learner.objects.get(user=user).proficiency_level == Learner.ProficiencyLevel.EXPERT
    assert not UserWord.objects.filter(user=user).exists()

    me_response = client.get(reverse("auth-me"))
    assert me_response.json()["proficiency_level"] == "expert"


@pytest.mark.django_db
def test_logout_requires_authentication(client: APIClient) -> None:
    headers = _csrf_headers(client)
    response = client.post(reverse("auth-logout"), format="json", **headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_default_permission_rejects_anonymous() -> None:
    """Future study endpoints inherit IsAuthenticated and must reject anonymous callers."""
    factory = APIRequestFactory()
    request = factory.get("/probe/")
    response = _anonymous_probe(request)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_userword_fk_isolates_rows_per_user(user: User, other_user: User) -> None:
    """Model-level FK isolation only; API queryset scoping lands with deck endpoints."""
    word = Word.objects.create(
        chinese="字",
        simplified="字",
        pinyin="zì",
        english_basic="character",
    )
    UserWord.objects.create(user=user, word=word)
    UserWord.objects.create(user=other_user, word=word)

    assert UserWord.objects.filter(user=user).count() == 1
    assert UserWord.objects.filter(user=other_user).count() == 1
    assert UserWord.objects.filter(user=user).get().user_id == user.id
