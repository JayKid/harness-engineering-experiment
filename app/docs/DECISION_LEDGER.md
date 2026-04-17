# Decision ledger

Every "deliberately underspecified" item in `SPEC.md` or `ROADMAP.md` gets an entry here **before** the code that implements the decision. No silent unilateral calls.

## Entry template

The H3 heading MUST contain both a phase tag ("Phase N") and (for
feature-specific decisions) a feature tag ("F1", "F2", ...).
`scripts/lint_ledger.py` relies on both being present to pair the
entry with its spec section.

```markdown
### [ID] · Phase N · F<k> · YYYY-MM-DD · Short title

**Spec reference**: SPEC.md §X or ROADMAP.md §F<k> "deliberately underspecified" bullet Y.

**Options considered**:
- A) …
- B) …
- C) …

**Decision**: A, because …

**Revisit if**: …
```

---

## Retroactive ledger — Phase 0 decisions (backfilled)

These were made silently during the Phase 0 baseline build. Backfilled here in Phase 1 as part of the Map investment. From Phase 1 onward, ledger entries land before code.

### D00-1 · Phase 0 · 2026-04-17 · Default window when no `--since`/`--last-week` given

**Spec reference**: SPEC.md "Deliberately underspecified (agent has to decide)" — not explicitly listed but implied by the flag being optional.

**Options considered**:
- A) Error out if neither flag is set.
- B) Default to the last 7 days (same as `--last-week`).
- C) Print the full history.

**Decision**: B — matches "useful without flags" expectation for a digest tool that runs in cron.

**Revisit if**: users want to see lifetime history (add `--all` flag, don't change default).

### D00-2 · Phase 0 · 2026-04-17 · `--tag` × initiative interaction

**Spec reference**: SPEC.md §Commands — composability of `--tag` with initiative output is unspecified. Initiatives have no top-level `tags` field.

**Options considered**:
- A) Suppress initiatives when `--tag` is set.
- B) Include an initiative if any of its `related-resources` files has the tag in aggregate (requires cross-referencing).
- C) Include an initiative if any of its `related-resources` is a file that *contains* a resource block with that tag.

**Decision**: A — simplest correct-ish behavior; C is what a user probably wants long-term but is three-times the code and untested.

**Revisit if**: a real user asks for tag-aware initiative filtering.

### D00-3 · Phase 0 · 2026-04-17 · Exit code for malformed YAML frontmatter

**Spec reference**: SPEC.md acceptance criteria says "exits non-zero with a readable error on: malformed YAML frontmatter."

**Options considered**:
- A) Exit 1 (generic error).
- B) Exit 2 (conflicts with argparse's exit 2 for CLI errors).
- C) Exit 3 (dedicated code for data errors).

**Decision**: C — separates CLI-use errors (2) from data errors (3). Makes scripting the tool easier.

**Revisit if**: exit-code conventions change repo-wide.

### D00-4 · Phase 0 · 2026-04-17 · YAML parser: handwritten vs PyYAML

**Spec reference**: SPEC.md §"Deliberately underspecified" bullet 2.

**Options considered**:
- A) PyYAML — battle-tested, pulls in one dep.
- B) Handwritten stdlib regex parser constrained to the template shapes.
- C) `tomllib` (no — the files are YAML, not TOML).

**Decision**: B — frontmatter shape is narrow and flat; a dep would need a venv workflow which adds friction for a tool meant to run from any checkout. Fail loudly (`DigestParseError`) on shapes not covered.

**Revisit if**: templates start using nested structures, anchors, or multi-line strings.

---

## Phase 1 · F1 `--diff`

### D01-1 · Phase 1 · F1 · 2026-04-17 · Resource matching for diff

**Spec reference**: ROADMAP.md §F1 "Deliberately underspecified" bullet 1.

**Options considered**:
- A) Match by `url` only.
- B) Match by `(title, url)`.
- C) Match by `(file, url, title)` — the tuple that uniquely identifies a block across renames/duplicates.

**Decision**: C. `url` alone can collide when a single URL is referenced from multiple files. `(title, url)` is fine for current data but breaks the moment someone reuses a title with a different source file. `(file, url, title)` is cheap, unambiguous, and makes "moved to another file" show up as remove-and-add, which is correct semantics for a digest.

**Revisit if**: we add an explicit `id:` field to resource frontmatter.

### D01-2 · Phase 1 · F1 · 2026-04-17 · Initiative matching for diff

**Spec reference**: ROADMAP.md §F1 "Deliberately underspecified" bullet 2.

**Options considered**:
- A) Match by `id` (the numeric prefix from the folder name).
- B) Match by `title`.
- C) Match by `started` date.

**Decision**: A. IDs are stable across rename. Titles drift during refinement. `started` is useful as a secondary check but not as the key.

