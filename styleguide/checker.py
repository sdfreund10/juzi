"""Flake8 local plugin for juzi project rules."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path
from typing import ClassVar

_OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"

_JUZ001_URL = (
    "JUZ001 Import OPENROUTER_URL from api.services.openrouter "
    "instead of hardcoding the OpenRouter chat URL"
)
_JUZ001_SCHEMA = (
    "JUZ001 Use strict_json_schema from api.services.openrouter "
    "instead of hand-wrapping json_schema"
)
_JUZ001_CONTENT = (
    "JUZ001 Use parse_chat_json from api.services.openrouter "
    "instead of indexing choices[0]['message']['content']"
)
_JUZ002_POST = (
    "JUZ002 Use post_json from api.services.openrouter "
    "instead of calling requests.post directly in api/"
)

_CHAT_CONTENT_STEPS: tuple[object, ...] = ("content", "message", 0, "choices")


def _normalized_parts(filename: str) -> tuple[str, ...]:
    return Path(filename).parts


def _contains_segment_chain(parts: tuple[str, ...], chain: tuple[str, ...]) -> bool:
    span = len(chain)
    return any(parts[index : index + span] == chain for index in range(len(parts) - span + 1))


def _is_exempt_from_openrouter_rules(parts: tuple[str, ...]) -> bool:
    return (
        _contains_segment_chain(parts, ("api", "services", "openrouter"))
        or _contains_segment_chain(parts, ("api", "tests"))
        or _contains_segment_chain(parts, ("styleguide",))
    )


def _is_api_app_file(parts: tuple[str, ...]) -> bool:
    return "api" in parts and not _is_exempt_from_openrouter_rules(parts)


def _matches_chat_content_chain(node: ast.Subscript) -> bool:
    current: ast.expr = node
    for expected in _CHAT_CONTENT_STEPS:
        if not isinstance(current, ast.Subscript):
            return False
        if not isinstance(current.slice, ast.Constant):
            return False
        value = current.slice.value
        if isinstance(expected, int) and isinstance(value, bool):
            return False
        if value != expected:
            return False
        current = current.value
    return True


class _OpenRouterVisitor(ast.NodeVisitor):
    def __init__(self, *, check_requests_post: bool) -> None:
        self._check_requests_post = check_requests_post
        self.errors: list[tuple[int, int, str]] = []

    def visit_Constant(self, node: ast.Constant) -> None:
        if node.value == _OPENROUTER_CHAT_URL:
            self.errors.append((node.lineno, node.col_offset, _JUZ001_URL))
        self.generic_visit(node)

    def visit_Dict(self, node: ast.Dict) -> None:
        if any(isinstance(key, ast.Constant) and key.value == "json_schema" for key in node.keys):
            self.errors.append((node.lineno, node.col_offset, _JUZ001_SCHEMA))
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if _matches_chat_content_chain(node):
            self.errors.append((node.lineno, node.col_offset, _JUZ001_CONTENT))
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if (
            self._check_requests_post
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "post"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "requests"
        ):
            self.errors.append((node.lineno, node.col_offset, _JUZ002_POST))
        self.generic_visit(node)


class JuziChecker:
    """AST checker for project-specific bans (prefix JUZ)."""

    name: ClassVar[str] = "juzi-styleguide"
    version: ClassVar[str] = "0.1.0"

    def __init__(self, tree: ast.AST, filename: str = "<unknown>") -> None:
        self._tree = tree
        self._filename = filename

    def run(self) -> Iterator[tuple[int, int, str, type]]:
        parts = _normalized_parts(self._filename)
        if _is_exempt_from_openrouter_rules(parts):
            return
        visitor = _OpenRouterVisitor(check_requests_post=_is_api_app_file(parts))
        visitor.visit(self._tree)
        for line, col, message in visitor.errors:
            yield (line, col, message, type(self))
