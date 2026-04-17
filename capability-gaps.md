# Capability gaps log

Append-only list of things the agent couldn't do, couldn't figure out, or got wrong — each paired with the harness change that addressed it. The juicy artifact of the experiment. Pick the best 5 for the DECK in Phase 6.

## Entry template

Copy when adding a new entry:

```markdown
### YYYY-MM-DD · Phase N · Short title

**Gap**: What the agent couldn't do or got wrong.

**Evidence**: Link to PR, log snippet, file path, or screenshot.

**Fix in harness**: What we added/changed in the harness to address it.

**Cost**: ~X min of human time (one-time) / ~Y min per feature (ongoing).

**Generalizable?**: Yes / No — because …

**Tags**: `baseline-friction` | `context-problem` | `tool-gap` | `lint-needed` | `review-needed` | `doc-needed`
```

---

## Log

_Append new entries below. Newest at the bottom._

### 2026-04-17 · Phase 0 · Spec-author vs implementor coupling

**Gap**: The agent wrote the SPEC and then "built from" the SPEC in the same session. First-try pass rate hit 100% in part because there were no real spec ambiguities to negotiate. This is an experimental-design problem, not a runtime gap, but it will distort every subsequent phase's delta if not corrected.

**Evidence**: `metrics/baseline.md` confounds section. 0 interventions, 0 test failures, 0 clarifying questions — unrealistic in a team setting.

**Fix in harness**: From Phase 1 onward, the agent extends the app with a feature described in a spec fragment the agent did *not* author in the same session (either commit a new spec and then start a fresh session, or have a human draft the feature spec before the agent runs).

**Cost**: One-time. ~10 min of discipline per phase (commit-boundary hygiene).

**Generalizable?**: Yes — any self-measured agent-productivity experiment needs a similar firewall between spec authorship and implementation.

**Tags**: `baseline-friction`, `experimental-design`

### 2026-04-17 · Phase 0 · Silent unilateral decisions on underspecified items

**Gap**: `SPEC.md` listed 8 deliberately-underspecified items ("agent has to decide"). The agent resolved all 8 without surfacing deliberation, a clarifying question, or a "here are the tradeoffs" note — decisions went straight into code. Two of them (default window when no flag is given; `--tag` × initiative interaction) are plausibly wrong without user input.

**Evidence**: `metrics/baseline.md` → "Stack decisions made by the agent" table has 8 rows, zero of which was checkpointed during the session.

**Fix in harness**: Phase 1 `AGENTS.md` includes an explicit "decision ledger" section that the agent must append to before writing code for any item the spec flags as underspecified. Phase 2 adds a lint that scans `SPEC.md` for `_deliberately underspecified_` markers and fails the build until every item has a matching ledger entry.

**Cost**: One-time harness write (~30 min). Ongoing: ~1 min per underspecified item at implementation time.

**Generalizable?**: Yes. Enforced decision-logging is cheap and makes silent-failure modes visible.

**Tags**: `baseline-friction`, `context-problem`, `lint-needed`, `doc-needed`

### 2026-04-17 · Phase 0 · Expected-fail verification commands poison `&&` chains

**Gap**: Shell verification of "should exit non-zero" behaviors (mutex flags, malformed inputs) short-circuited `&&`-chained validation scripts and forced re-running the remaining steps individually. The agent didn't anticipate this and had to backtrack.

**Evidence**: Terminal output — second verification block returned "exit 2" after mutex check and silently skipped the malformed-YAML test.

**Fix in harness**: Phase 3 ships a `make verify` (or `scripts/verify.sh`) that wraps expected-fail cases in `if ! …; then echo "expected to fail — ok"; fi` and keeps going. Documented in `AGENTS.md` so the agent reaches for it instead of reinventing.

**Cost**: One-time (~15 min). Ongoing savings: 1–2 rounds of re-running per session.

**Generalizable?**: Yes — every project with negative-path tests hits this.

**Tags**: `tool-gap`

### 2026-04-17 · Phase 1 · AGENTS.md-as-map vs AGENTS.md-as-rulebook

**Gap**: First-draft `AGENTS.md` (written without harness experience) would have been a rulebook — a pile of "always X, never Y" clauses. Drafting it as a table of contents pointing to concrete files was measurably faster to consume later when implementing F1. The Code Map section in particular replaced ~3 hypothetical "where does this belong?" questions that the agent would have otherwise had to answer on the fly.