**Revisit if**: initiatives ever get renumbered.

### D01-3 · Phase 1 · F1 · 2026-04-17 · Sort order within each diff section

**Spec reference**: ROADMAP.md §F1 "Deliberately underspecified" bullet 3.

**Options considered**:
- A) Keep the tag-grouped-then-priority-then-date ordering used by the existing `--since` output.
- B) Flat by date within a section.
- C) Flat alphabetical by title.

**Decision**: A. Consistency with `--since` output reduces reader cognitive load; a diff is still a digest at its core.

**Revisit if**: F2 `--sort` overrides are introduced (then this decision becomes "diff inherits the user's --sort choice").

---

## Phase 2 · F2 `--sort` and `--limit`

### D02-1 · Phase 2 · F2 · 2026-04-17 · Where sort/limit live in the layer model

**Spec reference**: ROADMAP.md §F2 "Deliberately underspecified" bullet.

**Options considered**:
- A) CLI layer: `cli.py` does the sorting/limiting before calling formatter.
- B) Service layer: `formatter.py` takes `sort_key` and `limit` params.
- C) A new layer between CLI and service.

**Decision**: B. ARCHITECTURE.md dictates CLI is flag-parsing only; `lint_layers.py` would not reject A (CLI can import from anywhere) but the architecture doc treats CLI as a thin router. C is overkill for two parameters. Formatter is already the place that sorts and groups, so adding sort_key/limit to that code path is the smallest coherent change.

**Revisit if**: the number of rendering knobs grows past ~5, in which case collect them into a `RenderOptions` dataclass and consider a new "render strategy" concept.

### D02-2 · Phase 2 · F2 · 2026-04-17 · Default sort when `--sort` omitted

**Spec reference**: not listed as underspecified in ROADMAP, but surfaced by the exec-plan.

**Options considered**:
- A) Keep existing priority-then-date order (Phase 0 default).
- B) New default: date newest first (matches how most digests feel).

**Decision**: A. Preserves backward compatibility with Phase 0 output; avoids silently changing behavior for users who upgraded from Phase 0 or Phase 1 builds.

**Revisit if**: user feedback says priority-first feels arbitrary.

### D02-3 · Phase 2 · F2 · 2026-04-17 · `--limit` semantics with `--diff`

**Spec reference**: ROADMAP.md §F2 "applies per (section, tag)" phrasing — clear in intent, ambiguous on edge cases (empty tag bucket, tag where all resources were in the limit already).

**Options considered**:
- A) Limit applies post-diff, per (section, tag). If window B has 6 "agents" resources and all 6 are new, `--limit 3` shows 3.
- B) Limit applies pre-diff (before subtraction). Rarely what a user wants.
- C) Limit applies to the union but displayed per section.

**Decision**: A. Matches the literal spec phrasing and matches user intuition ("don't overwhelm me, per section, per tag").

**Revisit if**: the output becomes misleading because "3 shown out of 12" is silent (add a footer "… 9 more").

---

## Phase 3 · F3 `--trace`

### D03-1 · Phase 3 · F3 · 2026-04-17 · Severity field

**Spec reference**: ROADMAP.md §F3 "Deliberately underspecified" bullet 1.

**Options considered**:
- A) Add a `severity` field (`info`/`warn`/`error`) to every trace record.
- B) Omit severity entirely; derive it from the event name (`*.error` → error, else info).
- C) Add severity only on `*.error` events.

**Decision**: B. Redundant field costs bytes and agent attention with zero information; event names already carry semantics. Consumers that need severity can pattern-match on `event.endswith('.error')`.

**Revisit if**: we introduce non-error-ish warnings that don't fit the event-name scheme.

### D03-2 · Phase 3 · F3 · 2026-04-17 · Checksum on output.written

**Spec reference**: ROADMAP.md §F3 "Deliberately underspecified" bullet 2.

**Options considered**:
- A) Include SHA-256 of the rendered output in the `output.written` event.
- B) Include byte length only.
- C) Neither — just ts and event.

**Decision**: B. Byte length is enough for "something was emitted, roughly this big" diagnostics. SHA-256 adds cost (even stdlib's hashlib isn't free) for a feature no current consumer needs. If we later want reproducibility checks, we can add `sha256` without breaking the schema.

**Revisit if**: replayed trace analysis needs content verification.

### D03-3 · Phase 3 · F3 · 2026-04-17 · Schema stability across versions

**Spec reference**: ROADMAP.md §F3 "Deliberately underspecified" bullet 3.

**Options considered**:
- A) Declare the schema stable within a major version.
- B) Declare the schema unstable — consumers must re-validate every version.
- C) Version the schema: add a `v: 1` field to every line.

