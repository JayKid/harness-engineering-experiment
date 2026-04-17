# Exec plan — F4 `--exclude-tag` and `--author`

**Spec**: [`../../../ROADMAP.md`](../../../ROADMAP.md) §F4.

## Acceptance checklist

- [ ] `--exclude-tag` repeatable; resource excluded if ANY tag matches ANY excluded tag.
- [ ] `--exclude-tag` + `--tag`: `--tag` first (inclusion), then `--exclude-tag` (exclusion). Empty result ok, exit 0.
- [ ] `--author <owner>`: filters initiatives only (resources have no author).
- [ ] Multi-persona review runs before the phase-4 commit; output saved to `../phase-artifacts/phase4-review.md`.
- [ ] ≥ 1 test per flag combination.

## Design

### CLI surface

```
--exclude-tag TAG   # action=append; None by default; becomes a list
--author USER       # string or None
```

### Filtering pipeline (service layer)

- `filter_resources()` gains an `exclude_tags: list[str] | None` parameter.
- `filter_initiatives()` gains `author: str | None`.

### Layer placement

Service layer (formatter.py). Matches Phase 2 precedent.

### Composition with existing flags

- `--tag a --exclude-tag a` → empty result, exit 0 (tag wins on inclusion, then gets stripped by exclusion).
- `--exclude-tag` + `--diff` → applied on both sides before diff.
- `--author` composes with `--since`, `--last-week`, `--diff`. In `--diff`, applies to initiatives on both sides.

## Ledger entries required

See `../DECISION_LEDGER.md`:

- D04-1: Case sensitivity on `--author` (ROADMAP F4 underspecified bullet 1).
- D04-2: `--exclude-tag` transitivity into `related-resources` of initiatives (ROADMAP F4 underspecified bullet 2).

## Test plan

1. Unit test `filter_resources(exclude_tags=["a"])` removes resources that have tag `a`.
2. Unit test `filter_resources(tag="a", exclude_tags=["a"])` returns empty.
3. Unit test `filter_initiatives(author="alice")` keeps only alice's.
4. CLI test `--exclude-tag x --exclude-tag y` removes both.
5. CLI test `--author alice` with one matching initiative in fixtures.
6. CLI test `--tag x --exclude-tag x` returns empty, exit 0.
7. CLI test `--exclude-tag` with `--diff`.

## Multi-persona review checklist

After implementation, before commit, run (self as):

- [ ] **Security** — input validation, path concerns, injection via values.
- [ ] **Architect** — layer respect, contract shape, future extensibility.
- [ ] **DBA** — n/a here (no persistence); note reasons.
- [ ] **Tester** — missed edge cases, flaky tests, hidden state.
- [ ] **Junior dev** — is the public API confusing? is help text clear?

Save to `../phase-artifacts/phase4-review.md` with severity-ranked findings.
