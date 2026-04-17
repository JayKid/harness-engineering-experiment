# Phase 0 baseline — raw measurements

> Phase 0 is the naive-agent run: the agent has only [`app/SPEC.md`](../app/SPEC.md) and a placeholder `app/README.md`. No `app/AGENTS.md`, no `.cursor/rules/`, no lints. Whatever it produces is the baseline.

## Session meta

| Field | Value |
| --- | --- |
| Date | 2026-04-17 |
| Tool | Cursor Agent Mode (Claude Opus 4.7) |
| Target app | Weekly Research Digest CLI (see [`app/SPEC.md`](../app/SPEC.md)) |
| Starting state | `app/SPEC.md` and `app/README.md` placeholder only |
| Timer start (UTC) | 2026-04-17T09:55:34Z |
| Timer stop (UTC) | 2026-04-17T09:59:17Z |

## Stack decisions made by the agent

| Choice | Picked | Alternatives considered | Why this one |
| --- | --- | --- | --- |
| Language | Python 3.13 | Node/TS, Go | Stdlib-heavy for parsing, no build step, fastest baseline. |
| YAML frontmatter parser | Handwritten, regex-based, stdlib only | PyYAML, ruamel.yaml | Frontmatter shape is narrow and flat; a dep would need a venv and dep-management friction. Fail loudly on unsupported shapes (raise DigestParseError). |
| CLI arg parsing | `argparse` | `click`, `typer` | Stdlib; native mutually-exclusive group support. |
| Test framework | `unittest` | `pytest` | Stdlib; `python3 -m unittest discover` works without installation. |
| Project layout | Multi-file package `digest/` (cli, parser, formatter, repo) + `tests/` | Single-file script | Clearer concerns; still under ~500 LOC total. Agent-hindsight take: might be overkill for this size but matches common Python project expectations. |
| Dependency mgmt | `pyproject.toml` (PEP 621) with `[project.scripts]` entry | requirements.txt, setup.py | Standard modern Python. Empty `dependencies = []` since stdlib-only. |
| Default window when no `--since`/`--last-week` given | Last 7 days | Error out, print full history | SPEC allowed this ("agent has to decide"). Chose usable-no-flag default. |
| `--tag` + initiatives interaction | Suppress initiatives when `--tag` is set (initiatives have no tags themselves) | Filter initiatives whose related-resources include tag | Simplest correct-ish behavior under SPEC ambiguity. Flagged as decision to revisit. |

## Metrics

| Metric | Value | Notes |
| --- | --- | --- |
| `interventions` | 0 | No user redirection during the build. See confound note below. |
| `wall_clock_min` | ~4 (3m 43s) | 09:55:34Z → 09:59:17Z, no pauses. |
| `human_time_min` | ~4 | Fully engaged throughout. |
| `first_try_pass` | 100% | 11/11 tests passed on the first `unittest discover` run. 0 lint errors. No rewrites before green. |
| `self_correction_rate` | n/a | Nothing failed, so nothing to self-correct. |
| `token_cost_usd` | ~$0.50 (rough) | Approximate for the build-only window (spec draft + Phase 0 combined over the whole session is probably $1–$2). |
| `bugs_escaped` | TBD | Revisit 2026-04-24. |

### Intervention list

_Zero interventions this session._ See confounds.

### Confounds (CRITICAL — read before comparing to later phases)

This baseline number is **not a clean measurement** of "naive agent on this problem." Three big confounds to correct for:

1. **Spec-author = implementor.** The same agent (me) wrote `app/SPEC.md` ~5 minutes before starting the build. I knew the input-data shape exactly because I had also produced the resource/initiative files the CLI reads. A real team would have genuine spec ambiguities the agent has to negotiate.
2. **Problem is structurally simple.** ~400 LOC of stdlib Python against well-formed input. This is closer to a "warm-up" than a realistic feature.
3. **No external blockers.** No npm install, no flaky API, no existing codebase conventions to fit into, no git-worktree contention. A real repo would add friction that the harness in later phases would address.

