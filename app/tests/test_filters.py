"""Tests for F4 --exclude-tag and --author (ROADMAP.md §F4)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

from digest.formatter import filter_initiatives, filter_resources
from digest.parser import Initiative, Resource
from digest.repo import find_repo_root


def _r(title: str, tags: list[str], added: date = date(2026, 4, 10)) -> Resource:
    return Resource(
        title=title, url=f"https://ex.com/{title}",
        tags=tags, added=added,
        source="ex.com", priority="high", status="to-read",
        takeaway="x", file="resources/x.md",
    )


def _i(id_: str, owner: str, started: date = date(2026, 4, 10)) -> Initiative:
    return Initiative(
        id=id_, title=f"Initiative {id_}",
        status="in-progress", started=started, owner=owner,
        related_resources=[], file=f"initiatives/{id_}/README.md",
    )


class ExcludeTagTests(unittest.TestCase):
    def test_single_exclude_drops_matching(self) -> None:
        rs = [_r("a", ["agents"]), _r("b", ["testing"])]
        out = filter_resources(rs, date(2026, 4, 1), date(2026, 4, 30),
                               tag=None, exclude_tags=["agents"])
        self.assertEqual([r.title for r in out], ["b"])

    def test_multiple_exclude_drops_any_match(self) -> None:
        rs = [
            _r("a", ["agents"]),
            _r("b", ["testing"]),
            _r("c", ["mcp"]),
        ]
        out = filter_resources(rs, date(2026, 4, 1), date(2026, 4, 30),
                               tag=None, exclude_tags=["agents", "testing"])
        self.assertEqual([r.title for r in out], ["c"])

    def test_tag_and_exclude_same_empty_result(self) -> None:
        rs = [_r("a", ["agents"])]
        out = filter_resources(rs, date(2026, 4, 1), date(2026, 4, 30),
                               tag="agents", exclude_tags=["agents"])
        self.assertEqual(out, [])

    def test_empty_exclude_is_noop(self) -> None:
        rs = [_r("a", ["x"]), _r("b", ["y"])]
        out = filter_resources(rs, date(2026, 4, 1), date(2026, 4, 30),
                               tag=None, exclude_tags=None)
        self.assertEqual([r.title for r in out], ["a", "b"])


class AuthorFilterTests(unittest.TestCase):
    def test_exact_match(self) -> None:
        inits = [_i("001", "alice"), _i("002", "bob")]
        out = filter_initiatives(inits, date(2026, 4, 1), date(2026, 4, 30),
                                 author="alice")
        self.assertEqual([i.id for i in out], ["001"])

    def test_case_insensitive(self) -> None:
        inits = [_i("001", "Alice"), _i("002", "bob")]
        out = filter_initiatives(inits, date(2026, 4, 1), date(2026, 4, 30),
                                 author="ALICE")
        self.assertEqual([i.id for i in out], ["001"])

    def test_none_matches_all_in_window(self) -> None:
        inits = [_i("001", "alice"), _i("002", "bob")]
        out = filter_initiatives(inits, date(2026, 4, 1), date(2026, 4, 30))
        self.assertEqual(len(out), 2)


class FiltersCLITests(unittest.TestCase):
    def _repo_root(self) -> Path:
        return find_repo_root(Path(__file__).resolve())

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        repo = self._repo_root()
        app_dir = Path(__file__).resolve().parents[1]
        return subprocess.run(
            [sys.executable, "-m", "digest", "--repo", str(repo), *extra],
            cwd=app_dir, capture_output=True, text=True, check=False,
        )

    def test_exclude_tag_cli(self) -> None:
        with_tag = self._run("--since", "2026-03-01", "--tag", "agents",
                             "--format", "json")
        self.assertEqual(with_tag.returncode, 0)
        n_with = len(json.loads(with_tag.stdout)["resources_by_tag"].get("agents", []))
        excluded = self._run("--since", "2026-03-01", "--exclude-tag", "agents",
                             "--format", "json")
        self.assertEqual(excluded.returncode, 0)
        by_tag = json.loads(excluded.stdout)["resources_by_tag"]
        self.assertNotIn("agents", by_tag,
                         msg=f"'agents' should be excluded; got tags: {list(by_tag)}")
        self.assertGreater(n_with, 0)

    def test_multiple_exclude_tag_cli(self) -> None:
        result = self._run("--since", "2026-03-01",
                           "--exclude-tag", "agents",
                           "--exclude-tag", "mcp",
                           "--format", "json")
        self.assertEqual(result.returncode, 0)
        by_tag = json.loads(result.stdout)["resources_by_tag"]
        self.assertNotIn("agents", by_tag)
        self.assertNotIn("mcp", by_tag)

    def test_author_cli(self) -> None:
        # Every initiative in project-dieci is owned by "jose" today.
        result = self._run("--since", "2026-03-01", "--author", "jose",
                           "--format", "json")
        self.assertEqual(result.returncode, 0)
        inits = json.loads(result.stdout)["initiatives"]
        self.assertGreater(len(inits), 0)
        for i in inits:
            self.assertEqual(i["owner"].lower(), "jose")

    def test_author_case_insensitive_cli(self) -> None:
        result = self._run("--since", "2026-03-01", "--author", "JOSE",
                           "--format", "json")
        self.assertEqual(result.returncode, 0)
        inits = json.loads(result.stdout)["initiatives"]
        self.assertGreater(len(inits), 0)

    def test_author_nonexistent_empty(self) -> None:
        result = self._run("--since", "2026-03-01", "--author", "nonesuch",
                           "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["initiatives"], [])

    def test_exclude_with_diff(self) -> None:
        result = self._run("--diff", "2026-03-01..2026-04-01",
                           "2026-04-02..2026-04-20",
                           "--exclude-tag", "agents",
                           "--format", "json")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        for side in ("added_in_b", "only_in_a"):
            for r in payload[side]["resources"]:
                self.assertNotIn("agents", r["tags"])

    def test_tag_and_exclude_same_empty_exit_zero(self) -> None:
        result = self._run("--since", "2026-03-01",
                           "--tag", "agents", "--exclude-tag", "agents",
                           "--format", "json")
        self.assertEqual(result.returncode, 0)

    def test_exclude_tag_with_last_week(self) -> None:
        # Added per Phase 4 multi-persona review (Tester finding, MED).
        result = self._run("--last-week", "--exclude-tag", "agents",
                           "--format", "json")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        by_tag = json.loads(result.stdout)["resources_by_tag"]
        self.assertNotIn("agents", by_tag)

    def test_exclude_tag_does_not_affect_initiatives(self) -> None:
        # Ledger D04-2 says --exclude-tag is non-transitive. Verify by showing
        # initiatives list is identical with/without --exclude-tag.
        baseline = self._run("--since", "2026-03-01", "--format", "json")
        excluded = self._run("--since", "2026-03-01", "--format", "json",
                             "--exclude-tag", "agents")
        self.assertEqual(baseline.returncode, 0)
        self.assertEqual(excluded.returncode, 0)
        b_inits = {(i["id"], i["owner"]) for i in json.loads(baseline.stdout)["initiatives"]}
        e_inits = {(i["id"], i["owner"]) for i in json.loads(excluded.stdout)["initiatives"]}
        self.assertEqual(b_inits, e_inits)

    def test_exclude_tag_empty_string_is_noop(self) -> None:
        # No resource has an empty-string tag; excluding "" should match nothing.
        baseline = self._run("--since", "2026-03-01", "--format", "json")
        with_empty = self._run("--since", "2026-03-01", "--format", "json",
                               "--exclude-tag", "")
        self.assertEqual(baseline.returncode, 0)
        self.assertEqual(with_empty.returncode, 0)
        b_tags = json.loads(baseline.stdout)["resources_by_tag"]
        e_tags = json.loads(with_empty.stdout)["resources_by_tag"]
        self.assertEqual(b_tags.keys(), e_tags.keys())


if __name__ == "__main__":
    unittest.main()
