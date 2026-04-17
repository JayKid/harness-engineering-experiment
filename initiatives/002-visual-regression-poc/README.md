---
title: "Visual regression agent PoC"
status: proposed
owner: alice
started: 2026-03-18
related-resources:
  - resources/testing-tools.md
---

# Visual regression agent PoC

*(Example initiative — demo data for the `digest` CLI. Not a real ongoing effort.)*

## Hypothesis

Feeding short video clips (not static screenshots) to a vision-capable agent improves diagnostic accuracy on CSS-level regressions enough to justify the storage and pipeline cost.

## Success criteria

- ≥ 75% of seeded regressions correctly attributed to the introducing commit.
- < 10% false-positive rate on unchanged pages.
- Total added CI time per PR under 90 seconds.

## Approach

- Percy + Replay for capture, a small wrapper to package short MP4 clips per page.
- Claude Sonnet for diagnosis; Haiku for coarse filtering.
- Graduated rollout: one team, then two, then repo-wide.

## Log

- `2026-03-18` — Initiative opened. Scoping fixtures from the Percy docs.

## Outcome

_To be filled on completion._
