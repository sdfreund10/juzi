---
name: promote-lint
description: >-
  Turn a syntax rule already written in AGENTS.md into a non-blocking lint
  warning: a JUZ flake8 check for Python, or an ESLint warn rule for TypeScript.
  Prefer recently added guidance, but older unenforced rules are fair game.
  Use when the user asks to promote an AGENTS.md rule to a linter, or when the
  lint automation runs after AGENTS.md changes on main.
disable-model-invocation: true
---

# Promote Lint

Implement one non-blocking lint for a syntax pattern already stated in
`AGENTS.md`. Open a pull request with the lint and its tests. Leave product code
and `AGENTS.md` unchanged.

## Hard rules

- Act only on a rule already written in `AGENTS.md`.
- Act only when the rule is a syntax pattern: a forbidden import, call, name, or
  equivalent AST shape.
- Leave product notes, architecture notes, and scheduling/product behavior alone.
- Do **not** edit `AGENTS.md` or `.agents/Memories.md`. A lint PR that touches
  `AGENTS.md` would re-trigger the lint automation.
- Do **not** edit product source to clear existing hits.
- Do **not** add the ban to Ruff, and do not add a visitor inside
  `wemake-python-styleguide`.
- If the warning already exists, stop and say so.
- Ship tests for the new check in the same PR (see below).
- One pull request per run.

## Workflow

1. **Scan `AGENTS.md` Project guidance (especially Code)** for syntax bans that
   are not yet enforced. Skip Principles, Non-negotiables, Autonomy, and reply
   guidance. Prefer a recently added or strengthened bullet when several
   candidates exist; older unenforced guidance is still eligible so coverage
   grows over time.
2. **Pick one** clearest candidate. Prefer a concrete forbidden import or call.
3. **Search** for an existing check:
   - Python: `JUZ` codes in `styleguide/`, and WPS/`TID` coverage already in
     `.flake8` / Ruff.
   - TypeScript: rules in `frontend/eslint.config.js`.
4. **Implement** the lint (see below). Keep severity non-blocking.
5. **Add tests** that prove the check fires on a minimal violating snippet and
   stays quiet on a clean snippet. Do not rewrite product files to clear hits.
6. **Count current hits** with the project lint command. Do not fix them.
7. **Open a PR** whose body lists the `AGENTS.md` rule, the new check id, the
   hit count, and what the tests cover so a noisy ban can be declined.

## Python

Add a `JUZ` check to `styleguide/checker.py` (flake8 local plugin). Prefer a
`visit_*` on the AST. Register the message with a new `JUZxxx` code. Keep
`flake8 --select=WPS,JUZ` as the full-repo CI hard gate.

Do not put project bans in Ruff `select`. Ruff remains the hard gate for its
existing codes only.

Tests: add a focused pytest module (for example under `styleguide/tests/` or
`api/tests/` only if that is where similar tooling tests already live) that runs
the checker on small in-memory or fixture snippets and asserts the `JUZ` code
appears or does not.

## TypeScript

Add a warn-level rule in `frontend/eslint.config.js`. Prefer
`no-restricted-syntax` selectors, or a small local plugin if a selector is not
enough. Do not pass `--max-warnings 0`. Do not turn existing recommended plugin
rules into errors.

Tests: add a small Vitest (or ESLint RuleTester) case that lints fixture source
strings and asserts the new rule reports on the bad case and not on the good
case.

## Report

Summarize: rule quoted from `AGENTS.md`, check id, hit count, tests added, PR
URL. If no syntax candidate existed, say so and stop without a PR.
