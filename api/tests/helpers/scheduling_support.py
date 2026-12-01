from __future__ import annotations

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import UserWord
from api.services.accounts import apply_login_email

User = get_user_model()


def _csrf_headers(client: APIClient) -> dict[str, str]:
    from api.tests.helpers.auth import csrf_headers

    return csrf_headers(client)


def _make_user(*, email: str, password: str = "s3cret") -> User:
    user = User(username=email, email=email)
    apply_login_email(user, email)
    user.set_password(password)
    user.save()
    return user


def _login(client: APIClient, user: User, password: str = "s3cret") -> dict[str, str]:
    headers = _csrf_headers(client)
    response = client.post(
        reverse("auth-login"),
        {"email": user.email, "password": password},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_200_OK
    return _csrf_headers(client)


def _prefer_zh_to_en(modes: tuple[str, ...]) -> str:
    if UserWord.Mode.ZH_TO_EN in modes:
        return UserWord.Mode.ZH_TO_EN
    return modes[0]


def _prefer_en_to_zh(modes: tuple[str, ...]) -> str:
    if UserWord.Mode.EN_TO_ZH in modes:
        return UserWord.Mode.EN_TO_ZH
    return modes[0]
