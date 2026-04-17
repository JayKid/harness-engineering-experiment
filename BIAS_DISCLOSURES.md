# Bias disclosures

The validity of this experiment depends on acknowledging what it is *not* measuring. Readers of the results — especially the DECK and CASE_STUDY — should internalize this file first.

## The big confound: single continuous session

The canonical design would run each phase in a separate session with a context wipe between them, with a **different** agent (or at least a fresh agent instance) per phase, against specs the implementing agent did not help author.

This experiment violates all three:

1. **One continuous agent session runs all phases.** There is no context wipe. Memory of Phase 0's stack choices and SPEC interpretations bleeds into Phase 1–5. This biases later phases to *look* like harness artifacts are helping, when really the agent has just "been here before."
2. **The agent that will implement F1–F5 is the same agent that authored `app/SPEC.md`, `ROADMAP.md`, and the harness artifacts.** Decision-ledger entries, lint rules, and review prompts are all written by the same mind, then "applied" by the same mind.
3. **The user did not supply the specs.** A human teammate would produce genuinely ambiguous specs, not specs instrumented to exercise specific harness capabilities.

### What to do about it

- **Do not** present intervention counts from phases 1–5 as directly comparable to phase 0 in the headline chart without this asterisk attached.
- **Do** compare the *structure* of what each phase produced: which problems got surfaced, which harness artifacts caught which issues, and whether the artifacts feel portable to a real repo.
- **Do** highlight capability-gap entries as the primary output. Those are claims about "here is a real friction a harness addresses" — those survive the confounds.

## Other biases

### Small problem surface

The Weekly Research Digest CLI is ~400 LOC and has a simple domain (parse markdown, filter, render). Real team codebases are 10,000× larger and have cross-cutting concerns (auth, persistence, background jobs, caching, multi-service boundaries). Harness investments that look expensive here may pay for themselves many times over in a real repo; investments that look cheap here may scale badly.

### Single language and tool

Python 3 + stdlib, run via Cursor Agent Mode (Claude Opus 4.7). Results may not transfer to a TypeScript/Node repo with a TypeScript-aware model, to a polyglot repo, or to a setup without Cursor's particular context-assembly behavior.

### Author-measures-own-work

The person designing the experiment, building the harness, and evaluating the results is the same person. There is no neutral evaluator. Metric definitions in `metrics/README.md` are written to be falsifiable, but the call of "did this phase move the needle?" is ultimately subjective here.

### Metric rubber-banding

`interventions` is a self-reported count. In a single-agent session it can degenerate to "0" because there is no human to intervene. Where relevant, I substitute proxies: number of self-corrections, number of undo-and-retry attempts, number of decisions checkpointed via the decision ledger. These are documented in each phase's entry.

### Token-cost is an estimate

I don't have an API-usage readout for this session. Costs reported are rough order-of-magnitude using Claude Opus 4.7 list prices × guessed token counts. Useful for "a lot vs a little" comparisons, not for budget planning.

## What the reader should do with this file

Before citing any number from `metrics/phases.md` externally, read this file, then read the corresponding phase's notes in `metrics/baseline.md` (Phase 0) or that phase's dedicated notes block in `CASE_STUDY.md` (Phases 1–5). The full story is never just the number.
