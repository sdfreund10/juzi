"""Shared fixtures and literals for catalog CLI tests."""

from __future__ import annotations

import stat
from pathlib import Path

from django.contrib.auth import get_user_model

ROOT = Path(__file__).resolve().parents[3]
User = get_user_model()

_BIN = "bin"
_WORK = "work"
_HTTP = "http"
_ENV_NAME = "env"
_GZIP_NAME = "catalog.sql.gz"
_LOVE = "愛"
_PINYIN = "ài"
_TEA = "茶"
_KEEP = "留"
_TOPIC = "Shared topic"
_PRIVATE = "private-deck-not-in-dump"
_FLAGGER = "flagger@test.com"
_STOPPED = "Stopped. No changes were made."
_HOST = "127.0.0.1"
_KEEP_EN = "keep"
_KEEP_PINYIN = "liú"
_PASSWORD = "super-secret-password"
_REMOTE_HOST = "db.example.com"
_OUTPUT = "-o"
_NOT_LOCAL = "not local"
_REPLACE = "This replaces the shared catalog. Refuses if owned categories exist."
_OWNED = "owned categories already exist"
_FILL_LOVE = 0.25
_NL = chr(10)
_CONFIRM = f"yes{_NL}"
_DENY = f"no{_NL}"
_SHOUT = f"YES{_NL}"
_SHORT = f"y{_NL}"
_ANSWERS = (_DENY, _SHOUT, _SHORT, _NL, None)
_OWNER_MODE = stat.S_IRWXU
_GROUP_MODE = stat.S_IRGRP | stat.S_IXGRP
_OTHER_MODE = stat.S_IROTH | stat.S_IXOTH
_EXEC_MODE = _OWNER_MODE | _GROUP_MODE | _OTHER_MODE
_FAKE_PSQL = """#!/usr/bin/env bash
echo invoked >> "${PSQL_LOG:?}"
exit 99
"""
_TAB = chr(9)
_SLASH = chr(92)
_SPECIAL_ENGLISH = f"love{_TAB}line{_NL}back{_SLASH}slash and {_SLASH}."
_SPECIAL_SOURCE = f"{_LOVE}{_NL}ài{_SLASH}end"
