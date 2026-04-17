"""Tests for F3 --trace (ROADMAP.md §F3, exec-plan docs/exec-plans/F3-trace.md)."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from digest.repo import find_repo_root
from digest.trace import Tracer


class TracerUnitTests(unittest.TestCase):
    def test_disabled_is_noop(self) -> None:
        buf = io.StringIO()
        t = Tracer(enabled=False, stream=buf)
        t.emit("something.happened", foo=1)
        self.assertEqual(buf.getvalue(), "")

    def test_enabled_emits_one_json_line_per_event(self) -> None:
        buf = io.StringIO()
        t = Tracer(enabled=True, stream=buf)
        t.emit("a.start", x=1)
        t.emit("a.ok", x=1, duration_ms=5)
        out = buf.getvalue().rstrip().splitlines()
        self.assertEqual(len(out), 2)
        for line in out:
            obj = json.loads(line)
            self.assertIn("ts", obj)
            self.assertIn("event", obj)
            self.assertEqual(obj["x"], 1)

    def test_time_block_emits_ok_with_duration(self) -> None:
        buf = io.StringIO()
        t = Tracer(enabled=True, stream=buf)
        with t.time_block("thing", name="x"):
            pass
        obj = json.loads(buf.getvalue().strip())
        self.assertEqual(obj["event"], "thing.ok")
        self.assertIn("duration_ms", obj)
        self.assertEqual(obj["name"], "x")

    def test_time_block_on_exception_emits_error_and_reraises(self) -> None:
        buf = io.StringIO()
        t = Tracer(enabled=True, stream=buf)
        with self.assertRaises(RuntimeError):
            with t.time_block("thing", name="x"):
                raise RuntimeError("boom")
        obj = json.loads(buf.getvalue().strip())
        self.assertEqual(obj["event"], "thing.error")
        self.assertEqual(obj["error"], "boom")


class TraceCLITests(unittest.TestCase):
    def _repo_root(self) -> Path:
        return find_repo_root(Path(__file__).resolve())

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        repo = self._repo_root()
        app_dir = Path(__file__).resolve().parents[1]
        return subprocess.run(
            [sys.executable, "-m", "digest", "--repo", str(repo), *extra],
            cwd=app_dir, capture_output=True, text=True, check=False,
        )

    def test_trace_off_stderr_empty_on_happy_path(self) -> None:
        result = self._run("--last-week")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")

    def test_trace_on_emits_parseable_jsonl(self) -> None:
        result = self._run("--trace", "--last-week")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        lines = [ln for ln in result.stderr.splitlines() if ln.strip()]
        self.assertGreater(len(lines), 0, "expected trace events on stderr")
        events = []
        for line in lines:
            obj = json.loads(line)
            self.assertIn("ts", obj)
            self.assertIn("event", obj)
            events.append(obj["event"])
        expected_any = {"parse.file.start", "parse.file.ok", "output.written"}
        self.assertTrue(
            expected_any.issubset(set(events)),
            f"missing expected events: {expected_any - set(events)}",
        )

    def test_trace_on_with_diff_emits_diff_computed(self) -> None:
        result = self._run(
            "--trace",
            "--diff", "2026-03-01..2026-04-01", "2026-04-02..2026-04-20",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        events = [json.loads(ln)["event"]
                  for ln in result.stderr.splitlines() if ln.strip()]
        self.assertIn("diff.computed", events)


if __name__ == "__main__":
    unittest.main()
