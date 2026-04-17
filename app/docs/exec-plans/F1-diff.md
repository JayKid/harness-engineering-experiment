# Exec plan — F1 `--diff`

**Spec**: [`../../../ROADMAP.md`](../../../ROADMAP.md) §F1.

## Acceptance checklist (from ROADMAP)

- [ ] `--diff A..B C..D` returns two sections: "Added in window B" and "Only in window A".
- [ ] Empty sections render as "(none)" or equivalent; exit 0.
- [ ] Overlapping windows → exit non-zero with clear error.
- [ ] Malformed window string → exit non-zero with clear error.
- [ ] `--diff` mutually exclusive with `--since` and `--last-week`.
- [ ] `--tag` filters both sides consistently.
- [ ] JSON format has top-level `added_in_b` and `only_in_a` arrays.
- [ ] At least one test comparing two fixture windows.

## Ledger entries to write before coding

See `../DECISION_LEDGER.md` entries D01-1, D01-2, D01-3.

## Design

### CLI surface

```
--diff <window-a> <window-b>
```

Add a window type `_parse_window("YYYY-MM-DD..YYYY-MM-DD") -> (date, date)`. Add two positional-ish values to the `--diff` flag using `nargs=2`.

Mutex: extend the existing mutually-exclusive group in `cli.build_parser` to include `--diff`.

### Dispatcher

`cli.main` branches:

- If `--diff`: call `formatter.build_diff(resources, initiatives, window_a, window_b, tag)` → pair of (initiatives_b, resources_added, initiatives_a_only, resources_only_a). Render with `format_markdown_diff` or `format_json_diff`.
- Else: existing path.

### Layer boundary

All diff logic lives in `formatter.py` (service layer). `cli.py` only routes flags and picks the renderer. `parser.py` is untouched.

### Matching rules

See ledger D01-1: match resources by `(file, url, title)` tuple, initiatives by `id`.

## Test plan

1. Two fixture windows with partial overlap in resources — assert added_in_b lists the new one and only_in_a lists the removed one.
2. Overlapping windows → CLI exits non-zero, stderr contains "overlap".
3. Malformed window → exit non-zero.
4. JSON shape test — `added_in_b` and `only_in_a` keys present.
5. `--diff` + `--since` → mutex error.

## Known gotchas

- Window boundaries are inclusive on both ends per ROADMAP; watch the off-by-one.
- When a resource has multiple tags, it still appears once per diff side; duplicate-across-tags grouping is a presentation concern inside the section, not a matching concern.
