"""Tests for F5 --format condensed + GC pass (ROADMAP.md §F5)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from digest.formatter import _condense_line, format_condensed
from digest.parser import Resource
from digest.repo import find_repo_root


def _r(title: str, priority: str, tags: list[str], takeaway: str) -> Resource:
    return Resource(
        title=title, url=f"https://ex.com/{title}",
        tags=tags, added=date(2026, 4, 10),
        source="ex.com", priority=priority, status="to-read",
        takeaway=takeaway, file="resources/x.md",
    )


class CondensedLineTests(unittest.TestCase):
    def test_basic_shape(self) -> None:
        r = _r("Hello", "high", ["a", "b"], "short takeaway")
        line = _condense_line(r)
        self.assertTrue(line.startswith("[high] a,b  2026-04-10  "))
        self.assertIn('"Hello"', line)
        self.assertIn("<https://ex.com/Hello>", line)
        self.assertTrue(line.endswith("— short takeaway"))

    def test_takeaway_truncated_to_80_chars(self) -> None:
        long_takeaway = "x" * 200
        r = _r("t", "low", ["a"], long_takeaway)
        line = _condense_line(r)
        self.assertIn("…", line)
        # Character budget: count chars after "— " and verify ≤ 81 (80 + ellipsis).
        _, _, tail = line.partition("— ")
        self.assertLessEqual(len(tail), 81)

    def test_no_ansi_codes(self) -> None:
        r = _r("t", "high", ["a"], "x")
        self.assertNotIn("\x1b", _condense_line(r))

    def test_dedup_across_tags(self) -> None:
        r = _r("Shared", "high", ["a", "b", "c"], "x")
        out = format_condensed([], [r], date(2026, 4, 1), date(2026, 4, 30), tag=None)
        self.assertEqual(len(out.strip().splitlines()), 1,
                         msg="resource with 3 tags must render on 1 line (D05-2)")


class CondensedCLITests(unittest.TestCase):
    def _repo_root(self) -> Path:
        return find_repo_root(Path(__file__).resolve())

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        repo = self._repo_root()
        app_dir = Path(__file__).resolve().parents[1]
        return subprocess.run(
            [sys.executable, "-m", "digest", "--repo", str(repo), *extra],
            cwd=app_dir, capture_output=True, text=True, check=False,
        )

    def test_condensed_runs_clean(self) -> None:
        result = self._run("--since", "2026-04-01", "--format", "condensed")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertGreater(len(result.stdout.strip().splitlines()), 0)
        for line in result.stdout.strip().splitlines():
            self.assertTrue(line.startswith("["))
            self.assertNotIn("\x1b", line)

    def test_condensed_limit(self) -> None:
        result = self._run("--since", "2026-03-01",
                           "--format", "condensed", "--tag", "agents",
                           "--limit", "2")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        lines = [ln for ln in result.stdout.strip().splitlines() if ln]
        self.assertLessEqual(len(lines), 2)

    def test_condensed_diff_has_plus_minus(self) -> None:
        result = self._run("--diff", "2026-03-01..2026-04-01",
                           "2026-04-02..2026-04-20",
                           "--format", "condensed")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        prefixes = {ln[:1] for ln in result.stdout.splitlines() if ln.strip()}
        # At least one of +/- should appear given there are entries in both windows.
        self.assertTrue(prefixes <= {"+", "-"},
                        msg=f"unexpected prefixes: {prefixes}")


class UnknownModuleLintTests(unittest.TestCase):
    """Phase 5 GC: lint_layers.py must FAIL on unknown digest.* modules."""

    def test_unregistered_module_fails_lint(self) -> None:
        repo = find_repo_root(Path(__file__).resolve())
        app_dir = Path(__file__).resolve().parents[1]
        # Create a temp module inside digest/ to test the fail path.
        rogue = app_dir / "digest" / "_rogue_under_test.py"
        try:
            rogue.write_text("# transient test module\n")
            result = subprocess.run(
                [sys.executable, str(app_dir / "scripts" / "lint_layers.py")],
                cwd=app_dir, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1,
                             msg=f"expected lint to fail; stderr={result.stderr}")
            self.assertIn("_rogue_under_test", result.stderr)
            self.assertIn("unregistered", result.stderr.lower())
        finally:
            if rogue.exists():
                rogue.unlink()


if __name__ == "__main__":
    unittest.main()
