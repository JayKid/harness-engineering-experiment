# Exec plan — F5 `--format condensed` + GC cleanup

**Spec**: [`../../../ROADMAP.md`](../../../ROADMAP.md) §F5.

## Acceptance checklist

### Feature

- [ ] `--format condensed` renders one line per resource:
  `[priority] tag1,tag2  YYYY-MM-DD  "Title" <url>  — takeaway first 80 chars…`
- [ ] ASCII-printable, no ANSI.
- [ ] Takeaway truncated to 80 chars with `…` if longer.
- [ ] Composes with all filters (`--tag`, `--exclude-tag`, `--sort`, `--limit`, `--diff`).
- [ ] Test asserts N lines for N input resources.

### GC pass

- [ ] Delete any function/class with zero non-test callers.
- [ ] Fix Phase 3 deferred gap: `lint_layers.py` must fail (not skip) on unknown `digest.*` modules.
- [ ] Consolidate duplicated filter chains if present.
- [ ] Document 3–5 "golden principles" in `docs/PRINCIPLES.md`.

### Non-goal (scope discipline)

- **Do NOT** refactor `filter_resources`/`filter_initiatives` into a `FilterOptions` dataclass in this phase. It was raised in Phase 4's review and deferred; Phase 5 acknowledges it but the cost is a multi-file rename + test churn and the value is cosmetic. Log as a follow-up in the outcome doc instead.

## Design

- New formatter function `format_condensed(resources, initiatives, since, until, tag, ...)` in service layer.
- For `--diff`: format_condensed_diff renders `+ [hi] tag  2026-04-12  "Title" <url>` / `- [hi] ...`.
- CLI `--format` choices grow to `{markdown, json, condensed}`.
- `lint_layers.py` get a new UNKNOWN_POLICY: error on `digest.*` modules not in LAYER.

## Ledger entries

See `../DECISION_LEDGER.md`:
- D05-1: ANSI color (no, per acceptance).
- D05-2: Tag-duplication in condensed format.

## Test plan

1. Unit test condensed line shape (priority, tags joined, truncation).
2. CLI test `--format condensed --last-week` line count == resources returned.
3. CLI test composition with `--diff`.
4. CLI test `--format condensed --limit 2` line count.
5. Lint test: `lint_layers.py` fails on an unknown `digest.*` module.
