import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.services.accounts import normalize_login_email
from api.tests.helpers.auth_roundtrip import run_login_logout_me_roundtrip
from api.tests.helpers.auth_support import _csrf_headers

User = get_user_model()


def test_normalize_login_email() -> None:
    assert normalize_login_email("  A@B.com ") == "a@b.com"


@pytest.mark.django_db
def test_login_validation_errors_use_field_keys(client: APIClient) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-login"),
        {"email": "not-an-email", "password": "whatever"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    body = response.json()
    assert "email" in body
    assert "detail" not in body


def test_login_logout_and_me_roundtrip(client: APIClient, user: User) -> None:
    run_login_logout_me_roundtrip(client)


@pytest.mark.django_db
def test_proficiency_level_requires_authentication(client: APIClient) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-proficiency-level"),
        {"proficiency_level": "novice"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_proficiency_level_rejects_unknown_value(client: APIClient, user: User) -> None:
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
        {"proficiency_level": "distinguished"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "proficiency_level" in response.json()