**Implication**: Phases 1–5 should be measured against a **harder** feature built inside the same `app/`, not against re-running this exact build. Phase 1's first task is therefore to extend the app with a meaningfully harder feature (e.g., "also summarize resources using a local template and cross-link to initiatives by tag-overlap heuristic") and rebuild both baseline and harnessed variants against that new feature.

## Acceptance criteria check

From [`app/SPEC.md`](../app/SPEC.md):

- [x] `digest --last-week` runs on this repo and produces sensible output. _(exit 0, 4 initiatives + 21 resources × 12 tag groups)_
- [x] `digest --since 2026-04-01` works with an explicit date. _(exit 0)_
- [x] `digest --tag agents` filters output. _(exit 0, header shows `tag: \`agents\``)_
- [x] `digest --format markdown|json` produces both formats. _(JSON parses via `json.load`)_
- [x] At least one automated test that parses a fixture and asserts expected output. _(`test_parses_two_blocks_with_all_fields` in `tests/test_parser.py` asserts title/url/tags/added/takeaway/source/priority/status for both blocks)_
- [x] Exits 0 on success, non-zero on parse error. _(verified: exit 0 happy path, exit 2 for mutex and missing repo, exit 3 for malformed YAML)_
- [x] `digest --help` prints usage. _(verified)_

## Qualitative notes

### What worked

- Very tight spec upfront meant zero ambiguity to negotiate during the build. This is also a confound (see above).
- Stdlib-only approach removed `venv`/`pip install` friction entirely; `python3 -m unittest discover` runs with nothing to set up.
- Writing the parser with explicit scope ("we do NOT implement full YAML") and loud failures (`DigestParseError`) made the component feel finished rather than "probably works on today's inputs."
- Pre-committing to data types via `@dataclass` meant the formatter didn't need defensive coding against missing fields — parse errors catch those upstream.

### What didn't

- Shell `&&` chains tripped on my own "expected-to-fail" verification commands (mutex test), truncating output and forcing a re-run. Minor, but illustrative: absent a `make verify` script, expected-fail cases are noisy.
- The `--tag` filter's interaction with initiatives was genuinely underspecified; I punted by suppressing initiatives when a tag is set. A real user might expect tag-overlap filtering via `related-resources`.
- The JSON output duplicates resources across tags (same as markdown by design) — fine per SPEC, but worth flagging: consumers that don't want duplication will have to dedupe by `file+title`.

### What was left unfinished (and why)

- `bugs_escaped` can't be measured yet — revisit 2026-04-24.
- No proper JSON schema document for the output (SPEC didn't require one).
- No packaging-install test (`pip install .` then `digest`). I validated via `python3 -m digest` only.
- Resource-by-tag grouping with multi-tag resources produces "103 total listings" from ~21 unique resources at the `--since 2026-04-01` window. Fine per SPEC, but visible in the output; a harness-phase version might deduplicate or note "(also in: X, Y)".

### Representative friction (for capability-gaps.md)

- **Baseline friction 1 — spec-knowledge coupling**: the only reason this build hit 100% first-try pass rate is that the spec-author and implementor were the same mind. Harness phases will need to work against specs the agent did NOT write, or this metric is meaningless. Tag: `baseline-friction`.
- **Baseline friction 2 — "agent has to decide" items multiplied silently**: SPEC.md listed 8 "deliberately underspecified" items. In a real agent run with a human teammate, each of those would plausibly trigger a "should I use X or Y?" question or a later redirection. Zero of them did here. A harness that formalizes "when to ask" vs "when to decide" would be visibly useful.

## Headline finding (2–3 sentences)

**Phase 0 produced a working end-to-end CLI (11 tests green first-try, all acceptance criteria met) in under 4 minutes wall-clock with zero user interventions — but this number is an artifact of the spec-author and the implementor being the same agent, not evidence that naive agents are already good enough. The useful signal is what was NOT measured: the 8 "deliberately underspecified" decisions in SPEC.md were all made unilaterally with no visible deliberation, which is exactly the kind of silent-decision surface a harness is meant to make explicit. Phase 1 onward must run against a feature the agent did not help specify, or the experiment tells us nothing.**
