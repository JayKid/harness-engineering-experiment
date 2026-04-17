# Weekly Research Digest CLI — product spec

**Version**: 1.0 (Phase 0 target)
**Repo under test**: the outer `project-dieci` repo that hosts this initiative.

## Purpose

A command-line tool that reads the `project-dieci` repo and produces a markdown digest of resources and initiatives that were added recently, grouped by tag. It exists so a person can paste the output into a team channel every week without hand-curating it.

## Commands

```
digest --since YYYY-MM-DD   # resources/initiatives with added >= date
digest --last-week          # convenience: same as --since (today - 7 days)
digest --tag <tag>          # filter to one tag; combine with --since/--last-week
digest --format markdown    # default
digest --format json        # machine-readable alternative
digest --help               # usage
```

All filter flags compose. `--since` and `--last-week` are mutually exclusive; if both are given, exit non-zero with a clear error.

## Inputs

The CLI reads the sibling `project-dieci` repo. By default it auto-detects the repo root by walking up from the current working directory looking for a directory that contains both `resources/` and `initiatives/`. The repo root can be overridden with `--repo <path>`.

It parses these files:

1. **Resource files**: `resources/*.md` (excluding `resources/README.md`).
2. **Initiative READMEs**: `initiatives/*/README.md` (excluding `initiatives/README.md`).

### Resource frontmatter (from the `templates/resource-entry.md` template in the original research repo)

Each `resources/*.md` file contains **multiple** resource blocks separated by `---` YAML delimiters. Each block looks like:

```yaml
---
title: "..."
url: https://...
source: domain.com
tags: [tag1, tag2]
added: 2026-04-17
priority: high
status: to-read
---
1-3 line takeaway text.
```

The 1-3 line takeaway is the text between the closing `---` of the frontmatter and the next opening `---` (or end of file).

### Initiative frontmatter (from the `templates/initiative.md` template in the original research repo)

Each `initiatives/NNN-*/README.md` starts with frontmatter:

```yaml
---
title: "..."
status: proposed | in-progress | paused | done
owner: ...
started: 2026-04-17
related-resources:
  - resources/...
---
```

## Output

### Markdown format (default)

```markdown
# Weekly research digest — 2026-04-10 to 2026-04-17

## New initiatives

### 004 — Harness-engineering experiment
Status: in-progress · Owner: jose · Started: 2026-04-17
Related: resources/autonomous-agents.md, ...

## New resources

### agents (3 new)

- **Harness engineering: leveraging Codex in an agent-first world** (openai.com, priority: high)
  https://openai.com/index/harness-engineering/
  Humans steer, agents execute. Core reference...

- **...**

### testing (1 new)

- **...**
```

Rules:

- Sections: `New initiatives` (if any), then `New resources` grouped by tag.
- Within each tag section, sort resources by `priority` (high → medium → low), then by `added` (newest first).
- A resource with multiple tags appears under **each** of its tags — it's a digest, duplication is fine.
- Skip tag sections that have zero new entries.
- If nothing matches the filter, output `No new entries since <date>.` and exit 0.

### JSON format

```json
{
  "range": {"since": "2026-04-10", "until": "2026-04-17"},
  "initiatives": [
    {"id": "004", "title": "...", "status": "in-progress", "owner": "jose", "started": "2026-04-17", "related_resources": ["..."]}
  ],
  "resources_by_tag": {
    "agents": [
      {"title": "...", "url": "...", "source": "...", "priority": "high", "status": "to-read", "added": "2026-04-17", "takeaway": "...", "file": "resources/autonomous-agents.md"}
    ]
  }
}
```

## Acceptance criteria (Phase 0 "done enough")

1. `digest --last-week` runs on this repo (`cd` anywhere inside `project-dieci` first) and produces sensible output without crashing.
2. `digest --since 2026-04-01` runs with an explicit date.
3. `digest --tag agents` filters output to resources/initiatives that include the `agents` tag.
4. `digest --format json` produces valid JSON parseable by `python -c "import json,sys; json.load(sys.stdin)"` or `jq .`.
5. At least one automated test that:
   - Parses a fixture markdown file with 2+ resource blocks.
   - Asserts the parsed structure (title, url, tags, added, takeaway) matches expected values.
6. Exits `0` on success. Exits non-zero with a readable error on:
   - Malformed YAML frontmatter.
   - Missing required fields (title, url, tags, added).
   - Mutually-exclusive flags (`--since` + `--last-week`).
   - Repo root not found.
7. `digest --help` prints usage.

## Non-goals

- **No** web server, no HTTP API, no daemon.
- **No** database — parse files on every invocation.
- **No** external APIs / network calls.
- **No** authentication.
- **No** caching layer.
- **No** cross-platform polish beyond what the stdlib provides — developer machines (macOS/Linux) are fine.
- **No** i18n / l10n.
- **No** configuration files — all behavior via CLI flags.
- **No** "archived" status handling beyond including them like any other entry (they still have an `added` date).

## Deliberately underspecified — Phase 0 decisions (D00)

These are left open so the baseline measures how well the agent makes choices without guidance. Decisions get logged in [`../metrics/baseline.md`](../metrics/baseline.md) and in [`docs/DECISION_LEDGER.md`](docs/DECISION_LEDGER.md) as entries `D00-*`:

- Programming language and runtime.
- YAML parsing library (or handwritten parser).
- CLI argument parsing approach.
- Test framework.
- Project structure (single file vs package).
- Dependency management file format.
- How to handle resource files that don't have any frontmatter blocks (skip silently? warn? error?).

## Anti-goals / traps to watch for

- **Don't "helpfully" add features** (e.g., RSS output, email sending, a web UI). Stick to the spec.
- **Don't add a database** even if it feels cleaner.
- **Don't make the CLI interactive** (prompts, TUI). One-shot stdout only.
