from __future__ import annotations

from django.contrib.auth.models import Permission, User


def create_superuser(
    email: str = "admin@test.com",
    password: str = "local-test-password",
) -> User:
    return User.objects.create_superuser(email, email, password)


def staff_with_word_view(
    email: str = "viewer@test.com",
    password: str = "local-test-password",
) -> User:
    user = User.objects.create_user(email, email, password, is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="view_word"))
    return user


def staff_with_word_change(
    email: str = "editor@test.com",
    password: str = "local-test-password",
) -> User:
    user = User.objects.create_user(email, email, password, is_staff=True)
    user.user_permissions.add(
        Permission.objects.get(codename="view_word"),
        Permission.objects.get(codename="change_word"),
    )
    return user


def staff_without_word_perms(
    email: str = "staff@test.com",
    password: str = "local-test-password",
) -> User:
    return User.objects.create_user(email, email, password, is_staff=True)
