"""Markdown and JSON formatters for the digest output."""
from __future__ import annotations

import json
from collections import OrderedDict
from dataclasses import asdict
from datetime import date
from typing import Iterable

from digest.parser import Initiative, Resource


PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

SORT_KEYS = ("priority", "date", "title")


class DigestUsageError(ValueError):
    """Raised for user-input problems the CLI surfaces as a clean message.

    CLI catches this and exits non-zero; not for bugs, not for data errors.
    """


def _priority_rank(p: str | None) -> int:
    if p is None:
        return 99
    return PRIORITY_ORDER.get(p, 99)


def _resource_key(r: Resource) -> tuple[str, str, str]:
    # Matches ledger D01-1: (file, url, title) uniquely identifies a block.
    return (r.file, r.url, r.title)


def _initiative_key(i: Initiative) -> str:
    # Matches ledger D01-2: initiative id is the stable key.
    return i.id


def _windows_overlap(a: tuple[date, date], b: tuple[date, date]) -> bool:
    a_start, a_end = a
    b_start, b_end = b
    return not (a_end < b_start or b_end < a_start)


def compute_diff(
    resources: Iterable[Resource],
    initiatives: Iterable[Initiative],
    window_a: tuple[date, date],
    window_b: tuple[date, date],
    tag: str | None,
    exclude_tags: list[str] | None = None,
    author: str | None = None,
) -> dict:
    """Return a dict with 'added_in_b', 'only_in_a' groups (resources + initiatives).

    Matching: resources by (file, url, title); initiatives by id (see ledger D01-1/2).
    Within each side, we reuse the existing tag-grouped sort (ledger D01-3).

    Raises DigestUsageError on overlapping windows (ROADMAP F1 acceptance).
    """
    if _windows_overlap(window_a, window_b):
        raise DigestUsageError(
            f"windows overlap: {window_a[0]}..{window_a[1]} and "
            f"{window_b[0]}..{window_b[1]}"
        )

    resources = list(resources)
    initiatives = list(initiatives)
    in_a_resources = filter_resources(resources, window_a[0], window_a[1], tag, exclude_tags)
    in_b_resources = filter_resources(resources, window_b[0], window_b[1], tag, exclude_tags)
    in_a_initiatives = filter_initiatives(initiatives, window_a[0], window_a[1], author)
    in_b_initiatives = filter_initiatives(initiatives, window_b[0], window_b[1], author)
    # When tag is set, initiatives are suppressed — matches D00-2.
    if tag is not None:
        in_a_initiatives = []
        in_b_initiatives = []

    keys_a_resources = {_resource_key(r) for r in in_a_resources}
    keys_b_resources = {_resource_key(r) for r in in_b_resources}
    keys_a_initiatives = {_initiative_key(i) for i in in_a_initiatives}
    keys_b_initiatives = {_initiative_key(i) for i in in_b_initiatives}

    added_b_resources = [r for r in in_b_resources if _resource_key(r) not in keys_a_resources]
    only_a_resources = [r for r in in_a_resources if _resource_key(r) not in keys_b_resources]
    added_b_initiatives = [i for i in in_b_initiatives if _initiative_key(i) not in keys_a_initiatives]
    only_a_initiatives = [i for i in in_a_initiatives if _initiative_key(i) not in keys_b_initiatives]

    return {
        "window_a": window_a,
        "window_b": window_b,
        "added_in_b": {
            "resources": added_b_resources,
            "initiatives": added_b_initiatives,
        },
        "only_in_a": {
            "resources": only_a_resources,
            "initiatives": only_a_initiatives,
        },
    }


def filter_resources(
    resources: Iterable[Resource],
    since: date,
    until: date,
    tag: str | None,
    exclude_tags: list[str] | None = None,
) -> list[Resource]:
    excluded = set(exclude_tags or [])
    out: list[Resource] = []
    for r in resources:
        if r.added < since or r.added > until:
            continue
        if tag is not None and tag not in r.tags:
            continue
        if excluded and any(t in excluded for t in r.tags):
            continue
        out.append(r)
    return out


def filter_initiatives(
    initiatives: Iterable[Initiative],
    since: date,
    until: date,
    author: str | None = None,
) -> list[Initiative]:
    author_lc = author.lower() if author else None
    out: list[Initiative] = []
    for i in initiatives:
        if not (since <= i.started <= until):
            continue
        if author_lc is not None and (i.owner or "").lower() != author_lc:
            continue
        out.append(i)
    return out


def _sort_key(sort_by: str):
    """Return a key function for sorting resources per ledger D02-1/2/3."""
    if sort_by == "priority":
        return lambda r: (_priority_rank(r.priority), -r.added.toordinal(), r.title.lower())
    if sort_by == "date":
        return lambda r: (-r.added.toordinal(), r.title.lower())
    if sort_by == "title":
        return lambda r: (r.title.lower(),)
    raise DigestUsageError(f"unknown sort key: {sort_by!r}")


