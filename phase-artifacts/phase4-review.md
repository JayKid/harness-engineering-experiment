# Phase 4 multi-persona review — F4 `--exclude-tag` and `--author`

**Reviewed**: code added/modified for F4 against frozen ROADMAP.md §F4.
**Files**: `digest/formatter.py`, `digest/cli.py`, `docs/DECISION_LEDGER.md` (D04-1/2), `tests/test_filters.py`, `docs/exec-plans/F4-exclude-author.md`.

**Method**: agent adopts each persona sequentially, re-reads the diff with that hat on, and lists findings. Each finding is severity-ranked (`HIGH`/`MED`/`LOW`/`INFO`) with a specific remediation or "defer — reason".

## Security

| sev | finding | remediation |
| --- | --- | --- |
| LOW | `--exclude-tag` values are plain string equality matched — no shell, SQL, regex, or path interpolation. No injection surface. | none; note as "intentional no-op" |
| LOW | `--author` lowercased, then equality-matched against initiative `owner`. No injection surface. | none |
| LOW | argparse `append` on `--exclude-tag` is unbounded. In practice this is capped by shell arg limits and the set-size of tags the repo has. Memory exhaustion via this path requires megabytes of CLI args. | none; accept |
| INFO | `--trace` writes file paths (relative) and filter values (including user-supplied `--exclude-tag` and `--author`). No secret-leak risk, but a user who pipes trace to a shared log may be exposing internal repo structure. | add a line to `TRACE_SCHEMA.md` under "Consumer guidance" noting trace may echo user-supplied values |

**Overall**: no security findings above INFO. The feature's attack surface is essentially zero because nothing is interpolated; everything is compared as plain Python strings.

## Architect

| sev | finding | remediation |
| --- | --- | --- |
| MED | `filter_resources` now has 5 positional-if-you-want params (`resources, since, until, tag, exclude_tags`). Another feature and we'll want a `FilterOptions` dataclass. | **defer to Phase 5** cleanup pass; note in roadmap for F5. |
| MED | Inconsistency: `--tag` and `--exclude-tag` are **case-sensitive**; `--author` is **case-insensitive** (ledger D04-1). The rationale (tags are user-authored labels, authors are identities) is defensible but not obvious from help text alone. | (1) extend D04-1 with tags-vs-authors rationale; (2) leave behavior as-is. |
| LOW | `compute_diff` signature grew two optional params; they're added in a backwards-compatible position. No callers outside `cli.py`. | none |
| INFO | Layer rules (`lint_layers`) pass cleanly — all new code lives in `digest/formatter.py` (service) or `digest/cli.py` (cli). No IO-layer changes. | none |

## DBA

No persistence layer in this app. Per the review rubric, the correct finding is:

- **INFO**: "N/A — no database, no schema, no migrations, no persistence. Initiative owners are parsed from on-disk YAML frontmatter every run." Confirmed by reading `parser.py`.

Value of running this persona even when N/A: it's a positive signal that the app's persistence story is still "no persistence," i.e., no one has silently introduced a cache or a sidecar.

## Tester

| sev | finding | remediation |
| --- | --- | --- |
| MED | No test covers `--exclude-tag` with `--last-week` (only with `--since`). | **fix now** — add CLI test |
| MED | No test covers a repeated `--exclude-tag` on an initiative (initiatives have `related-resources` referencing tagged files — check that the exclusion doesn't leak into initiative filtering; per D04-2 it must not). | **fix now** — add test asserting initiatives are NOT excluded when their related resources are |
| LOW | `--exclude-tag ""` (empty string) behavior is implementation-defined: no resource has empty tag, so effectively no-op. Worth a test. | **fix now** |
| LOW | Trace event `filter.applied` with `kind="exclude_tag"` passes a list value; `TRACE_SCHEMA.md` table entries imply scalars. | **fix now** — update schema doc to clarify list values are acceptable |
| INFO | Test suite uses subprocess for CLI tests (slow on large suites). 55 tests currently take ~1.5s. Acceptable. | none |

## Junior dev (API clarity)

| sev | finding | remediation |
| --- | --- | --- |
| LOW | `--exclude-tag` help string doesn't say "Repeatable" explicitly (the fact that argparse allows repeating is implicit from `action="append"`). An agent reading `--help` may miss it. | **fix now** — prepend "Repeatable. " to the help string |
| INFO | `digest --author nonesuch` exits 0 with empty initiatives. No "no matches" message. A fresh user might think it's broken. | defer — product decision; empty valid output is a feature of this CLI |
| INFO | Naming is consistent with existing flags (`--tag`, `--exclude-tag`; `--since`, `--last-week`). No clashes. | none |

## Fixes applied from this review (before commit)

1. Add missing tests (exclude-tag + last-week; exclude-tag does not affect initiatives; empty-string exclude).
2. Update `TRACE_SCHEMA.md` under `filter.applied` to explicitly allow list values.
3. Update `D04-1` to document the tags-vs-authors case-sensitivity rationale.
4. Prepend "Repeatable. " to the `--exclude-tag` help string.

## Fixes deferred

- MED: `FilterOptions` dataclass refactor → Phase 5 (part of the GC / cleanup pass).
- INFO: "no matches" UX → product decision, not a bug.

## Bottom line

F4 as implemented is acceptable for merge. Two MED-severity findings were addressed inline (test coverage gaps and architecture consistency documentation); one MED was deferred to Phase 5 with explicit tracking. The multi-persona exercise surfaced one category of issue per persona, which suggests the rubric is calibrated roughly right — if any persona finds **zero** issues across multiple phases, drop or replace it.
