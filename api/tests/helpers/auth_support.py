from django.contrib.auth import get_user_model

from api.services.accounts import apply_login_email

User = get_user_model()


def _make_user(*, email: str, password: str) -> User:
    user = User(username=email, email=email)
    apply_login_email(user, email)
    user.set_password(password)
    user.save()
    return user


def _csrf_headers(client):
    from api.tests.helpers.auth import csrf_headers

    return csrf_headers(client)
