from __future__ import annotations

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.tests.helpers.auth_support import _csrf_headers


def _authenticated_payload() -> dict:
    return {
        "authenticated": True,
        "email": "alice@example.com",
        "proficiency_level": None,
    }


def _anonymous_payload() -> dict:
    return {
        "authenticated": False,
        "email": None,
        "proficiency_level": None,
    }


def assert_authenticated_me(response, email: str) -> None:
    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["authenticated"] is True
    assert body["email"] == email


def run_login_logout_me_roundtrip(client: APIClient) -> None:
    headers = _csrf_headers(client)
    login_response = client.post(
        reverse("auth-login"),
        {"email": "alice@example.com", "password": "s3cret-alice"},
        format="json",
        **headers,
    )
    assert login_response.status_code == status.HTTP_200_OK
    assert login_response.json() == _authenticated_payload()
    _assert_me(client, _authenticated_payload())
    _assert_logout(client)


def _assert_me(client: APIClient, expected: dict) -> None:
    me_response = client.get(reverse("auth-me"))
    assert me_response.status_code == status.HTTP_200_OK
    assert me_response.json() == expected


def _assert_logout(client: APIClient) -> None:
    headers = _csrf_headers(client)
    logout_response = client.post(reverse("auth-logout"), format="json", **headers)
    assert logout_response.status_code == status.HTTP_200_OK
    assert logout_response.json() == _anonymous_payload()
    me_after = client.get(reverse("auth-me"))
    assert me_after.json() == _anonymous_payload()
