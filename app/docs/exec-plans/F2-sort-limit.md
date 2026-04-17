# Exec plan — F2 `--sort` and `--limit`

**Spec**: [`../../../ROADMAP.md`](../../../ROADMAP.md) §F2.

## Acceptance checklist

- [ ] `--sort date` sorts newest first, stable tiebreak by title.
- [ ] `--sort priority` is high → medium → low, then newest within a priority.
- [ ] `--sort title` case-insensitive A→Z.
- [ ] `--limit N` applies per tag in tag-grouped output.
- [ ] `--limit N` with `--diff` applies per (section, tag).
- [ ] Invalid `--sort` value → argparse error, exit 2.
- [ ] `--sort`/`--limit` compose with `--since`, `--last-week`, `--diff`, `--tag`.
- [ ] At least one test per sort mode + a limit test.

## Design

### Where sort/limit live

**Formatter (service layer).** `digest/formatter.py` grows two optional params on the render functions and on `_group_by_tag`. `cli.py` does only flag parsing and passes the values through. This satisfies ARCHITECTURE.md's "no business logic in CLI" rule and keeps `lint_layers` green.

### CLI surface

```
--sort {priority,date,title}     # default: priority (backward-compat with Phase 0)
--limit N                        # int > 0; omitted → no limit
```

Both are global flags; they apply wherever tag groups render.

### Test plan

1. Unit test `_sort_resources(resources, key="date")` returns newest-first, stable by title.
2. Unit test priority ordering with same-priority tiebreak.
3. Unit test title ordering case-insensitive.
4. CLI test `--sort date` on real repo, exit 0.
5. CLI test `--sort priority` (default behavior preserved).
6. CLI test `--sort title` runs clean.
7. CLI test `--limit 3` on a tag where there are > 3 resources — section contains at most 3.
8. CLI test invalid `--sort xyz` → exit 2.

## Known gotchas

- Be careful with `_group_by_tag` — it sorts internally today. The new sort key must replace or extend that logic, not fight it.
- `--diff` paths currently call `_group_by_tag` transitively via `compute_diff`/`format_markdown_diff`. Confirm the sort key propagates.
