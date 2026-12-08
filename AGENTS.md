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

The most important quality of written code is simplicity and readability. Write code so a person can understand what it does by reading it, without having to trace unnecessary indirection or infer hidden behavior.

- Prefer concise, well-named methods and functions. Names should communicate intent; avoid cryptic abbreviations and generic names.
- Give each function a focused responsibility and make its name match what it does. Extract helpers when they clarify the flow, not merely to shorten a function.
- Let the caller choose the behavior. When functionality has distinct paths, have the caller branch to clearly named methods instead of passing a flag or mode parameter that changes what one method does.
- Keep interfaces small. Add parameters, configuration switches, and public methods only when a current caller needs them.
- Avoid unnecessary indirection. Keep behavior direct and easy to trace; add a layer only when it makes the code clearer or serves a concrete framework or product need.
- Keep side effects apparent in the code's flow where practical. Follow framework conventions when they intentionally manage effects, and make those effects understandable in the surrounding code.
- Put code in well-named, appropriately sized files. Keep related responsibilities together, but split files and objects before they become difficult to navigate or understand. Avoid god objects and giant files.
- Prefer the simplest design that meets the current need. Do not add layers, abstractions, or dependencies without a concrete benefit.
- Start with the expected path. Add edge-case handling and defensive error paths when a real, observed, or required case calls for them; speculative handling adds complexity and makes behavior harder to understand.
- Apply YAGNI: implement current requirements, not hypothetical future features or flexibility. Add extension points only when a present need justifies them.
- Watch for code smells such as long methods, oversized classes, duplication, dead code, speculative generality, and excessive coupling. Use [Refactoring.Guru's catalog](https://refactoring.guru/refactoring/smells) as a diagnostic guide; address a smell when doing so makes the code easier to understand or change, not by applying refactorings mechanically.
- Follow the existing stack and conventions: Django and Django REST Framework, Preact and TypeScript, Ruff, flake8 with wemake-python-styleguide plus the local JUZ plugin, ESLint (neostandard), and the configured project tooling.
- Write idiomatic JavaScript and TypeScript. Use async functions, object and array destructuring, nullish coalescing, and functional composition where they make intent clearer; avoid clever or overly chained expressions that are harder to read.
- Name React refs with a `Ref` suffix. When `unicorn/name-replacements` wants `Reference`, keep `Ref` so `@eslint-react/naming-convention-ref-name` stays satisfied.
- Write idiomatic Python. Use type hints, decorators, and comprehensions where they make intent clearer; prefer a straightforward loop or explicit code when it is easier to understand.
- Prefer stock Sentry defaults for this household app, with no custom privacy scrubbing. Define trace sampling in code by environment, not extra environment variables. Limit monitoring docs to the repository and server configuration they require.
- Ship the installable PWA as static files. The service worker caches the app shell only (never `/api` or `/admin`) and registers from production builds only. Do not add `vite-plugin-pwa`. Do not record study session timing while offline.
- Keep route parsing and navigation in hooks and `routes.ts`. Screens own their links and loading states. Keep session and category fetch state on the screen instead of lifting it into `App` and passing navigation callbacks down.
- Share session user state with `AuthProvider` and `useAuth`. When an authenticated in-app call returns 401, clear the user so the shell shows sign-in.
- Leave `apiRequest` silent on failure. Toast an API error only for a call that has no error UI on the page. Keep learner-facing study save failures in `rateCard` so raw API wording stays out of study toasts.
- Load category lists from the API. Do not hardcode topic names in the frontend. When a category fetch fails, leave `categories` null and set an error; do not replace the failure with `[]`. `missing` means a loaded list with no matching id. Offline, if the list was never loaded, derive rows from cached decks; with nothing cached, set an error and leave `categories` null.
- Keep difficulty-band HSK levels in `DIFFICULTY_HSK_LEVEL_MAP` and annotate category counts from that map. Do not copy the bands onto `Category`.
- Name study chrome "session", not "sitting", in component names and aria labels.
- Keep the study shell within the dynamic viewport height. Header and grade zones do not shrink; only the card content scrolls. Reset that scroll when the card is revealed or graded.
- Change word admin state with named submit buttons on the stock Django admin change form. Prefer server-rendered admin templates. Do not add custom admin URLs, views, confirmation templates, or admin JavaScript for unflag, archive, restore, or card analysis.
- Soft-delete words with `archived_at`. Practice surfaces use `Word.objects.active()`.
- Keep OpenRouter URL, JSON-schema wrapping, chat JSON parsing, and app POST calls in `api.services.openrouter` (enforced by `JUZ001`/`JUZ002`).

## Tests

- Write tests for meaningful behavior and outcomes, not to mirror implementation details.
- Stub as little as practical. Prefer exercising real collaborators when that keeps the test clear and focused.
- When a test uses stubbed data, assert how the subject processes that data. Do not test or assert the return value of a stubbed API method itself; that value is defined by the test setup, not produced by the code under test.
- Keep tests readable and focused on one behavior so failures make the problem clear.
- Test app-owned monitoring behavior, such as which API failures are reported and when session timing is recorded. Leave third-party SDK capture, transport, and initialization options untested.
- Do not add parameters, hooks, or other production code only to make a test easier. Adapt the test to the production API with fixtures, the real clock, or mocks in the test.
- When a test checks a random choice among valid options, stub the chooser so it selects from the options the subject supplies. A fixed return value can pass even when that set is wrong.

## Product

- Keep juzi focused on traditional Chinese vocabulary practice in its three established directions: pinyin to English, English to Chinese, and Chinese to English.
- Preserve the private household use case, admin-provisioned accounts, English app chrome, and same-origin session authentication.
- Do not invent product behavior where `PRODUCT.md` marks a decision as undecided. Do not fabricate vocabulary, curriculum, testimonials, or usage claims.
- Keep user-facing copy short, direct, and in English. Chinese belongs in study content.
- A missing proficiency level redirects from home only. Leave an open difficulty picker or study session alone.
- Keep one `UserWord` per learner and word. Unlock quiz modes from word-level `easy_count`, with an optional `Learner.study_level` floor. Do not seed `easy_count` for onboarding, and do not keep a separate unlock ladder per mode. A rating updates streak, count, and due date only.
- Take the one-step undo checkpoint from the session card before saving a rating. Restore it only when it still matches that word. Advance the client immediately, serialize background saves, and drop the checkpoint when its save fails.
- Return a card marked hard to a later random spot in the same session, after a buffer of the remaining deck.
- After reveal, the Chinese on a study card is selectable. Do not add a copy-Chinese button. The rest of the drill shell stays non-selectable.
- Word review reads the saved word. It may suggest English gloss or example edits, or archiving a word uncommon in Taiwan. Dictionary headwords are context. Do not suggest a replacement word.
- Draw session progress as one bar from an easy count and the set of hard word ids. The easy portion only grows. The hard portion grows on a hard grade and shrinks if that card is later marked easy.

## Agent Work

- Keep changes focused and explain meaningful tradeoffs.
- Verify changes with relevant checks when the task calls for verification; report what was run and any limits.
- Use this file and `.agents/Memories.md` for product and code decisions. When feedback on product or development work yields a lesson, append it to `.agents/Memories.md`. Never add memories to this file.

## Cursor Cloud specific instructions

`.cursor/cloud-install.sh` runs during a Build (uv, Node matching the frontend engines floor, apt Postgres with pgvector on the VM — not Docker — `frontend/dist`). It does not cache `seed_hsk` / `prepped_cards.json`. `.cursor/cloud-start.sh` runs on each boot: start Postgres, migrate, `python -m api.catalog ensure` (skips when embeddings exist or `JUZI_CATALOG_URL` is unset; otherwise download + `load --yes`), then `seed_users`. Django same-origin only on port 8000 (no Vite terminal). Do not re-embed words on every boot; do not use `seed_hsk` as the cloud catalog path.

Dev logins come from `seed_users` (`admin@test.com`, `ux-agent@test.com`). Set `JUZI_CATALOG_URL` to the public DigitalOcean Spaces HTTPS URL for `catalog.sql.gz` (example: `https://juzi-data.sfo3.digitaloceanspaces.com/catalog.sql.gz`) as a Cloud Agents environment variable or secret so catalog restore works. `OPENROUTER_API_KEY` is optional and is a Runtime Secret. Leave it unset to skip card analysis, live embed, and live deck evals. Do not run `make embed-words` unless asked. Do not put production droplet secrets in this environment.

Tests: `uv run pytest` and `npm --prefix frontend test`. After frontend edits, rebuild with `npm --prefix frontend run build` so port 8000 serves the change.
