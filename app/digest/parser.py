"""Minimal YAML-frontmatter parser for project-dieci resource and initiative files.

Scope is deliberately narrow: we only need to parse the specific shapes produced
by templates/resource-entry.md and templates/initiative.md. We do NOT implement
full YAML. Supported scalar shapes:

    key: "quoted string"
    key: unquoted string
    key: 2026-04-17            # returned as datetime.date
    key: [item1, item2]        # inline list
    key:                       # block list (list items on following lines)
      - item1
      - item2

Anything we don't recognize raises DigestParseError so surprises are loud.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterator

from digest.trace import Tracer


class DigestParseError(ValueError):
    """Raised when a file can't be parsed per the supported shapes."""


@dataclass
class Resource:
    title: str
    url: str
    tags: list[str]
    added: date
    source: str | None = None
    priority: str | None = None
    status: str | None = None
    takeaway: str = ""
    file: str = ""  # repo-relative path of the source file


@dataclass
class Initiative:
    id: str                     # "004"
    title: str
    status: str
    started: date
    owner: str | None = None
    related_resources: list[str] = field(default_factory=list)
    file: str = ""              # repo-relative path of the source README


ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _parse_scalar(value: str) -> str | date | list[str]:
    """Parse a scalar YAML value. Handles strings (quoted or not), dates, inline lists."""
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip('"').strip("'") for item in inner.split(",")]
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    if ISO_DATE.match(value):
        year, month, day = (int(p) for p in value.split("-"))
        return date(year, month, day)
    return value


def _parse_frontmatter(lines: list[str]) -> dict[str, object]:
    """Parse a list of YAML lines (without the surrounding `---`) into a dict."""
    data: dict[str, object] = {}
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        # top-level keys only — indented lines are consumed by their parent
        if line.startswith(" ") or line.startswith("\t"):
            raise DigestParseError(
                f"Unexpected indented line at top level: {line!r}"
            )
        if ":" not in line:
            raise DigestParseError(f"Line is not key: value: {line!r}")
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if value == "":
            # block list follows: consume subsequent `  - item` lines
            items: list[str] = []
            i += 1
            while i < len(lines):
                sub = lines[i].rstrip("\n")
                if not sub.strip():
                    i += 1
                    continue
                if not (sub.startswith(" ") or sub.startswith("\t")):
                    break
                stripped = sub.lstrip()
                if not stripped.startswith("- "):
                    raise DigestParseError(
                        f"Expected block-list item starting with '- ', got: {sub!r}"
                    )
                items.append(stripped[2:].strip().strip('"').strip("'"))
                i += 1
            data[key] = items
            continue
        data[key] = _parse_scalar(value)
        i += 1
    return data


# ---------------------------------------------------------------------------
# Resource file parsing
# ---------------------------------------------------------------------------

def parse_resource_file(path: Path, repo_root: Path) -> list[Resource]:
    """Parse a resources/*.md file; return list of Resource entries.

    Resource files contain zero-or-more `---`-delimited blocks. A block is
    valid only if it has a frontmatter body (opening `---`, lines, closing
    `---`). Free-form prose outside blocks is ignored.
    """
    text = path.read_text(encoding="utf-8")
    rel = path.relative_to(repo_root).as_posix()
    resources: list[Resource] = []

    # Split into segments delimited by lines that are exactly `---`.
    # segments at even indices are "outside", odd indices are "inside" a block.
    # But that's only true if the file starts with `---`. Our resource files
    # have a prose header first, so the first `---` we see opens a block.
    segments = re.split(r"(?m)^---\s*$", text)
    # segments[0] is everything before the first `---` — prose. Discard.
    # Then pairs (frontmatter, body) follow: segments[1], segments[2], segments[3], segments[4], ...
    idx = 1
    while idx < len(segments):
        frontmatter_raw = segments[idx]
        body_raw = segments[idx + 1] if idx + 1 < len(segments) else ""
        idx += 2
        fm_lines = frontmatter_raw.splitlines()
        # trim leading/trailing blank lines
        fm_lines = _strip_blank_edges(fm_lines)
        if not fm_lines:
            continue  # empty delimiter pair
        try:
            fm = _parse_frontmatter(fm_lines)
        except DigestParseError as e:
            raise DigestParseError(f"{rel}: {e}") from e
        takeaway = body_raw.strip().split("\n---", 1)[0].strip()
        try:
            resources.append(
                Resource(
                    title=_require_str(fm, "title", rel),
                    url=_require_str(fm, "url", rel),
                    tags=_require_list(fm, "tags", rel),
                    added=_require_date(fm, "added", rel),
                    source=_opt_str(fm, "source"),
                    priority=_opt_str(fm, "priority"),
                    status=_opt_str(fm, "status"),
                    takeaway=takeaway,
                    file=rel,
                )
            )
        except DigestParseError:
            raise
    return resources


