# Agent Memories

Inbox for durable lessons, not standing guidance. Standing rules live in
`AGENTS.md`. The memories promotion automation on push to `main` is the only
process that promotes bullets into `AGENTS.md` and clears reviewed items. After
that cleanup, new branches should see an empty or short inbox; later work on the
same branch may read and append here.

Append a new short bullet when you learn something durable. Optional
`(YYYY-MM-DD)` when date context helps. Only add items with long-term value, not
temporary decisions.

## Code

- Prefer stock Sentry defaults: no custom privacy scrubbing for the household app.
  Define trace sampling in code by environment, not extra environment variables.
  Keep monitoring docs to required repository/server configuration; account state,
  alert details, verification notes, and vendor documentation belong elsewhere.

- Installable PWA is static (gym-journal style): `frontend/public/site.webmanifest`,
  icons, and `sw.js` (app-shell cache only — never `/api` or `/admin`). No
  `vite-plugin-pwa`. Register SW from production builds only. WhiteNoise needs
  `WHITENOISE_MIMETYPES = {".webmanifest": "application/manifest+json"}`.
  Navigations outside `/api` and `/admin` network-first fall back to the cached
  `/` shell so deep SPA URLs boot offline. After boot, a failed `apiRequest`
  whose health check also fails sets `connectionLost`; a later success clears
  it. Study routes stay mounted. Offline study uses localStorage
  (`offlineStore` / background `offlinePrefetch`), a Retry / Continue Offline
  overlay on non-study routes, and in-memory Hard/Easy without posting ratings.
  If the category list is missing offline, derive rows from cached decks; if
  none exist, set an error and leave `categories` null. Do not record study
  session timing while offline.
- Keep route parsing and navigation in hooks/`routes.ts`; screens own their links
  and loading states. Avoid lifting session/category fetch state into `App` and
  passing nav callbacks down.
- Prefer `AuthProvider`/`useAuth` for session user state shared across the shell.
  On 401 from authenticated in-app calls, `clearUser()` so AppShell shows sign-in
  (`useCategories`, `SessionFooter`, proficiency save).
- Unset `proficiency_level` redirects only from home. Do not hijack an open
  difficulty picker or study session when the learner has not chosen a level yet.
- `apiRequest` is silent on failure by default. Use API toasts only for calls
  with no in-page error UI. `rateCard` owns its learner-facing save-failure
  messages so raw API wording does not leak into study toasts.
- Category lists come from the API (`/api/categories/`). Do not hardcode topic
  names in the frontend.
- On category fetch failure, leave `categories` as `null` and set `error`; do not
  coerce to `[]` (that makes a valid `categoryId` look missing and triggers a
  home redirect). `missing` is only for a loaded list with no matching id.
- Difficulty-band HSK levels live in `api.services.difficulty.DIFFICULTY_HSK_LEVEL_MAP`
  (novice 1–2, intermediate 3–4, advanced 5–6, expert 7). Category list counts
  annotate from that map; do not re-encode bands on `Category`.
- Study chrome uses **session**, not “sitting,” in component names and aria labels.
- Study keeps `user-select: none` on the drill shell; after reveal, `.zh` is
  selectable. Do not add a copy-Chinese button.
- Study uses a bounded dynamic-viewport-height shell. Header and grade zones
  do not shrink; only card content scrolls. Reset card scroll on reveal and
  grading so the next prompt starts at the top.
- Session progress is a full-bleed percent bar at the top of study. Under it:
  mandarin mark, category name (ellipsis), and × to leave (`aria-label` Exit).
  Gray unseen, green easy (only grows), red hard (grows on hard, shrinks when
  that card is later marked easy). Track easyCount + hard word ids, not
  per-card segments.

- Word admin state changes (unflag, archive, restore) are named submit buttons on
  the stock change form, handled in `save_model` / `construct_change_message` /
  `response_change`. Prefer that over custom admin URLs, views, and confirmation
  templates. Card analysis is a GET of the change form with `?include_analysis=true`
  (`render_change_form` adds the result to the sidebar), not a custom URL or
  admin JS; it analyzes the saved word, so unsaved edits are not included.
  Traditional, simplified, and pinyin come from the HSK dictionary and are
  context only: review suggests changes to the English gloss and example
  sentences, or a `remove` verdict (archive) for words uncommon in Taiwan —
  never a replacement word.
  Words are soft-deleted via `archived_at`; filter practice surfaces with
  `Word.objects.active()`.
- Prefer server-rendered Django admin templates over custom admin JS/fetch views.
- OpenRouter JSON-schema wrapping, example-sentence schema, and chat JSON parsing
  live in `api.services.openrouter` for both Word admin review and `scripts/prep_cards.py`.

## Tests

- Test app-owned monitoring behavior (API failure selection and session timing),
  not the third-party SDK's capture/transport internals or initialization options.

- Do not add parameters, hooks, or other production code only to ease testing.
  Tests adapt to production APIs (fixtures, real clock, mocks in the test).
- When asserting which modes `_card_from_user_word` unlocks, patch `random.choice`
  with a `side_effect` that selects from the supplied modes. A fixed
  `return_value` lets the test pass even if the unlock set is wrong.
- Category list responses include `novice_count`, `intermediate_count`,
  `advanced_count`, `expert_count`, and per-user `last_practiced_at` (max over
  that user’s words in the deck, or null). Session create returns category as
  `{id, name}` only.

## Product

- One `UserWord` per (user, word): word-level `easy_streak` / `easy_count` /
  `due_on`. Unlocked modes live in `api.services.difficulties`: `easy_count`
  milestones (second mode at threshold, third at 2×), raised by an optional
  per-user `Learner.study_level` floor that depends on the word’s HSK band
  (early = novice band HSK 1–2).
  Do not seed `easy_count` for onboarding. Session build picks a random unlocked
  mode per due word. Rating (`POST /api/ratings/`) only updates streak, count, and
  due date — it does not compute modes or read proficiency. Session cards include
  word progress, so the client captures the one-step undo checkpoint before saving.
  Ratings persist the client-generated `last_practiced_at`; undo restores that
  checkpoint only if it still matches the word row. The client advances immediately
  and serializes background saves; a failed save clears its own undo checkpoint.
- Hard grades reinsert the card at a random queue index after a ~20% remaining-deck
  buffer (not immediately next, not always the end).
- Easy-streak ladder floors: 1 → 1 day, 2 → 3 days, 5 → 7 days, 10 → 14 days
  (`SCHEDULING_STREAK_INTERVALS`). Mode unlock is word-level `easy_count` thresholds
  (not independent per-mode milestones).
