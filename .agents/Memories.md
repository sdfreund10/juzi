# Agent Memories

Inbox for durable lessons, not standing guidance. Standing rules live in
`AGENTS.md` under **Project guidance**, in the `## Code` / `## Tests` /
`## Product` headings. The memories promotion automation on push to `main` is
the only process that promotes bullets into those headings and clears reviewed
items. After that cleanup, new branches should see an empty or short inbox;
later work on the same branch may read and append here.

Append a new short bullet when you learn something durable. Optional
`(YYYY-MM-DD)` when date context helps. Only add items with long-term value, not
temporary decisions.

## Code

- Cloud install should not cache `seed_hsk` / `prepped_cards.json`; catalog `ensure` restores words+embeddings. Keep cloud-start restore logic in Python (`api.catalog ensure`), not a long shell block. (2026-12-01)

## Tests

## Product
