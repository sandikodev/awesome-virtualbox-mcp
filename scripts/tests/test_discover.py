"""Tests for read-only discovery."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "discover_candidates.py"
FIXTURES = ROOT / "scripts" / "tests" / "fixtures" / "discovery"
SERVERS = ROOT / "data" / "servers.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DiscoveryTests(unittest.TestCase):
    def run_script(self, fixtures: Path, out_json: Path, out_md: Path) -> subprocess.CompletedProcess[str]:
        env = {key: value for key, value in os.environ.items() if key != "GLAMA_API_KEY"}
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--fixtures",
                str(fixtures),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_classifies_new_known_and_self(self) -> None:
        before = digest(SERVERS)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            result = self.run_script(FIXTURES, output / "candidates.json", output / "report.md")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads((output / "candidates.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["new_review"], 2)
            self.assertEqual(payload["summary"]["known"], 1)
            self.assertEqual(payload["summary"]["excluded_self"], 1)
            repos = {item["repo"] for item in payload["candidates"]}
            self.assertNotIn("example/unrelated", repos)
            self.assertIn("example/new-vbox-mcp", repos)
            self.assertIn("sandraschi/virtualization-mcp", repos)
            self.assertTrue(payload["readOnly"])
            self.assertEqual(payload["snapshotReference"], payload["asOf"])
            report = (output / "report.md").read_text(encoding="utf-8")
            self.assertIn("Nothing here was added", report)
            self.assertIn("Glama attribution", report)
            self.assertIn("https://github.com/example/new-vbox-mcp", report)
            self.assertNotIn("api.github.com/search", report)
        self.assertEqual(digest(SERVERS), before)

    def test_missing_fixture_is_recorded_not_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            partial = output / "fixtures"
            partial.mkdir()
            (partial / "github.json").write_text(
                json.dumps({"items": []}), encoding="utf-8"
            )
            result = self.run_script(partial, output / "candidates.json", output / "report.md")
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads((output / "candidates.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(payload["summary"]["errors"], 1)
            self.assertEqual(payload["sources"]["registry"]["status"], "partial")
            self.assertEqual(payload["summary"]["new_review"], 0)


if __name__ == "__main__":
    unittest.main()