**Evidence**: `app/AGENTS.md` as committed is 100% pointers + one-liners; zero rules stated as imperatives. Compare to `AGENTS.md` at the outer project-dieci repo root (rule-heavy) — both valid, different purpose.

**Fix in harness**: Use a map-style AGENTS.md when the concern is navigation (large repo, many files); use a rules-style AGENTS.md when the concern is conventions (single domain, lots of per-file discipline). Most teams need both, in different files.

**Cost**: One-time (~20 min to write). Ongoing: ~0 — it's read, not edited.

**Generalizable?**: Yes, strongly. This is the single cheapest harness investment per minute of agent time it saves.

**Tags**: `doc-needed`

### 2026-04-17 · Phase 1 · Decision ledger is cheap and catches silent decisions

**Gap**: Phase 0 had 4 silent unilateral decisions (default window, tag×initiative interaction, parse-error exit code, YAML parser choice). Phase 1 had 3 (resource matching, initiative matching, sort within diff). All 3 Phase 1 decisions were checkpointed in `docs/DECISION_LEDGER.md` *before* code was written. The act of writing the ledger entry for D01-1 (resource matching) surfaced the real issue: matching by `url` alone would silently collide, which wouldn't have been caught until the bug filed a week later. The ledger entry made it a 30-second decision instead of a future production bug.

**Evidence**: `app/docs/DECISION_LEDGER.md` entries D01-1, D01-2, D01-3; each has "Options considered" showing the alternatives the agent actively weighed.

**Fix in harness**: Keep the ledger. Phase 2 adds a lint that grep's SPEC/ROADMAP for "deliberately underspecified" markers and fails if any doesn't have a ledger entry.

**Cost**: ~5 min per feature to write the entries.

**Generalizable?**: Yes. Lightweight RFCs in disguise, scoped to individual decisions rather than whole designs.

**Tags**: `context-problem`, `doc-needed`, `lint-needed`

### 2026-04-17 · Phase 1 · Harness setup cost is front-loaded; phase timings can't detect it

**Gap**: Phase 1 wall-clock (~4 min) is indistinguishable from Phase 0 (~4 min). This sounds like "harness didn't help" but is actually "problem is too small for throughput to be the right metric." The harness cost (writing AGENTS.md, ARCHITECTURE.md, DECISION_LEDGER.md, exec-plan) took ~half the session; if it pays back at all, it pays back in Phases 2–5 (and in a real team repo on Phase N for large N).

**Evidence**: `metrics/phases.md` rows 0 and 1 are ~identical on every quantitative column.

**Fix in harness**: Expect this. Add a new column to `phases.md` tracking "harness authoring minutes" vs "feature implementation minutes" starting Phase 2 so the split is legible.

**Cost**: Free (metric change).

**Generalizable?**: Yes. Any team measuring harness ROI needs to decompose the cost/benefit by phase.

**Tags**: `experimental-design`

### 2026-04-17 · Phase 2 · Lints must skip fenced code blocks

**Gap**: `scripts/lint_ledger.py` naively tracked `##` headings line-by-line. A `##` inside a fenced code block in `ROADMAP.md` (part of a markdown sample showing F1 output) was treated as a real section, producing a phantom "Only in window A" section the lint demanded ledger entries for.

**Evidence**: First `make lint` run under Phase 2 surfaced the false positive immediately.

**Fix in harness**: `_strip_fenced_code()` helper that replaces fenced-block lines with blanks before section parsing. Five lines of code; one regression test could not have covered this scenario without the real ROADMAP.md file.

**Cost**: One-time (~5 min to detect + fix).

**Generalizable?**: Yes. Any lint that scans markdown must handle fenced code.

**Tags**: `lint-needed`, `tool-gap`

### 2026-04-17 · Phase 2 · Token-based matching needs word boundaries and disambiguation

**Gap**: First draft of `ledger_entry_count()` matched section tokens via `tok.lower() in heading.lower()`. This let a bare `2` match any heading containing "D01-2" → F2 section passed the coverage check even with no D02-* entries.

**Evidence**: Second lint run, before the fix, reported 3 covered sections with only F1 actually covered. Required running `CURRENT_PHASE=1` and `CURRENT_PHASE=2` side-by-side to spot.

