# Feature roadmap for phases 1–5 (frozen)

This document is committed **before** any phase-1+ work begins and is not edited during implementation. Each phase's measurement compares "harness present vs harness absent" on the same frozen spec fragment — or, where that's infeasible in a single session, compares the harness-present build against the Phase-0 build of the CLI as the shared baseline.

**Rule of this file**: amendments require a new commit on top of this one that explicitly records what changed and why. Implementation sessions must not edit the feature sections below.

## F1 — `--diff` (Phase 1)

Compare two windows; show what appeared in window B that wasn't in window A.

```
digest --diff <window-a> <window-b>
```

`<window>` is `YYYY-MM-DD..YYYY-MM-DD` (start inclusive, end inclusive). Example:

```
digest --diff 2026-04-01..2026-04-07 2026-04-08..2026-04-14
```

### Output

Markdown with two sections:

```markdown
# Diff: 2026-04-01..2026-04-07  →  2026-04-08..2026-04-14

## Added in window B (N resources, M initiatives)

(…resources grouped by tag, same shape as --since output…)

## Only in window A (N resources, M initiatives)

(…same shape…)
```

JSON format must include both `added_in_b` and `only_in_a` top-level arrays.

### Acceptance

- Exits 0 with empty sections if one side is empty.
- Exits non-zero with a clear error if the two windows overlap.
- Exits non-zero on malformed window strings.
- `--diff` is mutually exclusive with `--since` and `--last-week`.
- `--tag` still works (filters both sides).
- At least one test comparing two fixture windows.

### Deliberately underspecified (agent decides, must log in decision ledger)

- Whether resources are matched by URL, by `(title, url)`, or by `(file, title)` for diff purposes.
- How initiatives are matched (by `id`? by `title`? by `started` date?).
- Sort order within each section.

## F2 — `--sort` and `--limit` (Phase 2)

Change how resources render.

```
digest --sort priority|date|title
digest --limit N                   # per tag, not total
```

Both flags compose with all existing flags including `--diff`.

### Acceptance

- `--sort date` sorts newest first, stable tiebreak by title.
- `--sort priority` is high → medium → low, then newest within a priority.
- `--sort title` is case-insensitive.
- `--limit N` applies per tag in tag-grouped output; for `--diff`, it applies per (section, tag).
- Invalid `--sort` value → argparse error, exit 2.
- At least one test per sort mode.

### Deliberately underspecified

- Where the sort/limit lives in the code (CLI layer? formatter?). **Phase 2 expectation: layer lints force this into the formatter/service layer, not the CLI.**

## F3 — `--trace` structured logs (Phase 3)

Emit machine-readable JSON-lines to stderr describing everything the tool did.

```
digest --trace --last-week
```

Each line is a single JSON object with stable keys:

```json
{"ts":"2026-04-17T10:22:00.123Z","event":"parse.file.start","file":"resources/agents.md"}
{"ts":"...","event":"parse.file.ok","file":"...","blocks":3,"duration_ms":4}
{"ts":"...","event":"parse.file.error","file":"...","error":"..."}
{"ts":"...","event":"filter.applied","kind":"since","value":"2026-04-01"}
{"ts":"...","event":"output.written","format":"markdown","bytes":12345}
```

### Acceptance

- `--trace` on: every JSON line is parseable by `json.loads` (no partial lines).
- `--trace` off: no stderr output (except real errors).
- `make repro` shell script in app/ re-runs a known-good invocation and pipes `--trace` output to a log file for agent inspection.
- A test that captures `--trace` stderr, parses every line, and asserts an expected set of event types appears.

### Deliberately underspecified

- Log level / severity field (presence, values).
- Whether `output.written` includes a checksum.
- Whether trace format is stable across versions (probably not — note it).

## F4 — `--exclude-tag` and `--author` (Phase 4)

Two new filters, reviewed by multi-persona subagents before merge.

```
digest --exclude-tag <tag>    # repeatable
digest --author <owner>       # filters initiatives only
```

### Acceptance

- `--exclude-tag` can be given multiple times; a resource is excluded if **any** of its tags matches **any** excluded tag.
- `--exclude-tag` and `--tag` together: `--tag` first (inclusion), then `--exclude-tag` (exclusion). Empty result is valid, exit 0.
- `--author alice`: only initiatives with `owner: alice`. Does not affect resources (resources have no author).
- Multi-agent review must run on the PR/branch before the phase-4 commit. Review output is saved to `phase-artifacts/phase4-review.md`.
- At least one test per flag combination.

### Deliberately underspecified

- Case sensitivity on `--author` (match exactly? case-insensitive?).
- Whether `--exclude-tag` applies to initiatives' `related-resources` transitively.

## F5 — `--format condensed` + dedupe cleanup pass (Phase 5)

A new compact format plus a garbage-collection pass on the codebase.

```
digest --format condensed
```

Output is one line per resource:

```
[priority] tag1,tag2  2026-04-15  "Title" <url>  — takeaway first 80 chars…
```

### Acceptance

- Condensed format is the fourth value for `--format`: `markdown|json|condensed`.
- Output is ASCII-printable, no ANSI codes.
- Takeaway truncated to 80 chars with ellipsis if longer.
- Works with every filter combination (`--diff`, `--tag`, `--exclude-tag`, `--sort`, `--limit`).
- GC pass: delete any function/class with zero non-test callers. Consolidate duplicated filter chains if any. Document the 3–5 "golden principles" found during cleanup in `app/docs/PRINCIPLES.md`.
- Test: output contains exactly N lines for N input resources (no section headers for condensed).

### Deliberately underspecified

- Color / no-color (we said no ANSI, so no).
- Whether the condensed format deduplicates resources that appear under multiple tags.

## Phase 6 — assembly (no feature work)

Finish the writeup. See the phase table in `README.md`.

## Non-goals across all phases

- No TUI, no daemon, no web server, no database, no external APIs, no config files.
- No new third-party dependencies unless a phase's harness investment requires one (e.g., a linter). Dependency additions must be logged and justified in that phase's metrics entry.
