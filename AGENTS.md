# Working Guidelines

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
- Keep OpenRouter JSON-schema wrapping and chat JSON parsing in `api.services.openrouter`, shared by word review and card prep.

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

`.cursor/cloud-install.sh` runs during a Build (uv, Node matching the frontend engines floor, apt Postgres with pgvector on the VM — not Docker — `frontend/dist`, optional cached `data/hsk/prepped_cards.json`). `.cursor/cloud-start.sh` runs on each boot: start Postgres, migrate, and when `JUZI_CATALOG_URL` is set and embeddings are missing, download the public catalog gzip over HTTPS then `load --yes` (still refuses non-local hosts), then `seed_users`. Django same-origin only on port 8000 (no Vite terminal). Do not re-embed words on every boot; do not use `seed_hsk` as the cloud catalog path.

Dev logins come from `seed_users` (`admin@test.com`, `ux-agent@test.com`). Set `JUZI_CATALOG_URL` to the public DigitalOcean Spaces HTTPS URL for `catalog.sql.gz` (example: `https://juzi-data.sfo3.digitaloceanspaces.com/catalog.sql.gz`) as a Cloud Agents environment variable or secret so catalog restore works. `OPENROUTER_API_KEY` is optional and is a Runtime Secret. Leave it unset to skip card analysis, live embed, and live deck evals. Do not run `make embed-words` unless asked. Do not put production droplet secrets in this environment.

Tests: `uv run pytest` and `npm --prefix frontend test`. After frontend edits, rebuild with `npm --prefix frontend run build` so port 8000 serves the change.
