---
title: "Multi-agent PR review trial"
status: in-progress
owner: jose
started: 2026-04-05
related-resources:
  - resources/ai-agents.md
  - resources/testing-tools.md
---

# Multi-agent PR review trial

*(Example initiative — demo data for the `digest` CLI. Not a real ongoing effort.)*

## Hypothesis

A fan-out of persona-scoped review agents (Security, Architect, Tester, DBA, Junior Dev) surfaces classes of issues that a single-agent review misses, without meaningful increase in total review latency.

## Success criteria

- Each persona returns at least one unique finding across a sample of 5 representative PRs.
- False-positive rate per persona stays under 20% (by human grader).
- End-to-end review time stays under 5 minutes wall clock.

## Approach

- Cursor Agent Mode as the orchestrator, one subagent per persona.
- Each persona has a distinct system prompt + file-scope hint.
- Consolidate findings into one markdown review posted as a PR comment.

## Log

- `2026-04-05` — Initiative opened. Borrowing persona rubrics from harness-engineering-experiment Phase 4.
- `2026-04-12` — First run on sample PR; initial persona prompts too generic, splitting by file-pattern improved signal.

## Outcome

_To be filled on completion._
