"""Tests for F2 --sort and --limit (ROADMAP.md §F2)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

from digest.formatter import _group_by_tag, _sort_key
from digest.parser import Resource
from digest.repo import find_repo_root


def _r(title: str, priority: str, added: date, tags: list[str] | None = None) -> Resource:
    return Resource(
        title=title, url=f"https://ex.com/{title}",
        tags=tags or ["t"], added=added,
        source="ex.com", priority=priority, status="to-read",
        takeaway="x", file="resources/x.md",
    )


class SortKeyTests(unittest.TestCase):
    def test_sort_by_date_newest_first_stable_by_title(self) -> None:
        rs = [
            _r("B", "high", date(2026, 4, 1)),
            _r("A", "high", date(2026, 4, 5)),
            _r("C", "low",  date(2026, 4, 5)),
        ]
        key = _sort_key("date")
        titles = [r.title for r in sorted(rs, key=key)]
        self.assertEqual(titles, ["A", "C", "B"])

    def test_sort_by_priority_then_date(self) -> None:
        rs = [
            _r("old-high", "high",   date(2026, 3, 1)),
            _r("new-low",  "low",    date(2026, 4, 10)),
            _r("new-med",  "medium", date(2026, 4, 10)),
            _r("new-high", "high",   date(2026, 4, 10)),
        ]
        key = _sort_key("priority")
        titles = [r.title for r in sorted(rs, key=key)]
        self.assertEqual(titles, ["new-high", "old-high", "new-med", "new-low"])

    def test_sort_by_title_case_insensitive(self) -> None:
        rs = [
            _r("beta", "high", date(2026, 4, 1)),
            _r("Alpha", "high", date(2026, 4, 1)),
            _r("charlie", "high", date(2026, 4, 1)),
        ]
        key = _sort_key("title")
        titles = [r.title for r in sorted(rs, key=key)]
        self.assertEqual(titles, ["Alpha", "beta", "charlie"])


class GroupByTagTests(unittest.TestCase):
    def test_limit_applies_per_tag(self) -> None:
        rs = [
            _r("a", "high", date(2026, 4, 1), ["x"]),
            _r("b", "high", date(2026, 4, 1), ["x"]),
            _r("c", "high", date(2026, 4, 1), ["x"]),
            _r("d", "high", date(2026, 4, 1), ["y"]),
            _r("e", "high", date(2026, 4, 1), ["y"]),
        ]
        grouped = _group_by_tag(rs, limit=2)
        self.assertEqual(len(grouped["x"]), 2)
        self.assertEqual(len(grouped["y"]), 2)


class SortLimitCLITests(unittest.TestCase):
    def _repo_root(self) -> Path:
        return find_repo_root(Path(__file__).resolve())

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        repo = self._repo_root()
        app_dir = Path(__file__).resolve().parents[1]
        return subprocess.run(
            [sys.executable, "-m", "digest", "--repo", str(repo), *extra],
            cwd=app_dir, capture_output=True, text=True, check=False,
        )

    def test_sort_date(self) -> None:
        result = self._run("--since", "2026-04-01", "--sort", "date")
        self.assertEqual(result.returncode, 0, msg=result.stderr)

    def test_sort_priority(self) -> None:
        result = self._run("--since", "2026-04-01", "--sort", "priority")
        self.assertEqual(result.returncode, 0)

    def test_sort_title(self) -> None:
        result = self._run("--since", "2026-04-01", "--sort", "title")
        self.assertEqual(result.returncode, 0)

    def test_invalid_sort_exits_two(self) -> None:
        result = self._run("--since", "2026-04-01", "--sort", "xyz")
        self.assertEqual(result.returncode, 2)

    def test_limit_applies(self) -> None:
        # With a large enough --since, the "agents" tag has > 2 entries in the
        # project-dieci repo; --limit 2 caps it.
        result = self._run(
            "--since", "2026-03-01", "--sort", "date", "--limit", "2",
            "--format", "json", "--tag", "agents",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["resources_by_tag"]["agents"]), 2)

    def test_limit_non_positive_exits_non_zero(self) -> None:
        result = self._run("--since", "2026-04-01", "--limit", "0")
        self.assertEqual(result.returncode, 2)

    def test_limit_with_diff(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--sort", "date", "--limit", "3", "--format", "json",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        # No tag bucket may exceed 3 since we're limit-per-(section, tag).
        # JSON shape flattens post-sort, so we assert ≤ 3 per side's resources
        # only indirectly via the underlying grouping — count per-tag in
        # markdown instead.
        md = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--sort", "date", "--limit", "3",
        )
        self.assertEqual(md.returncode, 0, msg=md.stderr)
        # Any line like "### <tag> (N new)" must have N ≤ 3.
        for m in re.finditer(r"### [\w-]+ \((\d+) new\)", md.stdout):
            self.assertLessEqual(int(m.group(1)), 3)


if __name__ == "__main__":
    unittest.main()
