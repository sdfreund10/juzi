import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from api.tests.helpers.seed_users_asserts import assert_admin_account, assert_agent_account


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_users_creates_dev_accounts() -> None:
    call_command("seed_users")
    assert_admin_account(User.objects.get(username="admin@test.com"))
    assert_agent_account(User.objects.get(username="ux-agent@test.com"))


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_users_is_idempotent_and_resets_password() -> None:
    call_command("seed_users")
    admin = User.objects.get(username="admin@test.com")
    admin.set_password("changed")
    admin.save()

    call_command("seed_users")

    admin.refresh_from_db()
    assert admin.check_password("learnchinese")
    assert User.objects.filter(email__in=["admin@test.com", "ux-agent@test.com"]).count() == 2


@pytest.mark.django_db
@override_settings(DEBUG=False)
def test_seed_users_refuses_when_not_debug() -> None:
    with pytest.raises(CommandError, match="DJANGO_DEBUG"):
        call_command("seed_users")

    assert User.objects.count() == 0
