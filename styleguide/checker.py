"""Flake8 local plugin for juzi project rules.

JUZ001 flags a boolean or mode parameter that selects a path inside the function.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from typing import ClassVar


class JuziChecker(ast.NodeVisitor):
    """AST checker for project-specific bans (prefix JUZ)."""

    name: ClassVar[str] = "juzi-styleguide"
    version: ClassVar[str] = "0.1.0"

    def __init__(self, tree: ast.AST) -> None:
        self._tree = tree
        self._findings: list[tuple[int, int, str]] = []

    def run(self) -> Iterator[tuple[int, int, str, type[JuziChecker]]]:
        self.visit(self._tree)
        for line, column, message in self._findings:
            yield line, column, message, type(self)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record_flag_parameters(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record_flag_parameters(node)
        self.generic_visit(node)

    def _record_flag_parameters(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> None:
        for argument in _flag_or_mode_arguments(node.args):
            if _switches_behavior(argument.arg, node.body):
                message = (
                    f"JUZ001 flag or mode parameter '{argument.arg}' changes what the function does"
                )
                self._findings.append((argument.lineno, argument.col_offset, message))


def _flag_or_mode_arguments(arguments: ast.arguments) -> list[ast.arg]:
    return [
        argument
        for argument, default in _parameters_with_defaults(arguments)
        if _is_flag_or_mode(argument, default)
    ]


def _parameters_with_defaults(
    arguments: ast.arguments,
) -> list[tuple[ast.arg, ast.expr | None]]:
    positional = [*arguments.posonlyargs, *arguments.args]
    omitted_defaults = len(positional) - len(arguments.defaults)
    positional_defaults: list[ast.expr | None] = [
        *([None] * omitted_defaults),
        *arguments.defaults,
    ]
    return [
        *zip(positional, positional_defaults, strict=True),
        *zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True),
    ]


def _is_flag_or_mode(argument: ast.arg, default: ast.expr | None) -> bool:
    if argument.arg == "mode" or argument.arg.endswith("_mode"):
        return True
    if _is_bool_annotation(argument.annotation):
        return True
    return isinstance(default, ast.Constant) and isinstance(default.value, bool)


def _is_bool_annotation(annotation: ast.expr | None) -> bool:
    if isinstance(annotation, ast.Name):
        return annotation.id == "bool"
    if isinstance(annotation, ast.Constant):
        return annotation.value == "bool"
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        return _is_bool_annotation(annotation.left) or _is_bool_annotation(annotation.right)
    if isinstance(annotation, ast.Subscript):
        return _slice_includes_bool(annotation.slice)
    return False


def _slice_includes_bool(slice_node: ast.expr) -> bool:
    if isinstance(slice_node, ast.Tuple):
        return any(_is_bool_annotation(element) for element in slice_node.elts)
    return _is_bool_annotation(slice_node)


def _switches_behavior(name: str, body: list[ast.stmt]) -> bool:
    visitor = _BehaviorSwitchVisitor(name)
    for statement in body:
        visitor.visit(statement)
    return visitor.switches


class _BehaviorSwitchVisitor(ast.NodeVisitor):
    """Note an if, match, or conditional expression that reads a parameter."""

    def __init__(self, name: str) -> None:
        self._name = name
        self.switches = False

    def visit(self, node: ast.AST) -> None:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda | ast.ClassDef):
            return
        if _branch_reads_name(node, self._name):
            self.switches = True
        super().visit(node)


def _branch_reads_name(node: ast.AST, name: str) -> bool:
    if isinstance(node, ast.If | ast.IfExp):
        return _reads_name(node.test, name)
    if isinstance(node, ast.Match):
        return _reads_name(node.subject, name)
    return False


def _reads_name(expression: ast.expr, name: str) -> bool:
    return any(
        isinstance(node, ast.Name) and node.id == name and isinstance(node.ctx, ast.Load)
        for node in ast.walk(expression)
    )
