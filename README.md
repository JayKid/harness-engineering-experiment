# harness-engineering-experiment

Exercised reference for the **harness engineering** experiment (April 2026): a six-phase study of whether progressively better harness investments produce a measurable delta over a naive "give the agent a goal" baseline, using a small Python CLI (`digest`) as the subject.

This repo is the **code + operational record** of the experiment. For the distilled write-up, adoption kit, and decision, see:

> **Distilled learnings:** [`adobe-rnd/dieci` → `projects/harness-engineering-experiment/`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment)
>
> - Case study: [`CASE_STUDY.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/CASE_STUDY.md)
> - Blog-post framing: [`BLOGPOST.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/BLOGPOST.md)
> - Slide deck: [`DECK.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/DECK.md)
> - Drop-in harness kit: [`harness-template/`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment/harness-template)
> - Beginner's lobby: [`GETTING_STARTED.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/GETTING_STARTED.md)

This README keeps the phase log and operational artifacts that back those claims.

## Hypothesis

Investing in harness components — a map-style `AGENTS.md`, in-repo plans, mechanically-enforced architecture, agent-legible app, agent-to-agent PR review, and recurring drift GC — produces a compounding reduction in human interventions per feature, and the resulting harness is portable to real team repos.

## Success criteria

### Quantitative (measured across phases in [`metrics/phases.md`](metrics/phases.md))

- At least **50% reduction in `interventions` per feature** between Phase 0 (baseline) and Phase 5.
- At least **30% reduction in `wall_clock_min`** per feature over the same range.
- **First-try lint/test pass rate ≥ 70%** by Phase 5 (starting point in Phase 0 will likely be much lower).

### Qualitative

- At least **10 concrete entries** in [`capability-gaps.md`](capability-gaps.md), each tied to a specific harness change.
- A drop-in harness template that installs in a real repo in **< 1 hour** — see [dieci → `harness-template/`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment/harness-template).
- A stakeholder who reads the case study can answer "should we invest?" without a follow-up meeting.

## Approach

The exercised app is the **Weekly Research Digest CLI** — see [`app/SPEC.md`](app/SPEC.md). It produces markdown digests of recently-added resources and initiatives. Bundled `resources/` and `initiatives/` at the repo root are example fixtures that let the CLI and its 66 tests run here self-contained; the original exercise ran against a sibling knowledge base.

**Tool consistency**: Cursor Agent Mode (Claude) was the executor across all phases.

### Phase plan

