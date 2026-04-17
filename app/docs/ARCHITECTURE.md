# Architecture

## Layer model

```
┌────────────────────────────────────────────┐
│  CLI layer  (digest/cli.py, __main__.py)   │  argv in, stdout/stderr out
├────────────────────────────────────────────┤
│  Service layer  (digest/formatter.py)      │  pure: filter, group, sort, render
├────────────────────────────────────────────┤
│  IO layer  (digest/parser.py, repo.py)     │  read the filesystem, raise DigestParseError
└────────────────────────────────────────────┘
```

### Dependency rules (enforced by the agent today; by lints in Phase 2)

- `cli` may import from `service` and `io`.
- `service` may import from `io` **only for dataclass types** (`Resource`, `Initiative`). It must not call IO functions.
- `io` may not import from `service` or `cli`.
- Nothing except `cli` may read `sys.argv`, `sys.stdout`, `sys.stderr`, or environment variables.
- Nothing except `io` may open files.

### Why these specific layers

- **CLI / service / IO** maps onto the only three real concerns in this app: "what did the user ask for," "how do we transform data into a response," and "where does the data come from." Fewer layers hide the mapping. More layers are overkill for ~400 LOC.
- Keeping the formatter pure makes it trivially testable — no mocks, no fixtures beyond dataclass instances.
- Keeping the parser pure (input: path and text; output: dataclasses or raise) means diff, trace, and future features can reuse the same parser without wrapping it.

## Error model

- `DigestParseError` for bad input (malformed YAML, missing fields, bad dates). Raised in `parser.py`, caught once in `cli.py` and rendered to stderr with exit 3.
- `RepoNotFoundError` (subclass of `FileNotFoundError`) for missing repo. Raised in `repo.py`, caught in `cli.py`, exit 2.
- `argparse.ArgumentError` / `ArgumentTypeError` for bad flags. Handled by argparse itself, exit 2.
- Any other exception is a bug and should propagate (Python will print a traceback and exit 1).

## Data model

Defined in `digest/parser.py`. Summary:

- `Resource(title, url, tags, added, source, priority, status, takeaway, file)`
- `Initiative(id, title, status, started, owner, related_resources, file)`

Both are frozen-equivalent (dataclasses without `frozen=True` but treated as immutable — never mutated after construction). Extending these requires updating `SPEC.md`'s frontmatter section AND this file.

## What NOT to build (architectural no-goes)

- No persistence layer. Every run parses the repo fresh. The delta between "re-parse every run" and "cache" is ~50ms on this repo; the complexity cost of a cache is not justified.
- No configuration files. All behavior via CLI flags.
- No plugins or dynamic imports.
- No threading / asyncio. The app is I/O-light and CPU-trivial.
