#!/usr/bin/env python3
"""Enforce: every 'deliberately underspecified' bullet in a spec file has a
matching entry in docs/DECISION_LEDGER.md.

Scans SPEC.md and ../ROADMAP.md for lines matching the underspecified-items
sections. For each such section, requires at least one ledger entry tagged
with the section's phase/feature identifier.

This is a coverage lint, not a style one. An agent reading the failure
should learn WHERE to add entries and WHY the check exists.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
INITIATIVE_ROOT = APP_ROOT.parent
SPEC = APP_ROOT / "SPEC.md"
ROADMAP = INITIATIVE_ROOT / "ROADMAP.md"
LEDGER = APP_ROOT / "docs" / "DECISION_LEDGER.md"

# Section headings tagged with "(Phase N)" for N > current phase are skipped.
PHASE_TAG_RE = re.compile(r"\(\s*Phase\s+(\d+)\s*\)", re.IGNORECASE)

# A section is "underspecified" if it has a heading matching these markers.
SECTION_HEADERS = re.compile(
    r"^###?\s*(Deliberately underspecified.*|Known gotchas.*)\b",
    re.IGNORECASE,
)
BULLET_RE = re.compile(r"^\s*[-*]\s+")


def _strip_fenced_code(lines: list[str]) -> list[str]:
    """Return a copy of `lines` with fenced code blocks replaced by blank lines.

    Fenced code can contain what looks like markdown headings ('## ...') that
    would otherwise fool the section tracker. Replace rather than drop so line
    numbers stay aligned for any downstream caller.
    """
    out: list[str] = []
    in_fence = False
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return out


def find_underspecified_sections(path: Path) -> list[tuple[str, int]]:
    """Return (surrounding-heading, bullet-count) for each underspecified section."""
    if not path.exists():
        return []
    lines = _strip_fenced_code(path.read_text(encoding="utf-8").splitlines())
    # Track the most-recent level-1/2 heading so we can attribute a section.
    last_h1h2 = ""
    results: list[tuple[str, int]] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("# ") or line.startswith("## "):
            last_h1h2 = line.lstrip("# ").strip()
        if SECTION_HEADERS.match(line):
            count = 0
            i += 1
            while i < len(lines) and not lines[i].startswith("##"):
                if BULLET_RE.match(lines[i]):
                    count += 1
                i += 1
            if count > 0:
                results.append((last_h1h2 or "(top-level)", count))
            continue
        i += 1
    return results


def _section_match_tokens(section_id: str) -> list[str]:
    """Extract the tokens a ledger heading must contain to be considered a match.

    We explicitly look for feature tags ("F1".."F9") and phase tags ("Phase N")
    and explicit ledger prefixes ("D00", "D01", ...). We do NOT fall back to
    bare digits — that causes false positives where D01-2 matches an F2 section.
    """
    tokens: list[str] = []
    tokens += re.findall(r"\bF\d+\b", section_id)
    tokens += [f"Phase {m}" for m in re.findall(r"\bPhase\s+(\d+)\b", section_id, re.IGNORECASE)]
    tokens += re.findall(r"\bD\d{2,}\b", section_id)
    return tokens


def ledger_entry_count(section_id: str) -> int:
    """How many ledger H3 entries reference this section's tags?

    A ledger entry matches if its heading contains ALL distinct kinds of
    tokens extracted from the section (e.g. both the feature tag F1 AND the
    phase tag 'Phase 1' must be present if both are in the section id).

    If no tokens are extractable, fall back to requiring a substring match
    on the first 3 words of the section id (for backward-compat on ad-hoc
    sections like retroactive ledgers).
    """
    if not LEDGER.exists():
        return 0
    text = LEDGER.read_text(encoding="utf-8")
    tokens = _section_match_tokens(section_id)
    if not tokens:
        fallback = " ".join(section_id.split()[:3])
        return sum(
            1 for h in re.findall(r"^###\s+(.+)$", text, re.MULTILINE)
            if fallback.lower() in h.lower()
        )
    count = 0
    for heading in re.findall(r"^###\s+(.+)$", text, re.MULTILINE):
        h = heading.lower()
        if all(tok.lower() in h for tok in tokens):
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--current-phase",
        type=int,
        default=int(os.environ.get("CURRENT_PHASE", "99")),
        help=(
            "Skip sections tagged (Phase N) for N > current-phase. "
            "Defaults to env var CURRENT_PHASE, else 99 (no skipping)."
        ),
    )
    args = parser.parse_args()

    problems: list[str] = []
    skipped: list[str] = []
    sections: list[tuple[Path, str, int]] = []
    for path in (SPEC, ROADMAP):
        for section_id, bullet_count in find_underspecified_sections(path):
            sections.append((path, section_id, bullet_count))

    for path, section_id, bullet_count in sections:
        m = PHASE_TAG_RE.search(section_id)
        if m and int(m.group(1)) > args.current_phase:
            skipped.append(f"{section_id} (future: Phase {m.group(1)} > {args.current_phase})")
            continue
        entries = ledger_entry_count(section_id)
        if entries == 0:
            problems.append(
                f"{path.relative_to(APP_ROOT.parent.parent.parent)}: section '{section_id}' "
                f"has {bullet_count} underspecified bullet(s) but zero matching ledger entries."
            )

    if not problems:
        suffix = ""
        if skipped:
            suffix = f" ({len(skipped)} future-phase section(s) skipped)"
        if not sections:
            print("lint_ledger: ok (no underspecified sections found)")
        else:
            checked = len(sections) - len(skipped)
            print(f"lint_ledger: ok ({checked} covered{suffix})")
        return 0

    print("lint_ledger: FAIL", file=sys.stderr)
    for p in problems:
        print(f"  {p}", file=sys.stderr)
    print(
        "\nHow to fix:\n"
        "  1. Open app/docs/DECISION_LEDGER.md.\n"
        "  2. For each flagged section above, add at least one ledger entry\n"
        "     describing your decision. Follow the 'Entry template' at the\n"
        "     top of DECISION_LEDGER.md (spec reference, options considered,\n"
        "     decision, revisit-if).\n"
        "  3. The heading of each entry should mention the spec section's\n"
        "     feature or phase tag (e.g. 'F2', 'Phase 3') so this lint can\n"
        "     pair them automatically.\n"
        "  4. If you believe a flagged section has NO decisions to make\n"
        "     (rare), delete the 'Deliberately underspecified' block from\n"
        "     the spec — don't add a placeholder ledger entry.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
