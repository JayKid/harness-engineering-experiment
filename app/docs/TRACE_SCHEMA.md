# Trace schema

Emitted when `digest --trace` is passed. One JSON object per line, written to
stderr. Schema is **unstable across versions** (ledger D03-3). Consumers must
re-validate against this file on every version bump.

## Fields on every record

| field | type | notes |
| --- | --- | --- |
| `ts` | string | ISO 8601 UTC with millisecond precision (`YYYY-MM-DDTHH:MM:SS.mmmZ`) |
| `event` | string | Dotted event name (see catalog below) |

Event-name suffix conventions: `.start` (begin), `.ok` (success + duration_ms),
`.error` (failure + duration_ms + error). No `severity` field by design — use
the `.error` suffix to detect failures (ledger D03-1).

## Event catalog

### parse.file.start

Emitted immediately before a file is parsed.

| field | type | notes |
| --- | --- | --- |
| `file` | string | Path relative to the repo root |

### parse.file.ok

Emitted after a file is parsed successfully.

| field | type | notes |
| --- | --- | --- |
| `file` | string | Same as parse.file.start |
| `duration_ms` | integer | Wall-clock ms since parse.file.start |
| `blocks` | integer | Number of frontmatter blocks found (resource files) |
| `initiative` | boolean | True if the file produced an Initiative (initiative READMEs) |

### parse.file.error

Emitted on parse failure. The tool then exits with code 3.

| field | type | notes |
| --- | --- | --- |
| `file` | string | Path relative to repo root |
| `duration_ms` | integer | Partial duration |
| `error` | string | Stringified `DigestParseError` |

### filter.applied

Emitted once per filter that the CLI resolved.

| field | type | notes |
| --- | --- | --- |
| `kind` | string | `since`, `until`, `tag`, `limit`, `sort`, `exclude_tag`, `author` |
| `value` | any | The resolved value. **Usually a scalar** (e.g. `"2026-04-01"` for since, `"agents"` for tag). **For repeatable filters** (`exclude_tag`), value is an array of scalars (e.g. `["agents", "mcp"]`). Consumers must handle both shapes. |

### diff.computed

Emitted once when `--diff` is resolved.

| field | type | notes |
| --- | --- | --- |
| `window_a` | [string, string] | Start/end ISO dates |
| `window_b` | [string, string] | Start/end ISO dates |
| `added_in_b` | integer | Total added count (resources + initiatives) |
| `only_in_a` | integer | Total only-in-A count |

### output.written

Emitted after stdout write.

| field | type | notes |
| --- | --- | --- |
| `format` | string | `markdown` or `json` (F5 adds `condensed`) |
| `bytes` | integer | Byte length of the rendered payload (ledger D03-2; no checksum) |

## Consumer guidance

- **Trace may echo user-supplied values** (everything passed to `--tag`, `--exclude-tag`, `--author`). If you pipe `.trace.log` to a shared destination, treat its contents as the user's CLI invocation — don't assume sanitization.
- Parse line by line. Each line is self-contained JSON; never split.
- An agent debugging a slow run can `rg '\.ok' .trace.log | jq '{file, duration_ms}'` to spot outliers.
- An agent debugging a bad output can read `diff.computed` to confirm the window resolution matches its mental model before digging into the formatter.
- An agent doing a replay diff between runs can compare the event sequence line-by-line; identical sequences up to `ts` and `duration_ms` indicate structurally identical runs.