**Fix in harness**: Rewrote `_section_match_tokens()` to extract only structured tags (`\bF\d+\b`, `\bPhase \d+\b`, `\bD\d{2,}\b`). No bare-digit fallback. Require ALL extracted tokens to be present in a matching heading, not ANY. Fixed the D01-* headings to include `F1` as a tag so they'd still match.

**Cost**: One-time (~10 min). Caused retrofit of 3 existing ledger entries to include feature tags — cheap because there were only 3.

**Generalizable?**: Yes. Any "A references B" lint needs structured, disambiguated tags — not substring coincidence.

**Tags**: `lint-needed`

### 2026-04-17 · Phase 2 · Layer-lint error messages should carry remediation

**Gap**: A traditional lint error says "cli/formatter.py imports parser." That's a fact. An agent reading it has to infer: is the fix to move code, to rearrange the imports, to relax the layer rule? Each inference costs a round-trip.

**Evidence**: `scripts/lint_layers.py` currently has ~20 lines of "how to fix" text dedicated to remediation — longer than the violation itself.

**Fix in harness**: Error format "{file}: '{mod}' ({my_layer}) imports '{imp}' ({target_layer}) — not allowed." plus a 4-step "How to fix" block covering: read the architecture doc, move the caller to an appropriate layer, invert the dependency, or (last resort) amend the layer rules WITH ledger entry. Same treatment for `lint_ledger.py`.

**Cost**: One-time (~10 min per lint). Pays back the first time an agent hits the error.

**Generalizable?**: Yes, very. This is the single cheapest harness improvement with the biggest "the agent did the right thing without asking" payoff.

**Tags**: `lint-needed`, `doc-needed`

### 2026-04-17 · Phase 3 · Layer lint needs a registry-update reminder when adding new modules

**Gap**: `scripts/lint_layers.py` has a hardcoded `LAYER` dict mapping module names to layers. When Phase 3 added `digest/trace.py`, the lint silently ignored it (the dict miss → `continue`). Nothing failed, nothing warned. An undisciplined agent could add a rogue module that silently bypasses the layer rules.

**Evidence**: First run after adding `trace.py` passed the lint even though no one had declared its layer. Only caught because I explicitly registered it after noticing.

**Fix in harness**: The lint should treat unknown `digest.*` modules as an error, not a skip. Alternatively, derive the LAYER mapping from a declaration file inside each layer directory (`digest/io/`, `digest/service/`, etc.). Deferred to a follow-up because the Phase 3 scope is already full.

**Cost**: ~5 min to fix today (flip skip to fail). Not done in this session to avoid scope creep; logged here for Phase 5 or the harness-template phase.

**Generalizable?**: Yes. Any config-as-code harness needs "unknown → error" not "unknown → skip."

**Tags**: `lint-needed`, `tool-gap`

### 2026-04-17 · Phase 3 · Structured tracing + repro script collapse debugging cost

**Gap**: Before Phase 3, an agent debugging a slow digest run would have to either add `print()` statements (breaks stdout) or attach a profiler. Post-Phase-3, `./scripts/repro.sh` produces `.trace.log`, which `rg '\.ok' | jq` on turns into a timing histogram in two commands.

**Evidence**: Manual test — `./scripts/repro.sh --since 2026-04-01 --format json`. 28 trace events, all parseable, stdout clean.

**Fix in harness**: This IS the fix. The portable pattern is: (1) a Tracer that's a no-op when disabled, zero-cost on the hot path; (2) instrumentation at layer boundaries (parser, filter, output), not line-by-line; (3) a canonical `scripts/repro.sh` so the agent has one command to reproduce a run and get a log.

**Cost**: ~45 min to add (Tracer + instrumentation + schema doc + tests + repro.sh).

**Generalizable?**: Extremely. The cheapest "make your app legible to agents" investment. Works in any language with JSON and stderr.

**Tags**: `tool-gap`, `doc-needed`

### 2026-04-17 · Phase 4 · Multi-persona review must include "I found nothing" as a signal

**Gap**: Standard multi-persona review rubrics (Security/Architect/DBA/Tester/Junior) are asymmetric — some personas always find something, others often don't. Running DBA on a persistence-less app yields "N/A" every time, which looks like the persona isn't earning its slot. But the *confirmation* that "no database was silently introduced" is itself valuable signal.

**Evidence**: `phase-artifacts/phase4-review.md` DBA section. A template that forced a "nothing found" finding to the trashcan would have silently dropped that signal.

