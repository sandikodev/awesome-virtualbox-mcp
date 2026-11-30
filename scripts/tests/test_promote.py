"""Tests for review-only candidate promotion."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "promote_candidate.py"
INDEX = ROOT / "data" / "servers.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class PromoteTests(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def write_candidates(self, path: Path) -> None:
        payload = {
            "asOf": "2026-11-30",
            "candidates": [
                {
                    "repo": "example/clean-vbox-mcp",
                    "url": "https://github.com/example/clean-vbox-mcp",
                    "description": "A reviewed VirtualBox MCP candidate",
                    "pushedAt": "2026-11-29",
                    "license": "MIT",
                    "stars": 3,
                    "status": "new_review",
                    "riskFlags": [],
                },
                {
                    "repo": "example/risky-vbox-mcp",
                    "url": "https://github.com/example/risky-vbox-mcp",
                    "description": "An unreviewed candidate",
                    "pushedAt": "2026-11-29",
                    "license": None,
                    "stars": 1,
                    "status": "new_review",
                    "riskFlags": ["license_unknown"],
                },
                {
                    "repo": "chryaner/mcp-virtualbox",
                    "url": "https://github.com/chryaner/mcp-virtualbox",
                    "description": "Already curated",
                    "pushedAt": "2026-11-26",
                    "license": "MIT",
                    "stars": 9,
                    "status": "known",
                    "riskFlags": [],
                },
            ],
        }
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def test_clean_candidate_produces_diff_without_editing_index(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            index = root / "servers.json"
            shutil.copyfile(INDEX, index)
            before = digest(index)
            candidates = root / "candidates.json"
            self.write_candidates(candidates)
            proposed = root / "proposed.json"

            result = self.run_script(
                "--candidate",
                "example/clean-vbox-mcp",
                "--candidates",
                str(candidates),
                "--index",
                str(index),
                "--out",
                str(proposed),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("+++", result.stdout)
            self.assertIn("example/clean-vbox-mcp", result.stdout)
            self.assertIn("Curated index unchanged", result.stdout)
            self.assertNotIn("\\u2192", result.stdout)
            self.assertEqual(digest(index), before)

            data = json.loads(proposed.read_text(encoding="utf-8"))
            entry = data["servers"][-1]
            self.assertEqual(entry["repo"], "example/clean-vbox-mcp")
            self.assertEqual(entry["license"], "MIT")
            self.assertEqual(entry["lastChecked"], "2026-11-30")
            self.assertTrue(all(value is False for value in entry["features"].values()))
            self.assertIn("not yet verified", entry["blindspots"][0])

    def test_weak_known_and_curated_candidates_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            index = root / "servers.json"
            shutil.copyfile(INDEX, index)
            before = digest(index)
            candidates = root / "candidates.json"
            self.write_candidates(candidates)

            risky = self.run_script(
                "--candidate",
                "example/risky-vbox-mcp",
                "--candidates",
                str(candidates),
                "--index",
                str(index),
            )
            self.assertEqual(risky.returncode, 1)
            self.assertIn("license_unknown", risky.stderr)

            known = self.run_script(
                "--candidate",
                "chryaner/mcp-virtualbox",
                "--candidates",
                str(candidates),
                "--index",
                str(index),
            )
            self.assertEqual(known.returncode, 1)
            self.assertIn("not 'new_review'", known.stderr)

            same_path = self.run_script(
                "--candidate",
                "example/clean-vbox-mcp",
                "--candidates",
                str(candidates),
                "--index",
                str(index),
                "--out",
                str(index),
            )
            self.assertEqual(same_path.returncode, 1)
            self.assertIn("must not be the curated index", same_path.stderr)
            self.assertEqual(digest(index), before)


if __name__ == "__main__":
    unittest.main()
