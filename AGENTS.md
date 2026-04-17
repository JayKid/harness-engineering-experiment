# AGENTS.md

Instructions for AI agents (Cursor, Claude Code, Codex, etc.) working in this repo.

## What this repo is

The exercised reference + operational record for the April-2026 harness-engineering experiment. The working code lives under [`app/`](app/) (a small Python CLI called `digest`). The research-process artifacts at the root — `ROADMAP.md`, `BIAS_DISCLOSURES.md`, `capability-gaps.md`, `metrics/`, `phase-artifacts/` — are **evidence**, not backlog. They are historical and should not be silently edited.

Distilled learnings (case study, blog post, deck, drop-in kit) live in a **different repo**: [`adobe-rnd/dieci` → `projects/harness-engineering-experiment/`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment). Do not duplicate them here.

## Hard rules

1. **`app/` has its own AGENTS.md.** See [`app/AGENTS.md`](app/AGENTS.md). It governs anything under `app/`. Read it before editing code, tests, scripts, or docs in that subtree.
2. **Root-level research artifacts are frozen.** `ROADMAP.md`, `BIAS_DISCLOSURES.md`, `phase-artifacts/`, `metrics/baseline.md`, `metrics/phases.md`, and all phase-dated log entries in `README.md` are the experimental record. Do not retroactively edit them. Add new observations as new log entries with their own date.
3. **`capability-gaps.md` is append-only.** If you find a new gap while working on the code, add an entry. Do not rewrite existing ones.
4. **Do not port the drop-in harness kit here.** If you're looking at or improving `harness-template/`, do that work in [`adobe-rnd/dieci`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment/harness-template). Keep this repo focused on the code + process record.
5. **Bundled `resources/` and `initiatives/` are test fixtures, not real data.** They exist so `make test` and `digest` run self-contained. Extend them only if a test or example needs it; do not treat them as an actual research tracker.

## Soft rules

- `app/scripts/lint_layers.py` and `lint_ledger.py` are the exercised versions — they reference `digest/` paths and the ledger layout here. Sanitized copies live in dieci's `harness-template/scripts/`. If you fix a real bug in these, mirror it there and note in `capability-gaps.md`.
- Commit messages follow the phase convention where relevant (e.g., `harness: fix silent-skip in lint_layers`). Experiment phases are closed; new commits are maintenance or follow-up.
- If you run `digest --trace`, a `.trace.log` is produced at the repo root. It's gitignored; don't commit it.