**Fix in harness**: Make the persona rubric explicitly include "N/A" as a valid finding with INFO severity, and include a success-confirmation line ("no [concern] detected; verified by [method]"). Document this in the `multi-persona-review` skill template.

**Cost**: One-time (~5 min to amend the rubric).

**Generalizable?**: Yes. Any structured review needs a way to say "nothing here" without looking like the reviewer skipped the check.

**Tags**: `experimental-design`, `doc-needed`

### 2026-04-17 · Phase 4 · Review-as-part-of-phase changes intervention semantics

**Gap**: Self-review finds real issues (4 in this case — 3 MED, 1 LOW). If those issues land as "review fixed before commit," they don't show up in `interventions` or `bugs_escaped`. They DO show up as "fixes applied from review" in the review doc. The current metrics table doesn't have a column for this.

**Evidence**: Phase 4 row in `phases.md` has an ad-hoc note in the `notes` column that won't surface in any comparison chart.

**Fix in harness**: Add a `review_fixes` column to `phases.md` from Phase 4 onward. For prior phases (0–3) fill with 0. Makes "harness caught it pre-commit" visible as a distinct category from "user caught it" (interventions) or "tests caught it" (self-correction).

**Cost**: 5 min to amend the metric definitions.

**Generalizable?**: Yes, highly. Any agent-driven workflow that includes self-review should measure pre-commit catches distinctly.

**Tags**: `experimental-design`

### 2026-04-17 · Phase 4 · Review rubric calibration check

**Gap**: Running five personas across several phases is cheap for a small PR; it is not cheap if every persona has to find something. Noise from forced findings would erode trust in the review.

**Evidence**: Phase 4's review found exactly one category of issue per persona (security input-validation note, architect consistency doc, DBA nothing-found, tester coverage gaps, junior-dev help text clarity). That's plausibly healthy — not "everyone found 10 issues" (forced) nor "most found nothing" (rubric miscalibrated).

**Fix in harness**: Add a review-rubric-calibration line at the end of each phase's review doc: "if any persona finds **zero** issues for N consecutive phases, drop or replace it." This self-corrects the rubric over time.

**Cost**: One line per phase.

**Generalizable?**: Yes.

**Tags**: `experimental-design`, `doc-needed`

### 2026-04-17 · Phase 5 · `deliberately underspecified` sections don't cover everything they should

**Gap**: The ROADMAP.md §F5 section listed "ANSI color?" and "tag dedup?" as underspecified — but NOT the semantics of `--limit` when applied to a non-tag-grouped format. A test failure (the experiment's first) revealed this gap.

**Evidence**: `test_condensed_limit` asked for 2 lines with `--limit 2` and got 16. `--limit` was defined in F2 as "per tag in tag-grouped output" and F5 silently inherited it without clarifying that condensed is NOT tag-grouped. D05-3 documents the resulting flat-limit decision.

**Fix in harness**: Author should bias toward listing MORE underspecified items rather than fewer. Possible lint: detect when a new feature reuses a parameter from a prior feature's spec with incompatible semantics. Too heavy for now; cheaper fix is an author-facing checklist.

**Cost**: Checklist item = free. Semantic-compatibility lint = half-day.

**Generalizable?**: Yes. The failure mode ("inherited parameter, different semantics, no ledger") is universal.

**Tags**: `doc-needed`, `spec-gap`

### 2026-04-17 · Phase 5 · Silent-skip was a latent harness bug

**Gap**: `lint_layers.py` silently skipped any `digest.*` module not in its `LAYER` dict. I noticed the risk in Phase 3 when adding `digest/trace.py` (manually registered) but deferred the fix. A new author could have added a module and the lint would have passed.

**Evidence**: Phase 5 reproduced the issue with a test (`test_unregistered_module_fails_lint`). Before the fix, the test would not fail — the lint would exit 0 on an unregistered module.

**Fix in harness**: Lint now fails with an `[unregistered module]` line and dedicated "How to fix" guidance. Lesson distilled in PRINCIPLES.md §5 ("Unknown means fail, not skip").

**Cost**: 15 lines of code + one test.

**Generalizable?**: Yes — any config-as-code lint (layer rules, ledger coverage, eslint config) should audit itself for silent-skip branches.

**Tags**: `lint-needed`, `harness-bug`
