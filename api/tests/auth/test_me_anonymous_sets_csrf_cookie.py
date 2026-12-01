import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.services.accounts import apply_login_email
from api.tests.helpers.auth_support import _csrf_headers

User = get_user_model()


@pytest.mark.django_db
def test_me_anonymous_sets_csrf_cookie(client: APIClient) -> None:
    response = client.get(reverse("auth-me"))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "authenticated": False,
        "email": None,
        "proficiency_level": None,
    }
    assert "csrftoken" in client.cookies


@pytest.mark.django_db
def test_login_rejects_bad_credentials_without_field_hints(client: APIClient, user: User) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-login"),
        {"email": "alice@example.com", "password": "wrong"},
        format="json",
        **headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    body = response.json()
    assert body == {"detail": "Invalid email or password."}
    assert "email" not in body
    assert "password" not in body


@pytest.mark.django_db
def test_login_is_case_insensitive_for_email(client: APIClient, user: User) -> None:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-login"),
        {"email": "Alice@Example.com", "password": "s3cret-alice"},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "authenticated": True,
        "email": "alice@example.com",
        "proficiency_level": None,
    }


@pytest.mark.django_db
def test_apply_login_email_dual_writes_and_lowercases(db) -> None:
    user = User()
    assert apply_login_email(user, "Carol@Example.com") == "carol@example.com"
    assert user.username == "carol@example.com"
    assert user.email == "carol@example.com"


def test_apply_login_email_rejects_non_email() -> None:
    with pytest.raises(ValidationError):
        apply_login_email(User(), "not-an-email")
