#!/usr/bin/env bash
# Re-run a canonical digest invocation with --trace. Pipe stderr to
# .trace.log so the agent can inspect the full event stream without
# corrupting stdout (which is the rendered digest).
#
# Usage:  scripts/repro.sh
#         scripts/repro.sh --since 2026-04-01 --tag agents
#
# Output:
#   stdout → rendered digest (unchanged)
#   stderr → copied to both the terminal and .trace.log
#
# Harness purpose: makes the app legible to an agent in one command.
# No flags needed for the common case; the agent can then read
# .trace.log to understand what the tool did.

set -eu

APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$APP_DIR"

TRACE_LOG=".trace.log"

# Default invocation: --last-week markdown. Override by passing args.
if [[ $# -gt 0 ]]; then
  exec 3>&1
  python3 -m digest --trace "$@" 2> >(tee "$TRACE_LOG" >&2) >&3
  exec 3>&-
else
  exec 3>&1
  python3 -m digest --trace --last-week 2> >(tee "$TRACE_LOG" >&2) >&3
  exec 3>&-
fi
