from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from digest.parser import (
    DigestParseError,
    parse_initiative_file,
    parse_resource_file,
)
from digest.repo import RepoNotFoundError, find_repo_root


HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"


class ParseResourceFileTests(unittest.TestCase):
    def test_parses_two_blocks_with_all_fields(self) -> None:
        path = FIXTURES / "sample_resources.md"
        repo_root = FIXTURES  # treat fixtures dir as the "repo"
        resources = parse_resource_file(path, repo_root)

        self.assertEqual(len(resources), 2)
        r1, r2 = resources

        self.assertEqual(r1.title, "First resource")
        self.assertEqual(r1.url, "https://example.com/first")
        self.assertEqual(r1.source, "example.com")
        self.assertEqual(r1.tags, ["alpha", "beta"])
        self.assertEqual(r1.added, date(2026, 4, 10))
        self.assertEqual(r1.priority, "high")
        self.assertEqual(r1.status, "to-read")
        self.assertIn("First takeaway text", r1.takeaway)
        self.assertIn("multiple lines.", r1.takeaway)
        self.assertEqual(r1.file, "sample_resources.md")

        self.assertEqual(r2.title, "Second resource")
        self.assertEqual(r2.tags, ["beta"])
        self.assertEqual(r2.added, date(2026, 4, 15))
        self.assertEqual(r2.takeaway, "Second takeaway.")

    def test_missing_required_field_raises(self) -> None:
        bad = FIXTURES / "_bad_missing_url.md"
        bad.write_text(
            "# bad\n\n---\n"
            'title: "oops"\n'
            "tags: [x]\n"
            "added: 2026-04-10\n"
            "---\ntakeaway\n",
            encoding="utf-8",
        )
        try:
            with self.assertRaises(DigestParseError) as ctx:
                parse_resource_file(bad, FIXTURES)
            self.assertIn("missing required field 'url'", str(ctx.exception))
        finally:
            bad.unlink(missing_ok=True)


class ParseInitiativeFileTests(unittest.TestCase):
    def test_parses_block_list_related_resources(self) -> None:
        path = FIXTURES / "sample_initiative" / "README.md"
        repo_root = FIXTURES
        initiative = parse_initiative_file(path, repo_root)

        assert initiative is not None  # narrow for type checker
        self.assertEqual(initiative.id, "sample_initiative")
        self.assertEqual(initiative.title, "Sample initiative")
        self.assertEqual(initiative.status, "in-progress")
        self.assertEqual(initiative.owner, "alice")
        self.assertEqual(initiative.started, date(2026, 4, 12))
        self.assertEqual(
            initiative.related_resources,
            ["resources/alpha.md", "resources/beta.md"],
        )

    def test_file_without_frontmatter_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "README.md"
            path.write_text("# just prose\n\nno frontmatter here.\n", encoding="utf-8")
            self.assertIsNone(parse_initiative_file(path, Path(tmp)))


class RepoDiscoveryTests(unittest.TestCase):
    def test_finds_root_from_nested_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "resources").mkdir()
            (root / "initiatives").mkdir()
            nested = root / "a" / "b" / "c"
            nested.mkdir(parents=True)
            self.assertEqual(find_repo_root(nested).resolve(), root.resolve())

    def test_raises_when_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RepoNotFoundError):
                find_repo_root(Path(tmp))


class CLIIntegrationTests(unittest.TestCase):
    """End-to-end: spawn `python -m digest` against this project's real repo."""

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

    def test_last_week_runs_and_exits_zero(self) -> None:
        result = self._run("--last-week")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Weekly research digest", result.stdout)

    def test_since_with_explicit_date(self) -> None:
        result = self._run("--since", "2026-04-01")
        self.assertEqual(result.returncode, 0, msg=result.stderr)

    def test_tag_filter(self) -> None:
        result = self._run("--since", "2026-04-01", "--tag", "agents")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("tag: `agents`", result.stdout)

    def test_json_output_parses(self) -> None:
        result = self._run("--since", "2026-04-01", "--format", "json")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("range", payload)
        self.assertIn("resources_by_tag", payload)

    def test_mutually_exclusive_flags(self) -> None:
        result = self._run("--since", "2026-04-01", "--last-week")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
