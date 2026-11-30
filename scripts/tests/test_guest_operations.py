"""Tests for the contract-only guest operations scaffold."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANNER = ROOT / "scripts" / "plan_disk_expansion.py"
SCRIPT = ROOT / "scripts" / "guest_operations.py"
BEFORE = ROOT / "scripts" / "tests" / "fixtures" / "disk" / "before"
VM = "79337b7d-b1eb-49c0-ab69-695c02def056"


class GuestOperationsTests(unittest.TestCase):
    def run_script(self, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def make_plan(self, out: Path) -> Path:
        diagnosis = self.run_script(
            PLANNER,
            "diagnose",
            "--vm-uuid",
            VM,
            "--fixtures",
            str(BEFORE),
            "--out-dir",
            str(out),
        )
        self.assertEqual(diagnosis.returncode, 0, diagnosis.stderr)
        diagnosis_file = next(out.glob("diagnosis-*.json"))
        planned = self.run_script(
            PLANNER,
            "plan",
            "--diagnosis",
            str(diagnosis_file),
            "--guest-os",
            "windows",
            "--storage-action",
            "expanded_vhd",
            "--out-dir",
            str(out),
        )
        self.assertEqual(planned.returncode, 0, planned.stderr)
        return next(out.glob("disk-*.json"))

    def test_contract_is_non_executable_and_approval_bound(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            plan_path = self.make_plan(out)
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            step = next(item for item in plan["steps"] if item["id"] == "h1")

            read_only = self.run_script(
                SCRIPT,
                "contract",
                "--plan",
                str(plan_path),
                "--step",
                "g1",
                "--approve",
                "anything",
            )
            self.assertEqual(read_only.returncode, 1)
            self.assertIn("not an approval-gated mutation", read_only.stderr)

            wrong = self.run_script(
                SCRIPT,
                "contract",
                "--plan",
                str(plan_path),
                "--step",
                "h1",
                "--approve",
                "wrong",
            )
            self.assertEqual(wrong.returncode, 1)
            self.assertIn("approvalId", wrong.stderr)

            valid = self.run_script(
                SCRIPT,
                "contract",
                "--plan",
                str(plan_path),
                "--step",
                "h1",
                "--approve",
                step["approvalId"],
            )
            self.assertEqual(valid.returncode, 0, valid.stderr)
            contract = json.loads(valid.stdout)
            self.assertEqual(contract["stepId"], "h1")
            self.assertEqual(contract["approvalId"], step["approvalId"])
            self.assertFalse(contract["executable"])
            self.assertFalse(contract["credentialsInArguments"])
            self.assertTrue(contract["mutation"])
            command_text = json.dumps(contract["commandTemplate"]).lower()
            for word in ("password", "secret", "token", "credential"):
                self.assertNotIn(word, command_text)

            execute = self.run_script(
                SCRIPT,
                "execute",
                "--plan",
                str(plan_path),
                "--step",
                "h1",
                "--approve",
                step["approvalId"],
            )
            self.assertEqual(execute.returncode, 1)
            self.assertIn("execution layer is not implemented", execute.stderr)


if __name__ == "__main__":
    unittest.main()
