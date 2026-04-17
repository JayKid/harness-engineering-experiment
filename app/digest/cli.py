"""CLI entry point for `digest`."""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

from digest.formatter import (
    SORT_KEYS,
    DigestUsageError,
    compute_diff,
    filter_initiatives,
    filter_resources,
    format_condensed,
    format_condensed_diff,
    format_json,
    format_json_diff,
    format_markdown,
    format_markdown_diff,
)
from digest.parser import DigestParseError, iter_initiatives, iter_resources
from digest.repo import RepoNotFoundError, find_repo_root
from digest.trace import Tracer


def _parse_iso_date(s: str) -> date:
    try:
        y, m, d = (int(p) for p in s.split("-"))
        return date(y, m, d)
    except (ValueError, AttributeError) as e:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD, got {s!r}") from e


def _parse_window(s: str) -> tuple[date, date]:
    """Parse 'YYYY-MM-DD..YYYY-MM-DD' (inclusive start, inclusive end)."""
    if ".." not in s:
        raise argparse.ArgumentTypeError(
            f"window must be YYYY-MM-DD..YYYY-MM-DD, got {s!r}"
        )
    start_s, _, end_s = s.partition("..")
    try:
        start = _parse_iso_date(start_s)
        end = _parse_iso_date(end_s)
    except argparse.ArgumentTypeError:
        raise
    if start > end:
        raise argparse.ArgumentTypeError(
            f"window start {start_s} is after end {end_s}"
        )
    return (start, end)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="digest",
        description=(
            "Produce a markdown (or JSON) digest of resources and initiatives "
            "added to a project-dieci repo since a given date."
        ),
    )
    window = p.add_mutually_exclusive_group()
    window.add_argument(
        "--since",
        type=_parse_iso_date,
        metavar="YYYY-MM-DD",
        help="Include entries with added >= this date (inclusive).",
    )
    window.add_argument(
        "--last-week",
        action="store_true",
        help="Shorthand for --since (today - 7 days).",
    )
    window.add_argument(
        "--diff",
        nargs=2,
        type=_parse_window,
        metavar=("WINDOW_A", "WINDOW_B"),
        help=(
            "Compare two windows (YYYY-MM-DD..YYYY-MM-DD). "
            "Shows resources/initiatives only in A and those added in B."
        ),
    )
    p.add_argument(
        "--tag",
        metavar="TAG",
        help="Filter resources to those including this tag.",
    )
    p.add_argument(
        "--format",
        choices=("markdown", "json", "condensed"),
        default="markdown",
        help="Output format. Default: markdown. Condensed = one line per resource.",
    )
    p.add_argument(
        "--sort",
        choices=SORT_KEYS,
        default="priority",
        help="Sort order for resources within each tag group. Default: priority.",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        metavar="N",
        help="Limit resources per tag (per section in --diff mode). Default: no limit.",
    )
    p.add_argument(
        "--trace",
        action="store_true",
        help="Emit JSON-lines trace events to stderr. See docs/TRACE_SCHEMA.md.",
    )
    p.add_argument(
        "--exclude-tag",
        action="append",
        default=None,
        metavar="TAG",
        help=(
            "Repeatable. Exclude resources with this tag "
            "(pass the flag once per tag to exclude). "
            "Applied after --tag inclusion (ledger D04-2). "
            "Case-sensitive match on resource tag values."
        ),
    )
    p.add_argument(
        "--author",
        default=None,
        metavar="USER",
        help=(
            "Filter initiatives by owner (case-insensitive; ledger D04-1). "
            "Does not affect resources (they have no author field)."
        ),
    )
    p.add_argument(
        "--repo",
        type=Path,
        metavar="PATH",
        help="Path to the project-dieci repo root. Default: auto-detect.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    tracer = Tracer(enabled=bool(args.trace), stream=sys.stderr)

    # resolve window(s)
    today = date.today()
    diff_windows: tuple[tuple[date, date], tuple[date, date]] | None = None
    if args.diff:
        diff_windows = (args.diff[0], args.diff[1])
        since = until = None  # unused in diff path
    elif args.last_week:
        since = today - timedelta(days=7)
        until = today
    elif args.since:
        since = args.since
        until = today
    else:
        # Default (see ledger D00-1): last 7 days.
        since = today - timedelta(days=7)
        until = today

    # resolve repo
    try:
        repo_root = args.repo.resolve() if args.repo else find_repo_root()
    except RepoNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not (repo_root / "resources").is_dir() or not (repo_root / "initiatives").is_dir():
        print(
            f"error: {repo_root} does not look like a project-dieci repo "
            "(missing resources/ or initiatives/).",
            file=sys.stderr,
        )
        return 2

    try:
        resources = list(iter_resources(repo_root, tracer=tracer))
        initiatives = list(iter_initiatives(repo_root, tracer=tracer))
    except DigestParseError as e:
        print(f"error: {e}", file=sys.stderr)
        return 3

    if args.limit is not None and args.limit < 1:
        print(f"error: --limit must be a positive integer, got {args.limit}", file=sys.stderr)
        return 2

    if args.tag is not None:
        tracer.emit("filter.applied", kind="tag", value=args.tag)
    if args.exclude_tag:
        tracer.emit("filter.applied", kind="exclude_tag", value=args.exclude_tag)
    if args.author is not None:
        tracer.emit("filter.applied", kind="author", value=args.author)
    if args.limit is not None:
        tracer.emit("filter.applied", kind="limit", value=args.limit)
    tracer.emit("filter.applied", kind="sort", value=args.sort)

    if diff_windows is not None:
        try:
            diff = compute_diff(
                resources, initiatives, diff_windows[0], diff_windows[1], args.tag,
                exclude_tags=args.exclude_tag, author=args.author,
            )
        except DigestUsageError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        tracer.emit(
            "diff.computed",
            window_a=[diff_windows[0][0].isoformat(), diff_windows[0][1].isoformat()],
            window_b=[diff_windows[1][0].isoformat(), diff_windows[1][1].isoformat()],
            added_in_b=len(diff["added_in_b"]["resources"]) + len(diff["added_in_b"]["initiatives"]),
            only_in_a=len(diff["only_in_a"]["resources"]) + len(diff["only_in_a"]["initiatives"]),
        )
        if args.format == "markdown":
            output = format_markdown_diff(diff, args.tag, sort_by=args.sort, limit=args.limit)
        elif args.format == "condensed":
            output = format_condensed_diff(diff, args.tag, sort_by=args.sort, limit=args.limit)
        else:
            output = format_json_diff(diff, args.tag, sort_by=args.sort, limit=args.limit)
        sys.stdout.write(output)
        tracer.emit("output.written", format=args.format, bytes=len(output))
        return 0

    tracer.emit("filter.applied", kind="since", value=since.isoformat())
    tracer.emit("filter.applied", kind="until", value=until.isoformat())

    resources = filter_resources(
        resources, since, until, args.tag, exclude_tags=args.exclude_tag,
    )
    initiatives_in_range = filter_initiatives(
        initiatives, since, until, author=args.author,
    )
    # Ledger D00-2: when --tag is set, initiatives are suppressed.
    if args.tag is not None:
        initiatives_in_range = []

    if args.format == "markdown":
        output = format_markdown(
            initiatives_in_range, resources, since, until, args.tag,
            sort_by=args.sort, limit=args.limit,
        )
    elif args.format == "condensed":
        output = format_condensed(
            initiatives_in_range, resources, since, until, args.tag,
            sort_by=args.sort, limit=args.limit,
        )
    else:
        output = format_json(
            initiatives_in_range, resources, since, until, args.tag,
            sort_by=args.sort, limit=args.limit,
        )

    sys.stdout.write(output)
    tracer.emit("output.written", format=args.format, bytes=len(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
