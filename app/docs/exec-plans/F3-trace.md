# Exec plan — F3 `--trace`

**Spec**: [`../../../ROADMAP.md`](../../../ROADMAP.md) §F3.

## Acceptance checklist

- [ ] `--trace` on: every stderr line is valid JSON (no partial lines).
- [ ] `--trace` off: no stderr output except real errors.
- [ ] `scripts/repro.sh` re-runs a known-good invocation with `--trace` → log.
- [ ] Test captures `--trace` stderr, parses every line, asserts expected events appear.
- [ ] ≥ 1 ledger entry per underspecified ROADMAP bullet for F3.

## Design

### New module — `digest/trace.py` (IO layer)

`Tracer` class. Three states:

- **Disabled (default)**: `emit()` is a no-op. Zero cost.
- **Enabled** via `Tracer(enabled=True, stream=sys.stderr)`: `emit(event, **fields)` writes a JSON line to `stream`.

Stable fields on every record: `ts` (ISO 8601 UTC, milliseconds), `event` (dotted name).

The `trace.py` module lives in the IO layer (it writes to a stream), so it can be imported by service or cli. But it receives the stream from the caller — it does NOT read `sys.stderr` on its own. This keeps the "only cli touches stdio" rule intact: cli creates the Tracer, cli passes it down.

### Event catalog (stable within this version)

- `parse.file.start` — `{file}`
- `parse.file.ok` — `{file, blocks, duration_ms}` (resource files) / `{file, duration_ms, initiative: bool}` (initiatives)
- `parse.file.error` — `{file, error}`
- `filter.applied` — `{kind, value}` for each filter (since, tag, exclude_tag later, etc.)
- `diff.computed` — `{window_a, window_b, added_in_b, only_in_a}` (counts)
- `output.written` — `{format, bytes}`

### Instrumentation sites

- `parser.iter_resources` / `iter_initiatives` — accept optional `tracer` param, emit `parse.file.*`.
- `cli.main` — create Tracer at entry, emit `filter.applied` for each resolved filter, emit `output.written` after `sys.stdout.write`.
- `formatter.compute_diff` — accept optional `tracer`, emit `diff.computed`.

### `scripts/repro.sh`

One-line convenience wrapper. Runs a canonical invocation with `--trace` and tees stderr to `.trace.log` for agent inspection.

## Test plan

1. Unit test: disabled Tracer.emit produces no writes.
2. Unit test: enabled Tracer writes one JSON-parseable line per emit.
3. CLI test: `--trace` with `--last-week`, capture stderr, `json.loads` each line, assert expected event set contains `parse.file.start`, `parse.file.ok`, `output.written`.
4. CLI test: no `--trace`, stderr is empty on happy path.

## Known gotchas

- Don't accidentally write trace to stdout (would corrupt the markdown/json payload).
- `duration_ms` must be monotonic — use `time.perf_counter`.
- Don't emit events for every single resource block; file-level granularity is enough.
