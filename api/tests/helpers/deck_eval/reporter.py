from __future__ import annotations

import pytest
from django.conf import settings

from api.tests.helpers.deck_eval.scenario import board
from api.tests.helpers.deck_eval.scoreboard import write_scoreboard


def live_marker(reason: str):
    missing = not settings.OPENROUTER_API_KEY.strip()
    return pytest.mark.skipif(missing, reason=reason)


live = live_marker("Set OPENROUTER_API_KEY, then: uv run pytest -m deck_eval")


class DeckEvalReporter:
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):  # noqa: WPS110
        outcome = yield
        report = outcome.get_result()
        _apply_report(item, call, report)

    @pytest.hookimpl(trylast=True)
    def pytest_unconfigure(self, config):
        reporter = config.pluginmanager.get_plugin("terminalreporter")
        if reporter is None or not board.rows:
            return
        write_scoreboard(reporter)


def _apply_report(test_item, call, report) -> None:
    if report.when != "call" or test_item.get_closest_marker("deck_eval") is None:
        return
    pending = board.pending()
    if pending is None:
        return
    pending.passed = report.passed
    if report.failed and call.excinfo is not None:
        pending.failure = _failure_summary(call.excinfo.value)


def _failure_summary(error: BaseException) -> str:
    message = str(error).strip()
    if message:
        return message.splitlines()[0]
    return type(error).__name__
