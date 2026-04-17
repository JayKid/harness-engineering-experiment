# Principles

Five principles distilled from the Phase 0 → Phase 5 experiment. Each is a short imperative plus the phase where its value became obvious. These live inside the app because the app is the test-bed; the outer initiative's harness-template/ carries the cross-repo version.

## 1. Every silent decision is a future bug. Ledger it.

When the spec says "deliberately underspecified" (or the feature spec has a gap the agent is tempted to resolve unilaterally), write a `D__` ledger entry **before** the code. `scripts/lint_ledger.py` enforces coverage.

*Surfaced in*: Phase 0 (4 silent decisions in the baseline) → Phase 1 (3 explicit ledger entries caught a url-only matching bug before it was written).

## 2. Error messages are an agent-to-agent API. Write them like one.

Tool failures must include a "How to fix" block: a numbered sequence of actions that references the authoritative doc, bans the obvious-but-wrong shortcut, and completes with zero round-trips to a human.

*Surfaced in*: Phase 2. `lint_layers.py` and `lint_ledger.py` error messages got more agent-remediation text than actual error text. Three real issues were self-corrected without user input because the fix steps were in the output.

## 3. Make the app legible at layer boundaries, not line-by-line.

Instrument at parse.file, filter.applied, diff.computed, output.written. Don't instrument inside a loop. The `Tracer.time_block` context manager with stderr JSON-lines is enough for an agent to build a mental model of the run.

*Surfaced in*: Phase 3. `scripts/repro.sh` + `rg '\.ok' .trace.log | jq '{file, duration_ms}'` turned "how do I debug this" into a one-liner.

## 4. "Nothing found" is a finding. Keep the persona slot.

In multi-persona review, a persona that reports "N/A — confirmed no [concern] was introduced" is earning its slot. It proves the status quo held. Only drop a persona if it finds **zero** issues across multiple consecutive phases.

*Surfaced in*: Phase 4. DBA persona against a persistence-less app correctly returned N/A; the review doc preserves that as INFO severity rather than dropping the persona.

## 5. Unknown means fail, not skip.

Any config-as-code lint that encounters an unregistered artifact (module, rule, flag) must **fail** with a remediation message, not silently skip. Skipping is the mechanism by which rogue artifacts bypass the harness.

*Surfaced in*: Phase 3 (noticed the gap — `digest/trace.py` nearly slipped past `lint_layers.py`). Fixed in Phase 5 (unknown `digest.*` modules now fail the lint).

## Anti-principles (watch for these)

- **Don't author the spec and implement it in the same session** without marking it as a confound. The Phase 0 baseline hit 100% first-try tests specifically because of this coupling — see `BIAS_DISCLOSURES.md`.
- **Don't let phase timings be your primary metric on small problems.** Phase 0 and Phase 1 wall-clock were indistinguishable. The harness's value showed up as decisions-caught, not minutes-saved.
- **Don't measure self-review interventions as "user interventions."** They're different categories. `phases.md` tracks them separately.
