from __future__ import annotations

from django.contrib.auth.models import User


def assert_admin_account(admin: User) -> None:
    assert admin.email == "admin@test.com"
    assert admin.check_password("learnchinese")
    assert admin.is_staff
    assert admin.is_superuser
    assert admin.is_active


def assert_agent_account(agent: User) -> None:
    assert agent.email == "ux-agent@test.com"
    assert agent.check_password("testingbot")
    assert not agent.is_staff
    assert not agent.is_superuser
    assert agent.is_active
