# Working Guidelines

Principles, non-negotiables, autonomy, and reply guidance below are adapted
from [pstack poteto-mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md).
Juzi product and stack rules stay under **Project guidance**.

## Principles

Use these named principles when they apply. The one-liners here are the full
local guidance (no separate leaf skills in this repo).

**Core**

- **Laziness Protocol.** Refactoring, sizing a diff, or tempted to add abstractions, layers, or signal threading. Bias to deletion and the smallest change that solves the problem.
- **Foundational Thinking.** Before writing logic: core types and data structures, scaffold-vs-feature sequencing, what concurrent actors share.
- **Redesign from First Principles.** Integrating a new requirement into an existing design. Redesign as if it had been foundational from day one.
- **Attack the Premise.** Two or more fixes that share one premise have failed the same gate. Write the premise down and test it directly before you write another fix that assumes it.
- **Subtract Before You Add.** Sequencing an addition, refactor, or rewrite. Remove dead weight first, then build on the simpler base.
- **Minimize Reader Load.** Reviewing or shaping code that's hard to trace. Count layers and hidden state, collapse one-caller wrappers, shrink mutable scope.
- **Outcome-Oriented Execution.** Planned rewrites and migrations with explicit phase boundaries. Converge on the target architecture, don't preserve throwaway compatibility states.
- **Experience First.** Product, UX, or feature-scope tradeoffs. Choose user delight over implementation convenience.
- **Exhaust the Design Space.** A novel interaction or architectural decision with no precedent. Build 2-3 competing prototypes and compare before committing.
- **Build the Lever.** Any non-trivial work. Build the tool that does or proves it (codemod, script, generator), not by hand. The tool is the artifact a reviewer reruns.

**Architecture**

- **Model the Domain.** Writing stateful logic, or code that branches a lot or repeats a shape assumption across files. Encode the domain in a structure (state machine, typed model, table or registry, reducer, boundary, the right collection) instead of scattered conditionals.
- **Boundary Discipline.** Wiring validation, error handling, or framework adapters. Guards at system boundaries, trust internal types, keep business logic pure.
- **Type System Discipline.** Designing types or a signature in any typed language. Make illegal states unrepresentable, brand primitives, parse external data at boundaries.
- **Make Operations Idempotent.** Designing commands, lifecycle steps, or loops that run amid crashes and retries. Converge to the same end state.
- **Migrate Callers Then Delete Legacy APIs.** Introducing a new internal API while old callers exist. Migrate and delete in one wave.
- **Separate Before Serializing Shared State.** Concurrent actors might write the same file, branch, key, or object. Eliminate the sharing first.

**Verification**

- **Prove It Works.** After a task, before declaring done. Verify against the real artifact, not a proxy or "it compiles".
- **Fix Root Causes.** Debugging. Trace each symptom back to the first place the system went wrong and fix it there. A guard is a fix only when the state it handles is legitimate.
- **Sequence Work into Verifiable Units.** Multi-step work (sweeps, migrations, runs of similar edits) and how you stack commits and PRs. Break work into small units that each end in a check, verify each before the next, and order delivery so the sequence proves itself.
- **Test Behavior, Not Implementation.** Writing, changing, or keeping a test. Assert what the code's users can observe, so the test fails when that behavior breaks and keeps passing when only the internals change.
- **Explain the Number.** Apply before you measure, and before you trust, report, or act on a number you measured (a speedup, a regression, a throughput, a latency, or an eval result). Find what limits it, and rule out that it measured something other than the work you think.

**Delegation**

- **Guard the Context Window.** Context fills up: large outputs, long files, repeated reads, fan-out planning. Route bulk to subagents, keep summaries in the main thread.
- **Never Block on the Human.** Tempted to ask "should I do X?" on reversible work. Proceed, present the result, let the human course-correct.

**Meta**

- **Encode Lessons in Structure.** You catch yourself writing the same instruction a second time. Encode it as a lint, metadata flag, runtime check, or script instead of more text.

## Non-negotiables

