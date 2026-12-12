"""Tests for the read-only host/lab environment inspector."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "inspect_vbox_env.py"
FIXTURES = ROOT / "scripts" / "tests" / "fixtures" / "inspect"


class InspectEnvTests(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_inspect_offline_gns3_headless_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_path = Path(temp) / "env.json"
            res = self.run_script("--fixtures", str(FIXTURES), "--out", str(out_path))
            self.assertEqual(res.returncode, 0, res.stderr)
            report = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertTrue(report["readOnly"])
            self.assertFalse(report["invokesMutation"])
            self.assertEqual(report["host"]["virtualboxVersion"], "7.2.22r168469")
            self.assertEqual(report["host"]["displayMode"], "headless")
            self.assertEqual(report["virtualbox"]["registeredCount"], 2)
            self.assertEqual(report["virtualbox"]["runningCount"], 1)
            self.assertTrue(report["gns3"]["detected"])
            self.assertEqual(report["gns3"]["projectCount"], 3)
            self.assertEqual(report["detectedClients"], ["antigravity", "opencode", "claude-code"])
            draft = report["suggestedProfileDraft"]
            self.assertEqual(draft["workflow"]["taskClass"], "gns3_lab")
            self.assertEqual(draft["workflow"]["labType"], "gns3")
            self.assertEqual(draft["host"]["displayMode"], "headless")
            self.assertFalse(draft["safety"]["allowGuestCredentials"])


if __name__ == "__main__":
    unittest.main()