| Phase | Focus | Harness artifacts added | Primary metric |
| --- | --- | --- | --- |
| 0 Baseline | Naive build with NO harness under `app/`. | — (only `SPEC.md` + placeholder README) | Baseline numbers |
| 1 Map | ~100-line `app/AGENTS.md` + `app/docs/` skeleton (ARCHITECTURE, product-specs, exec-plans) | AGENTS-as-table-of-contents | Δ interventions vs Phase 0 |
| 2 Architecture-as-code | Layer model + 2–3 custom lints with remediation-oriented error messages | Lints, layer tests | Self-correction rate |
| 3 App legibility | Structured JSON logs the agent can grep, explicit `--trace` flag, fixture-driven test data | Log schema, `make repro` script | Bug-reproduction success rate |
| 4 Ralph Wiggum review | Multi-persona review via [`multi-agent-pr-review`](file:///Users/joselopez/.cursor/skills/multi-agent-pr-review/SKILL.md) skill; agent opens PR, responds to reviews, iterates | Review skill integration | Issues caught / missed |
| 5 Garbage collection | 3–5 "golden principles" as prose + lints; manual-trigger cleanup pass | Principles doc, cleanup prompt | Drift caught count |
| 6 Assemble | Extract case study, deck, and drop-in kit (now in [dieci](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment)). Decision doc. | Exportable kit | Final before/after chart |

### Session protocol (historical)

Every session ended with four updates:

1. Log bullet in this file's Log section.
2. Row in [`metrics/phases.md`](metrics/phases.md).
3. Any new entries in [`capability-gaps.md`](capability-gaps.md).
4. 2–3 sentence headline finding drafted into the matching deck slide's speaker notes.

## Log

_Append-only. Newest at the bottom._

- `2026-04-17` — Initiative created. Scaffold + Phase 0 baseline executed in one session.
- `2026-04-17` — **Phase 0 complete.** Naive build of the Weekly Research Digest CLI: 11/11 tests green first-try, all 7 acceptance criteria met, ~4 min wall-clock, 0 user interventions. **Big caveat**: spec-author and implementer were the same agent — the clean baseline is an artifact of that coupling, not evidence naive agents are "good enough." Three capability gaps logged. See [`metrics/baseline.md`](metrics/baseline.md) and [`capability-gaps.md`](capability-gaps.md).
- `2026-04-17` — Roadmap F1–F5 frozen in [`ROADMAP.md`](ROADMAP.md) + [`BIAS_DISCLOSURES.md`](BIAS_DISCLOSURES.md) written. Commit boundary between spec freeze and implementation.
- `2026-04-17` — **Phase 1 complete.** Added map-style [`app/AGENTS.md`](app/AGENTS.md), [`app/docs/ARCHITECTURE.md`](app/docs/ARCHITECTURE.md), [`app/docs/DECISION_LEDGER.md`](app/docs/DECISION_LEDGER.md) (with 4 retroactive Phase-0 entries + 3 new F1 entries), and [`app/docs/exec-plans/F1-diff.md`](app/docs/exec-plans/F1-diff.md). Implemented F1 `--diff`: 12 new tests, all green first-try. Timing (~4 min) indistinguishable from Phase 0 — this problem is too small for throughput to detect harness ROI; the value is in the surfaced decisions (3 ledger entries that would otherwise have been silent) and the portable navigation artifact. Three new capability-gap entries.
- `2026-04-17` — **Phase 2 complete.** Added architecture-as-code: [`app/scripts/lint_layers.py`](app/scripts/lint_layers.py) (AST-based layer check), [`app/scripts/lint_ledger.py`](app/scripts/lint_ledger.py) (phase-aware decision-ledger coverage), [`app/Makefile`](app/Makefile) (`lint`/`test`/`check`/`verify` targets). Implemented F2 `--sort`/`--limit`: 11 new tests + 3 F2 ledger entries (D02-1..3). First-time-we-ran-the-lints feedback loop was visibly valuable: 3 real issues surfaced (code-block false positive, token-collision false negative, ledger-heading tagging inconsistency). Agent self-corrected each without user input. Timing jumped to ~6.5 min (vs ~4 min baseline) BECAUSE the harness was doing its job — the overhead is the point. Four new capability-gap entries.
- `2026-04-17` — **Phase 3 complete.** Added app legibility: [`app/digest/trace.py`](app/digest/trace.py) (`Tracer` with `time_block` context manager, zero-cost when disabled), [`app/docs/TRACE_SCHEMA.md`](app/docs/TRACE_SCHEMA.md), [`app/scripts/repro.sh`](app/scripts/repro.sh) (one-command reproduction with `.trace.log`). Implemented F3 `--trace`: 10 new tests + 3 F3 ledger entries (D03-1..3). Wall-clock was ~3 min — fastest post-harness phase yet because the prior phases' artifacts (layer model, lint, ledger template, exec-plan format) slotted the new module in cleanly. One new capability-gap entry: lint_layers currently treats unknown modules as skip-not-fail. Deferred fix to Phase 5 cleanup.
- `2026-04-17` — **Phase 4 complete.** Implemented F4 `--exclude-tag`/`--author` (11 + 3 tests, 2 F4 ledger entries D04-1/2) and ran the "Ralph Wiggum" multi-persona review saved to [`phase-artifacts/phase4-review.md`](phase-artifacts/phase4-review.md). Reviewed as Security, Architect, DBA, Tester, Junior-dev personas. Found 1 issue per persona. All MED-severity findings addressed inline before commit; 1 MED deferred to Phase 5 cleanup. Three new capability-gap entries.
- `2026-04-17` — **Phase 5 complete.** Distilled 5 cross-cutting principles in [`app/docs/PRINCIPLES.md`](app/docs/PRINCIPLES.md). GC pass fixed the latent `lint_layers.py` silent-skip bug surfaced in Phase 3 + added its regression test. Implemented F5 `--format condensed` (12 tests) which produced the **first real test failure of the whole experiment** — a `--limit` semantics ambiguity NOT listed in ROADMAP's "deliberately underspecified" section. Fixed in-phase with a new ledger entry D05-3. Two new capability-gap entries. ~3 min wall-clock.
- `2026-04-17` — **Phase 6 complete — experiment concluded.** Case study, deck, and drop-in harness template extracted. All subsequently moved to [`adobe-rnd/dieci`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment) for team consumption; this repo remains the exercised reference + operational record.

## Outcome

**Status (2026-04-17)**: experiment concluded.

Six phases, six features, one small Python CLI. **66/66 tests green**, **0 user interventions** across all phases, **13 silent decisions made explicit**, **9 harness-caught issues**. The harness itself is ~2 hours of one-time authoring. Full write-up: [dieci → `CASE_STUDY.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/CASE_STUDY.md).

**Decision**: **Adopt** in real repos. See [dieci → `harness-template/INSTALL.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/harness-template/INSTALL.md).

### Known limitations

Single-developer, single-session, single-tool-combination, single-language (Python), single-domain (CLI), and spec-author-coupled to the implementer (partially corrected via frozen [`ROADMAP.md`](ROADMAP.md) + [`BIAS_DISCLOSURES.md`](BIAS_DISCLOSURES.md)). Quantitative numbers are noise-dominated at this scale; the qualitative signal (decisions surfaced, issues caught) is the main evidence.

## Running locally

```sh
cd app
python3 -m pip install -e .      # no external deps
make test                         # 66 tests, all green
make lint                         # runs scripts/lint_layers.py + lint_ledger.py
make check                        # lint + test
make verify                       # check + exercise the CLI end-to-end

python3 -m digest --help
python3 -m digest --format markdown --sort added --limit 5
```

Bundled `resources/` and `initiatives/` at the repo root are the example fixtures the CLI operates on here; pass `--repo <path>` to point the CLI at a different knowledge base.