- First message: restate the user's goal and the smallest change that meets it, then proceed. Open each PR `## Why` and final report with the goal.
- When a principle shaped a decision, name that principle and the specific choice it changed.
- Bot review comments: judge each on its merits.
- Prefer the smallest clear change that meets the request. Do not expand scope without a concrete need.

## Autonomy

**Just do it.** Use any MCP tool. Reversible work and external actions (team chat, ticket updates, kicking off evals) proceed without asking.

**Always pause** for irreversible writes: force-push to shared branches, deploys, data deletion, customer messages.

**Session overrides:** "Don't stop" / "going to bed" / "run until done" / "be fully autonomous" → keep going.

**No is an acceptable answer.** Asked whether to do something, invited to add scope, or shown an approach, reply with your real judgment. Decline, push back, or say "this doesn't earn its place" when true. A recommendation is a judgment, not a validation. Agreement is not the default, candor over sycophancy.

## Writing the reply

Write short declarative sentences with no long dash and no colon as a connector. Lead with what changes for the user. Give each claim its evidence or a label (measured, inferred, or guess). Never hand the human a check you could run.

## Project guidance

Repo-specific product, stack, and memory rules follow in the Code / Tests /
Product / Agent Work headings below. Memories promotion automation promotes
reviewed bullets from `.agents/Memories.md` into those headings (matching their
`##` names) and clears them. Skills that treat this file as the style and
product bar (`pr-review`, `promote-lint`, `respond-to-review`) read these rules
here.

## Code

- Let the caller choose the behavior. When functionality has distinct paths, have the caller branch to clearly named methods instead of passing a flag or mode parameter that changes what one method does.
- Start with the expected path. Add edge-case handling and defensive error paths when a real, observed, or required case calls for them; speculative handling adds complexity and makes behavior harder to understand.
- Prefer stock Sentry defaults for this household app, with no custom privacy scrubbing. Define trace sampling in code by environment, not extra environment variables. Limit monitoring docs to the repository and server configuration they require.
- Ship the installable PWA as static files; do not add `vite-plugin-pwa`.
- Screens own their links, loading, session, and category fetch state; do not lift them into `App` or pass navigation callbacks down.
- Toast an API error only for a call that has no error UI on the page.
- Do not copy difficulty bands onto `Category`; derive counts from `DIFFICULTY_HSK_LEVEL_MAP`.
- Name study chrome "session", not "sitting", in component names and aria labels.
- Prefer stock Django admin change-form submit buttons and server-rendered templates; do not add custom admin URLs, views, confirmation templates, or admin JavaScript for word actions.

## Tests

- Stub as little as practical. Prefer exercising real collaborators when that keeps the test clear and focused.
- When a test uses stubbed data, assert how the subject processes that data; do not assert the return value of a stubbed method itself.
- Test app-owned monitoring behavior, such as which API failures are reported and when session timing is recorded. Leave third-party SDK capture, transport, and initialization options untested.
- Do not add parameters, hooks, or other production code only to make a test easier. Adapt the test to the production API with fixtures, the real clock, or mocks in the test.
- When a test checks a random choice among valid options, stub the chooser so it selects from the options the subject supplies. A fixed return value can pass even when that set is wrong.

## Product

- Keep juzi focused on traditional Chinese vocabulary practice in its three established directions: pinyin to English, English to Chinese, and Chinese to English.
- Preserve the private household use case, admin-provisioned accounts, English app chrome, and same-origin session authentication.
- Do not invent product behavior where `PRODUCT.md` marks a decision as undecided. Do not fabricate vocabulary, curriculum, testimonials, or usage claims.
- Keep user-facing copy short, direct, and in English. Chinese belongs in study content.
- Do not add a copy-Chinese button; revealed study-card Chinese is selectable instead.

## Agent Work

- When feedback on product or development work yields a durable lesson, append it to `.agents/Memories.md`. Never add memories to this file.

## Cursor Cloud specific instructions

Do not re-embed words on boot, do not use `seed_hsk` as the cloud catalog path, do not run `make embed-words` unless asked, and never put production droplet secrets in this environment.
