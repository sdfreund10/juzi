import ast

from styleguide.checker import JuziChecker


def _findings(source: str) -> list[tuple[int, int, str]]:
    tree = ast.parse(source)
    return [(line, column, message) for line, column, message, _checker in JuziChecker(tree).run()]


def test_bool_parameter_that_branches_is_flagged() -> None:
    findings = _findings("def save(commit=True):\n    if commit:\n        write()\n")

    assert findings == [
        (1, 9, "JUZ001 flag or mode parameter 'commit' changes what the function does"),
    ]


def test_mode_parameter_that_branches_is_flagged() -> None:
    findings = _findings(
        "def render(study_mode: str):\n    if study_mode == 'read':\n        show()\n"
    )

    assert len(findings) == 1
    assert findings[0][2].startswith("JUZ001 flag or mode parameter 'study_mode'")


def test_bool_parameter_passed_through_is_allowed() -> None:
    findings = _findings("def save(commit: bool = True):\n    write(commit=commit)\n")

    assert findings == []


def test_ordinary_parameter_used_as_a_condition_is_allowed() -> None:
    findings = _findings("def save(items):\n    if items:\n        write()\n")

    assert findings == []


def test_nested_function_reports_its_own_flag_parameter() -> None:
    findings = _findings(
        "def outer(items):\n"
        "    def inner(commit=True):\n"
        "        if commit:\n"
        "            write()\n"
        "    return inner\n"
    )

    assert findings == [
        (2, 14, "JUZ001 flag or mode parameter 'commit' changes what the function does"),
    ]
