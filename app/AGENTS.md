# AGENTS.md — map of the app

> **Purpose of this file**: orient an agent (human or AI) working anywhere under `app/`. This is a table of contents with pointers, not a how-to. Each section is one sentence plus a link.

## Where to start for…

- **"What is this?"** → [`SPEC.md`](SPEC.md) (product spec, acceptance criteria).
- **"What features are we building next?"** → [`../ROADMAP.md`](../ROADMAP.md) (F1–F5, frozen).
- **"Why are we building it this way?"** → [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (layer model, dependency rules).
- **"What decisions has the agent made without user input?"** → [`docs/DECISION_LEDGER.md`](docs/DECISION_LEDGER.md). Every "deliberately underspecified" item gets a ledger entry BEFORE the code that implements it.
- **"What's the plan for the current feature?"** → [`docs/exec-plans/`](docs/exec-plans/) (one file per feature, written before implementation).
- **"What does 'done' look like?"** → `SPEC.md` acceptance criteria AND the relevant exec-plan's checklist.

## Code map

| Area | File | What lives here |
| --- | --- | --- |
| CLI entry | [`digest/__main__.py`](digest/__main__.py) | `python -m digest` thin wrapper. Do not add logic here. |
| CLI wiring | [`digest/cli.py`](digest/cli.py) | argparse config, flag validation, dispatches to services. No parsing, no formatting, no I/O beyond stdout/stderr. |
| Parsing | [`digest/parser.py`](digest/parser.py) | Frontmatter parser, file iterators, `Resource`/`Initiative` dataclasses, `DigestParseError`. Pure functions on input text. No filesystem side effects beyond reading the files it's pointed at. |
| Repo discovery | [`digest/repo.py`](digest/repo.py) | `find_repo_root()` upward-walk. Tiny, single responsibility. |
| Filtering + formatting | [`digest/formatter.py`](digest/formatter.py) | Time-window filter, tag filter, grouping, sorting, Markdown and JSON renderers. Pure functions. No I/O. |
| Tests | [`tests/test_parser.py`](tests/test_parser.py) | Unit tests for parser + repo discovery + CLI integration. Fixtures in [`tests/fixtures/`](tests/fixtures/). |

## Rules of engagement

1. **Every "deliberately underspecified" spec item gets a ledger entry** in `docs/DECISION_LEDGER.md` before the code that depends on the decision. No silent unilateral calls. (Addresses capability-gap entry 2 from Phase 0.)
2. **Commit order**: new feature exec-plan → ledger entries for its underspecified items → code + tests → update this map if you add a new file worth mentioning.
3. **Layering**: `cli → (parser | formatter | repo)`. `parser`, `formatter`, `repo` must not import each other except as dataclass carriers. `cli` is the only place that reads argv and writes to stdout/stderr.
4. **Stdlib only, unless a phase's harness investment requires a dep.** Log any dep addition in that phase's metrics entry.
5. **Tests run with `python3 -m unittest discover -v tests`.** No external test runner.
6. **Never edit [`SPEC.md`](SPEC.md) or [`../ROADMAP.md`](../ROADMAP.md) from an implementation session.** Both are frozen. If an ambiguity forces a change, stop, commit a separate "roadmap amendment" explaining what changed and why, then resume.

## What to do when you're stuck

- Check `docs/DECISION_LEDGER.md` — the answer might already be there.
- Check the current feature's exec-plan in `docs/exec-plans/` — it lists known gotchas.
- If the spec is genuinely ambiguous, log the ambiguity to the ledger with your best-guess resolution and a rationale, then proceed. Do not loop on the question.

## What NOT to look at from here

Everything outside `app/` is out of scope for implementation sessions. The outer `project-dieci` repo's own `AGENTS.md` (at the repo root) governs tracker content (resources, initiatives, templates) and is irrelevant to code under `app/`.
