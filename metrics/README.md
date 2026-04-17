# Metrics

Definitions and collection methodology. These must stay stable across phases or the delta isn't meaningful.

## Columns

| Metric | Definition | How it's counted |
| --- | --- | --- |
| `phase` | 0–5 (6 is write-up, not measured). | — |
| `feature` | The feature the agent built this session. | Should reference a line in `app/SPEC.md`. |
| `session_date` | ISO date of the session. | — |
| `interventions` | Count of human edits to agent output + human redirective prompts beyond "continue" / "proceed". Does NOT count the initial goal-setting prompt. | Increment when: user hand-edits a file the agent wrote; user issues a prompt correcting direction (not "keep going"); user answers a blocking question from the agent. |
| `wall_clock_min` | Wall-clock minutes from "agent starts" to "agent commits" or "agent stops". | Timer starts with the first agent action after the goal prompt; stops at the commit or explicit stop. |
| `human_time_min` | Subset of wall-clock where the user was actively engaged (reviewing, steering, editing). | Honest self-report. When in doubt, round up. |
| `first_try_pass` | Percentage of agent file outputs that passed lint+tests on the first run, without modification. | Count the agent's first-commit files vs files that were changed before the build/tests passed. |
| `self_correction_rate` | Of failing lint/test runs, percentage that the agent fixed without human intervention. | Count error events in the agent's own loop. Excludes human-prompted fixes. |
| `token_cost_usd` | Approximate token spend for the session. | Best-effort: use Cursor's session indicator or the model vendor's usage page. Round to nearest $0.10. |
| `bugs_escaped` | Bugs found in the agent's output within 7 days after the session. | Filled a week later. Initially blank. |

## What counts as an "intervention"

This is the most-watched metric, so the definition must be tight.

- **Counts** (one intervention each):
  - User hand-edits any file the agent wrote, including trivially (renaming a variable, fixing a typo the agent made).
  - User sends a message that changes the agent's direction (e.g., "use SQLite instead", "don't use that library").
  - User answers a blocking question the agent asked (e.g., "do you want JSON or YAML config?").
  - User clicks "reject" on an agent proposal.
- **Does not count**:
  - The initial goal prompt that starts the session.
  - "Continue" / "proceed" / "go ahead" — these are rubber-stamps, not steering.
  - User reading the agent's output (review without editing is free).
  - Agent self-correcting from a lint or test failure (that's `self_correction_rate`).

## Where the timer starts and stops

- **Start**: first agent action (tool call, file write) after the initial goal prompt is sent.
- **Pause**: user walks away for > 5 minutes — pause the wall-clock.
- **Stop**: final commit, or explicit "stop" if no commit.
- **Write it down**: the timer is manual. Record in `baseline.md` / the phase entry.

## Token-cost estimation

Rough is fine. Order-of-magnitude matters, dollars-and-cents don't.

- If you have exact usage: use it.
- If not: estimate as `(approx input tokens + approx output tokens) × model pricing`. For Claude Opus 4.7 as of April 2026: `~$15/Mtok input, ~$75/Mtok output`.

## Files

- [`baseline.md`](baseline.md) — Phase 0 raw measurements (detailed, narrative-friendly format).
- [`phases.md`](phases.md) — Every phase in one table for comparison.
