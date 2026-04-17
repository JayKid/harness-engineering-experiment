"""Tests for F1 --diff (see ROADMAP.md §F1, exec-plan at docs/exec-plans/F1-diff.md)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

from digest.formatter import DigestUsageError, compute_diff
from digest.parser import Initiative, Resource
from digest.repo import find_repo_root


def _r(title: str, added: date, tags: list[str], file: str = "resources/x.md") -> Resource:
    return Resource(
        title=title,
        url=f"https://ex.com/{title.replace(' ', '-')}",
        tags=tags,
        added=added,
        source="ex.com",
        priority="high",
        status="to-read",
        takeaway=f"takeaway for {title}",
        file=file,
    )


def _i(id_: str, started: date, owner: str = "alice") -> Initiative:
    return Initiative(
        id=id_,
        title=f"Initiative {id_}",
        status="in-progress",
        started=started,
        owner=owner,
        related_resources=[],
        file=f"initiatives/{id_}/README.md",
    )


class ComputeDiffTests(unittest.TestCase):
    def test_two_windows_no_overlap(self) -> None:
        resources = [
            _r("Alpha", date(2026, 4, 3), ["x"]),        # window A only
            _r("Beta", date(2026, 4, 5), ["x"]),         # window A only
            _r("Gamma", date(2026, 4, 10), ["y"]),       # window B only (new)
        ]
        initiatives = [
            _i("001", date(2026, 4, 2)),  # A only
            _i("002", date(2026, 4, 11)), # B only
        ]
        wa = (date(2026, 4, 1), date(2026, 4, 7))
        wb = (date(2026, 4, 8), date(2026, 4, 14))
        result = compute_diff(resources, initiatives, wa, wb, tag=None)

        self.assertEqual([r.title for r in result["added_in_b"]["resources"]], ["Gamma"])
        self.assertEqual([r.title for r in result["only_in_a"]["resources"]], ["Alpha", "Beta"])
        self.assertEqual([i.id for i in result["added_in_b"]["initiatives"]], ["002"])
        self.assertEqual([i.id for i in result["only_in_a"]["initiatives"]], ["001"])

    def test_resource_in_both_windows_not_diffed(self) -> None:
        r_same = _r("Shared", date(2026, 4, 3), ["x"])
        r_b = _r("Shared", date(2026, 4, 10), ["x"])  # same (file, url, title)
        resources = [r_same, r_b]
        wa = (date(2026, 4, 1), date(2026, 4, 7))
        wb = (date(2026, 4, 8), date(2026, 4, 14))
        result = compute_diff(resources, [], wa, wb, tag=None)
        self.assertEqual([r.title for r in result["added_in_b"]["resources"]], [])
        self.assertEqual([r.title for r in result["only_in_a"]["resources"]], [])

    def test_tag_filter_applies_to_both_sides(self) -> None:
        resources = [
            _r("A-x", date(2026, 4, 3), ["x"]),
            _r("A-y", date(2026, 4, 3), ["y"]),
            _r("B-x", date(2026, 4, 10), ["x"]),
            _r("B-y", date(2026, 4, 10), ["y"]),
        ]
        wa = (date(2026, 4, 1), date(2026, 4, 7))
        wb = (date(2026, 4, 8), date(2026, 4, 14))
        result = compute_diff(resources, [], wa, wb, tag="x")
        self.assertEqual([r.title for r in result["added_in_b"]["resources"]], ["B-x"])
        self.assertEqual([r.title for r in result["only_in_a"]["resources"]], ["A-x"])
        self.assertEqual(result["added_in_b"]["initiatives"], [])
        self.assertEqual(result["only_in_a"]["initiatives"], [])

    def test_overlapping_windows_raise(self) -> None:
        wa = (date(2026, 4, 1), date(2026, 4, 10))
        wb = (date(2026, 4, 5), date(2026, 4, 14))
        with self.assertRaises(DigestUsageError):
            compute_diff([], [], wa, wb, tag=None)

    def test_empty_windows_exit_cleanly(self) -> None:
        wa = (date(2026, 4, 1), date(2026, 4, 7))
        wb = (date(2026, 4, 8), date(2026, 4, 14))
        result = compute_diff([], [], wa, wb, tag=None)
        self.assertEqual(result["added_in_b"]["resources"], [])
        self.assertEqual(result["only_in_a"]["resources"], [])


class DiffCLITests(unittest.TestCase):
    def _repo_root(self) -> Path:
        return find_repo_root(Path(__file__).resolve())

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        repo = self._repo_root()
        app_dir = Path(__file__).resolve().parents[1]
        return subprocess.run(
            [sys.executable, "-m", "digest", "--repo", str(repo), *extra],
            cwd=app_dir,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_diff_happy_path_markdown(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20"
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("# Diff:", result.stdout)
        self.assertIn("## Added in window B", result.stdout)
        self.assertIn("## Only in window A", result.stdout)

    def test_diff_happy_path_json(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--format", "json",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("added_in_b", payload)
        self.assertIn("only_in_a", payload)
        self.assertIn("resources", payload["added_in_b"])
        self.assertIn("initiatives", payload["added_in_b"])

    def test_diff_overlap_exits_non_zero(self) -> None:
        result = self._run(
            "--diff", "2026-04-01..2026-04-10", "2026-04-05..2026-04-14"
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("overlap", result.stderr.lower())

    def test_diff_malformed_window(self) -> None:
        result = self._run("--diff", "not-a-date", "2026-04-02..2026-04-20")
        self.assertEqual(result.returncode, 2)

    def test_diff_mutex_with_since(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--since", "2026-04-01",
        )
        self.assertEqual(result.returncode, 2)

    def test_diff_mutex_with_last_week(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--last-week",
        )
        self.assertEqual(result.returncode, 2)

    def test_diff_with_tag_filter(self) -> None:
        result = self._run(
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
            "--tag", "agents",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("tag: `agents`", result.stdout)


if __name__ == "__main__":
    unittest.main()