# ---------------------------------------------------------------------------
# Initiative file parsing
# ---------------------------------------------------------------------------

INITIATIVE_DIR_RE = re.compile(r"^(\d{3,})-")


def parse_initiative_file(path: Path, repo_root: Path) -> Initiative | None:
    """Parse an initiatives/NNN-*/README.md; return Initiative or None if no frontmatter."""
    text = path.read_text(encoding="utf-8")
    rel = path.relative_to(repo_root).as_posix()
    if not text.lstrip().startswith("---"):
        return None
    # strip leading whitespace, then split the first two `---` delimiters
    text = text.lstrip()
    segments = re.split(r"(?m)^---\s*$", text, maxsplit=2)
    # segments: ['', frontmatter, body]
    if len(segments) < 2:
        return None
    fm_lines = _strip_blank_edges(segments[1].splitlines())
    if not fm_lines:
        return None
    try:
        fm = _parse_frontmatter(fm_lines)
    except DigestParseError as e:
        raise DigestParseError(f"{rel}: {e}") from e

    folder_name = path.parent.name
    m = INITIATIVE_DIR_RE.match(folder_name)
    initiative_id = m.group(1) if m else folder_name

    return Initiative(
        id=initiative_id,
        title=_require_str(fm, "title", rel),
        status=_require_str(fm, "status", rel),
        started=_require_date(fm, "started", rel),
        owner=_opt_str(fm, "owner"),
        related_resources=_opt_list(fm, "related-resources"),
        file=rel,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_blank_edges(lines: list[str]) -> list[str]:
    start = 0
    end = len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]


def _require_str(fm: dict, key: str, rel: str) -> str:
    if key not in fm:
        raise DigestParseError(f"{rel}: missing required field '{key}'")
    value = fm[key]
    if not isinstance(value, str):
        raise DigestParseError(f"{rel}: '{key}' must be a string, got {type(value).__name__}")
    return value


def _require_list(fm: dict, key: str, rel: str) -> list[str]:
    if key not in fm:
        raise DigestParseError(f"{rel}: missing required field '{key}'")
    value = fm[key]
    if not isinstance(value, list):
        raise DigestParseError(f"{rel}: '{key}' must be a list, got {type(value).__name__}")
    return value


def _require_date(fm: dict, key: str, rel: str) -> date:
    if key not in fm:
        raise DigestParseError(f"{rel}: missing required field '{key}'")
    value = fm[key]
    if not isinstance(value, date):
        raise DigestParseError(
            f"{rel}: '{key}' must be an ISO date (YYYY-MM-DD), got {value!r}"
        )
    return value


def _opt_str(fm: dict, key: str) -> str | None:
    value = fm.get(key)
    return value if isinstance(value, str) else None


def _opt_list(fm: dict, key: str) -> list[str]:
    value = fm.get(key)
    return value if isinstance(value, list) else []


# ---------------------------------------------------------------------------
# Iterators over a repo
# ---------------------------------------------------------------------------

def iter_resources(repo_root: Path, tracer: Tracer | None = None) -> Iterator[Resource]:
    resources_dir = repo_root / "resources"
    if not resources_dir.is_dir():
        return
    tracer = tracer or Tracer(enabled=False)
    for path in sorted(resources_dir.glob("*.md")):
        if path.name == "README.md":
            continue
        rel = path.relative_to(repo_root).as_posix()
        tracer.emit("parse.file.start", file=rel)
        with tracer.time_block("parse.file", file=rel) as fields:
            items = parse_resource_file(path, repo_root)
            fields["blocks"] = len(items)
        yield from items


def iter_initiatives(repo_root: Path, tracer: Tracer | None = None) -> Iterator[Initiative]:
    initiatives_dir = repo_root / "initiatives"
    if not initiatives_dir.is_dir():
        return
    tracer = tracer or Tracer(enabled=False)
    for child in sorted(initiatives_dir.iterdir()):
        if not child.is_dir():
            continue
        readme = child / "README.md"
        if not readme.exists():
            continue
        rel = readme.relative_to(repo_root).as_posix()
        tracer.emit("parse.file.start", file=rel)
        with tracer.time_block("parse.file", file=rel) as fields:
            parsed = parse_initiative_file(readme, repo_root)
            fields["initiative"] = parsed is not None
        if parsed is not None:
            yield parsed