**Decision**: B, explicitly documented in `docs/TRACE_SCHEMA.md`. The tracer's consumer is the agent debugging this specific tool, not external log shippers. Over-committing to schema stability is a premature constraint; cheap to reverse later if external consumers show up.

**Revisit if**: an external consumer (metrics pipeline, log aggregator) starts parsing traces.

---

## Phase 4 · F4 `--exclude-tag` and `--author`

### D04-1 · Phase 4 · F4 · 2026-04-17 · Case sensitivity on --author

**Spec reference**: ROADMAP.md §F4 "Deliberately underspecified" bullet 1.

**Options considered**:
- A) Exact match (case-sensitive).
- B) Case-insensitive match.

**Decision**: B. GitHub-style usernames are conventionally case-insensitive ("Alice" and "alice" denote the same human). Matching the filesystem convention of repo owners reduces "I typed it wrong" frustration at zero implementation cost. Apply `.lower()` on both sides of the comparison.

**Note (added during Phase 4 multi-persona review)**: This intentionally diverges from `--tag` and `--exclude-tag` which are **case-sensitive**. Rationale: tags are user-authored labels where `Agents` and `agents` may legitimately be two different tags (up to the author's discipline), whereas authors are identities and one human should not be split across case variants. The inconsistency is a product decision, not a bug.

**Revisit if**: we later support non-owner author metadata where case distinguishes identities.

### D04-2 · Phase 4 · F4 · 2026-04-17 · --exclude-tag transitivity through initiatives' related-resources

**Spec reference**: ROADMAP.md §F4 "Deliberately underspecified" bullet 2.

**Options considered**:
- A) Non-transitive: `--exclude-tag` filters resources only; initiatives stand even if their related-resources reference an excluded tag.
- B) Transitive: an initiative is excluded if ALL its related-resources would be excluded.
- C) Partially transitive: an initiative drops related-resources that are excluded, but the initiative itself stays.

**Decision**: A. Transitivity makes the output inscrutable — "why did this initiative disappear?" takes a debugging round-trip. The user's mental model of `--exclude-tag` is "don't show me resources about X"; it's not "purge initiatives downstream of X". Option C is close to A in practice (we don't render an initiative's related-resources list as clickable items that would need filtering) — no-op.

**Revisit if**: F5 `--format condensed` starts rendering initiative related-resources inline.

---

## Phase 5 · F5 `--format condensed` + GC

### D05-1 · Phase 5 · F5 · 2026-04-17 · ANSI color in condensed output

**Spec reference**: ROADMAP.md §F5 "Deliberately underspecified" bullet 1.

**Options considered**:
- A) No ANSI, ever.
- B) ANSI when stdout is a TTY; plain text otherwise.

**Decision**: A, per ROADMAP acceptance criterion "no ANSI codes." The feature's use case is piping into agents/tools; the fewer rendering surprises, the better.

**Revisit if**: an explicit `--color` flag is introduced for human use.

### D05-2 · Phase 5 · F5 · 2026-04-17 · Deduplication of resources across tags in condensed

**Spec reference**: ROADMAP.md §F5 "Deliberately underspecified" bullet 2.

**Options considered**:
- A) One line per resource regardless of tag count.
- B) One line per (resource, tag) pair (i.e. same as current markdown group-by-tag).
- C) One line per resource but tags-column shows all tags joined.

**Decision**: C. The whole point of condensed is "scan a lot at once"; duplicating a resource under every tag defeats that. Showing all tags in one column preserves filter context without duplicating lines. Matches the acceptance-criteria line template.

**Revisit if**: the tags column becomes unreadable for resources with many tags (> 5).

### D05-3 · Phase 5 · F5 · 2026-04-17 · `--limit` semantics with `--format condensed`

**Spec reference**: ROADMAP.md §F2 defines `--limit` as "per tag in tag-grouped output; for --diff, per (section, tag)." `--format condensed` is a flat (not tag-grouped) output, so F2's definition doesn't obviously apply.

**Options considered**:
- A) Apply per-tag limit before dedup, then dedup across tags (preserves "show top 2 from each tag"; may return > N lines total).
- B) Apply limit as flat total-N cap after dedup.
- C) Ignore `--limit` for condensed.

**Decision**: B. Condensed's whole value is "scan a lot at once"; a flat N matches user intent ("show me at most N"). Option A produced 16 lines when the user asked for `--limit 2` — surprising and likely unwanted.

**Revisit if**: users want tag-stratified condensed (then introduce a `--limit-per-tag` flag rather than overloading `--limit`).

**Surfaced by**: test failure `test_condensed_limit` expected ≤ 2 lines but got 16. This is the first real test failure of the whole experiment — and it surfaced a genuine spec ambiguity that the `deliberately underspecified` section in ROADMAP did NOT flag. Feedback: specs should err on the side of listing more underspecified items rather than fewer. Logged as capability gap.
