"""Flake8 local plugin for juzi project rules.

New bans from AGENTS.md land here as JUZ codes. The promote-lint skill adds
visit methods; this module starts with no rules so the suite is ready.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from typing import ClassVar


class JuziChecker:
    """AST checker for project-specific bans (prefix JUZ)."""

    name: ClassVar[str] = "juzi-styleguide"
    version: ClassVar[str] = "0.1.0"

    def __init__(self, tree: ast.AST) -> None:
        self._tree = tree

    def run(self) -> Iterator[tuple[int, int, str, type]]:
        # No project rules yet. promote-lint adds visit_* checks here.
        return iter(())