def _group_by_tag(
    resources: list[Resource],
    sort_by: str = "priority",
    limit: int | None = None,
) -> "OrderedDict[str, list[Resource]]":
    """Duplicate resources across their tags; sort within each tag group; apply per-tag limit."""
    buckets: dict[str, list[Resource]] = {}
    for r in resources:
        for t in r.tags:
            buckets.setdefault(t, []).append(r)
    key = _sort_key(sort_by)
    for t in buckets:
        buckets[t].sort(key=key)
        if limit is not None:
            buckets[t] = buckets[t][:limit]
    return OrderedDict(sorted(buckets.items()))


def format_markdown(
    initiatives: list[Initiative],
    resources: list[Resource],
    since: date,
    until: date,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    lines: list[str] = []
    header = f"# Weekly research digest — {since.isoformat()} to {until.isoformat()}"
    if tag:
        header += f" (tag: `{tag}`)"
    lines.append(header)
    lines.append("")

    if not initiatives and not resources:
        lines.append(f"No new entries since {since.isoformat()}.")
        return "\n".join(lines) + "\n"

    if initiatives:
        lines.append("## New initiatives")
        lines.append("")
        for i in initiatives:
            lines.append(f"### {i.id} — {i.title}")
            meta = f"Status: {i.status}"
            if i.owner:
                meta += f" · Owner: {i.owner}"
            meta += f" · Started: {i.started.isoformat()}"
            lines.append(meta)
            if i.related_resources:
                lines.append("Related: " + ", ".join(i.related_resources))
            lines.append("")

    if resources:
        lines.append("## New resources")
        lines.append("")
        for tag_name, items in _group_by_tag(resources, sort_by=sort_by, limit=limit).items():
            lines.append(f"### {tag_name} ({len(items)} new)")
            lines.append("")
            for r in items:
                meta_bits: list[str] = []
                if r.source:
                    meta_bits.append(r.source)
                if r.priority:
                    meta_bits.append(f"priority: {r.priority}")
                meta = f" ({', '.join(meta_bits)})" if meta_bits else ""
                lines.append(f"- **{r.title}**{meta}")
                lines.append(f"  {r.url}")
                if r.takeaway:
                    lines.append(f"  {r.takeaway}")
                lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def format_markdown_diff(
    diff: dict,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    wa = diff["window_a"]
    wb = diff["window_b"]
    header = f"# Diff: {wa[0].isoformat()}..{wa[1].isoformat()}  →  {wb[0].isoformat()}..{wb[1].isoformat()}"
    if tag:
        header += f" (tag: `{tag}`)"
    lines: list[str] = [header, ""]

    def _render_side(title: str, bucket: dict) -> None:
        res = bucket["resources"]
        inits = bucket["initiatives"]
        n_res = len(res)
        n_ini = len(inits)
        lines.append(f"## {title} ({n_res} resources, {n_ini} initiatives)")
        lines.append("")
        if n_res == 0 and n_ini == 0:
            lines.append("(none)")
            lines.append("")
            return
        if inits:
            lines.append("### Initiatives")
            lines.append("")
            for i in inits:
                lines.append(f"- **{i.id} — {i.title}** · {i.status} · started {i.started.isoformat()}")
            lines.append("")
        if res:
            for tag_name, items in _group_by_tag(res, sort_by=sort_by, limit=limit).items():
                lines.append(f"### {tag_name} ({len(items)} new)")
                lines.append("")
                for r in items:
                    meta_bits: list[str] = []
                    if r.source:
                        meta_bits.append(r.source)
                    if r.priority:
                        meta_bits.append(f"priority: {r.priority}")
                    meta = f" ({', '.join(meta_bits)})" if meta_bits else ""
                    lines.append(f"- **{r.title}**{meta}")
                    lines.append(f"  {r.url}")
                lines.append("")

    _render_side("Added in window B", diff["added_in_b"])
    _render_side("Only in window A", diff["only_in_a"])
    return "\n".join(lines).rstrip() + "\n"


def format_json_diff(
    diff: dict,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    def _apply(resources: list[Resource]) -> list[Resource]:
        # Flatten grouped view back to a deduplicated-by-key list preserving
        # sort order. For JSON we don't duplicate across tags.
        ordered: list[Resource] = []
        seen: set[tuple[str, str, str]] = set()
        for _tag, items in _group_by_tag(resources, sort_by=sort_by, limit=limit).items():
            for r in items:
                key = (r.file, r.url, r.title)
                if key in seen:
                    continue
                seen.add(key)
                ordered.append(r)
        return ordered

    def _r(r: Resource) -> dict:
        return {
            "title": r.title,
            "url": r.url,
            "source": r.source,
            "priority": r.priority,
            "status": r.status,
            "added": r.added.isoformat(),
            "tags": list(r.tags),
            "takeaway": r.takeaway,
            "file": r.file,
        }

    def _i(i: Initiative) -> dict:
        return {
            "id": i.id,
            "title": i.title,
            "status": i.status,
            "owner": i.owner,
            "started": i.started.isoformat(),
            "related_resources": list(i.related_resources),
            "file": i.file,
        }

    wa = diff["window_a"]
    wb = diff["window_b"]
    payload = {
        "window_a": {"since": wa[0].isoformat(), "until": wa[1].isoformat()},
        "window_b": {"since": wb[0].isoformat(), "until": wb[1].isoformat()},
        "tag": tag,
        "added_in_b": {
            "resources": [_r(r) for r in _apply(diff["added_in_b"]["resources"])],
            "initiatives": [_i(i) for i in diff["added_in_b"]["initiatives"]],
        },
        "only_in_a": {
            "resources": [_r(r) for r in _apply(diff["only_in_a"]["resources"])],
            "initiatives": [_i(i) for i in diff["only_in_a"]["initiatives"]],
        },
    }
    return json.dumps(payload, indent=2) + "\n"


def _condense_line(r: Resource) -> str:
    """Render one resource as a single-line condensed entry.

    Format (ledger D05-2 — one line per resource, all tags in one column):
        [priority] tag1,tag2  YYYY-MM-DD  "Title" <url>  — takeaway first 80 chars…
    """
    prio = r.priority or "?"
    tags = ",".join(r.tags) if r.tags else "-"
    date_str = r.added.isoformat()
    takeaway = (r.takeaway or "").strip().replace("\n", " ")
    if len(takeaway) > 80:
        takeaway = takeaway[:80].rstrip() + "…"
    suffix = f"  — {takeaway}" if takeaway else ""
    return f'[{prio}] {tags}  {date_str}  "{r.title}" <{r.url}>{suffix}'


def _dedup_sorted(
    resources: list[Resource], sort_by: str
) -> list[Resource]:
    """Return a deduplicated, sorted list of resources (ignoring tag grouping)."""
    seen: set[tuple[str, str, str]] = set()
    ordered: list[Resource] = []
    for r in sorted(resources, key=_sort_key(sort_by)):
        key = (r.file, r.url, r.title)
        if key in seen:
            continue
        seen.add(key)
        ordered.append(r)
    return ordered


def format_condensed(
    initiatives: list[Initiative],
    resources: list[Resource],
    since: date,
    until: date,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    """Condensed format: one line per unique resource (D05-2).

    `--limit` is applied as a flat total-N cap AFTER dedup (D05-3), unlike the
    per-tag cap used by markdown/json formats.
    """
    ordered = _dedup_sorted(resources, sort_by)
    if limit is not None:
        ordered = ordered[:limit]
    lines = [_condense_line(r) for r in ordered]
    return ("\n".join(lines) + "\n") if lines else ""


def format_condensed_diff(
    diff: dict,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    """Condensed diff: `+ ` for added-in-B, `- ` for only-in-A.

    `--limit` applies per side (not per tag), consistent with the flat-limit
    decision in D05-3.
    """
    def _side(resources: list[Resource], prefix: str) -> list[str]:
        ordered = _dedup_sorted(resources, sort_by)
        if limit is not None:
            ordered = ordered[:limit]
        return [f"{prefix} {_condense_line(r)}" for r in ordered]

    lines = _side(diff["added_in_b"]["resources"], "+") + \
            _side(diff["only_in_a"]["resources"], "-")
    return ("\n".join(lines) + "\n") if lines else ""


def format_json(
    initiatives: list[Initiative],
    resources: list[Resource],
    since: date,
    until: date,
    tag: str | None,
    sort_by: str = "priority",
    limit: int | None = None,
) -> str:
    grouped = _group_by_tag(resources, sort_by=sort_by, limit=limit)
    payload = {
        "range": {"since": since.isoformat(), "until": until.isoformat()},
        "tag": tag,
        "initiatives": [
            {
                "id": i.id,
                "title": i.title,
                "status": i.status,
                "owner": i.owner,
                "started": i.started.isoformat(),
                "related_resources": list(i.related_resources),
                "file": i.file,
            }
            for i in initiatives
        ],
        "resources_by_tag": {
            t: [
                {
                    "title": r.title,
                    "url": r.url,
                    "source": r.source,
                    "priority": r.priority,
                    "status": r.status,
                    "added": r.added.isoformat(),
                    "tags": list(r.tags),
                    "takeaway": r.takeaway,
                    "file": r.file,
                }
                for r in items
            ]
            for t, items in grouped.items()
        },
    }
    return json.dumps(payload, indent=2) + "\n"
