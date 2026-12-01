from __future__ import annotations

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Learner
from api.services.accounts import apply_login_email

User = get_user_model()


def make_user(
    *,
    email: str,
    password: str,
    with_learner: bool = False,
) -> User:
    user = User(username=email, email=email)
    apply_login_email(user, email)
    user.set_password(password)
    user.save()
    if with_learner:
        Learner.objects.create(user=user, proficiency_level=Learner.ProficiencyLevel.NOVICE)
    return user


def csrf_headers(client: APIClient) -> dict[str, str]:
    response = client.get(reverse("auth-me"))
    assert response.status_code == status.HTTP_200_OK
    return {"HTTP_X_CSRFTOKEN": client.cookies["csrftoken"].value}


def login(client: APIClient, user: User, password: str) -> dict[str, str]:
    headers = csrf_headers(client)
    response = client.post(
        reverse("auth-login"),
        {"email": user.email, "password": password},
        format="json",
        **headers,
    )
    assert response.status_code == status.HTTP_200_OK
    return csrf_headers(client)


def csrf_client() -> APIClient:
    return APIClient(enforce_csrf_checks=True)
