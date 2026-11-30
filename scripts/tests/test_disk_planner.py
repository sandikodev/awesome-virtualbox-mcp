"""Tests for the read-only disk-expansion planner."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "plan_disk_expansion.py"
BEFORE = ROOT / "scripts" / "tests" / "fixtures" / "disk" / "before"
AFTER = ROOT / "scripts" / "tests" / "fixtures" / "disk" / "after"
VM = "79337b7d-b1eb-49c0-ab69-695c02def056"


class DiskPlannerTests(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_diagnosis_is_read_only_and_parses_disks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            result = self.run_script(
                "diagnose", "--vm-uuid", VM, "--fixtures", str(BEFORE), "--out-dir", str(out)
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            files = list(out.glob("diagnosis-*.json"))
            self.assertEqual(len(files), 1)
            data = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertTrue(data["readOnly"])
            self.assertFalse(data["invokesMutation"])
            self.assertEqual(data["state"], "poweredoff")
            self.assertEqual(data["snapshotCount"], 1)
            self.assertEqual(len(data["disks"]), 1)
            self.assertEqual(data["disks"][0]["capacityMb"], 40960)
            for command in data["commands"]:
                self.assertIn("showvminfo" if "showvminfo" in command["command"] else "list", command["command"])

    def test_plan_requires_approval_and_never_passes_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            diag = self.run_script(
                "diagnose", "--vm-uuid", VM, "--fixtures", str(BEFORE), "--out-dir", str(out)
            )
            self.assertEqual(diag.returncode, 0, diag.stderr)
            diagnosis = list(out.glob("diagnosis-*.json"))[0]
            planned = self.run_script(
                "plan",
                "--diagnosis",
                str(diagnosis),
                "--guest-os",
                "windows",
                "--storage-action",
                "expanded_vhd",
                "--out-dir",
                str(out),
            )
            self.assertEqual(planned.returncode, 0, planned.stderr)
            plan = json.loads(list(out.glob("disk-*.json"))[0].read_text(encoding="utf-8"))
            self.assertTrue(plan["extensionPackIsNotTheFix"])
            self.assertFalse(plan["credentialsInArguments"])
            self.assertTrue(plan["guestExecutionRequiresSelectedMcp"])
            self.assertTrue(plan["snapshotWarning"])
            mutating = [step for step in plan["steps"] if step["mutation"]]
            self.assertEqual(len(mutating), 2)
            self.assertTrue(all(step["requiresApproval"] for step in mutating))
            self.assertTrue(
                all(
                    step["approvalId"] == f"{plan['id']}-{step['id']}"
                    for step in mutating
                )
            )
            self.assertTrue(
                all(step["approvalId"] is None for step in plan["steps"] if not step["mutation"])
            )
            serialized = json.dumps(plan).lower()
            for word in ("password", "secret", "token"):
                self.assertNotIn(word, serialized)

    def test_verify_detects_host_capacity_change(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            diag = self.run_script(
                "diagnose", "--vm-uuid", VM, "--fixtures", str(BEFORE), "--out-dir", str(out)
            )
            diagnosis = list(out.glob("diagnosis-*.json"))[0]
            planned = self.run_script(
                "plan", "--diagnosis", str(diagnosis), "--out-dir", str(out)
            )
            self.assertEqual(planned.returncode, 0, planned.stderr)
            plan_file = list(out.glob("disk-*.json"))[0]
            checked = self.run_script(
                "verify", "--plan", str(plan_file), "--fixtures", str(AFTER), "--out-dir", str(out)
            )
            self.assertEqual(checked.returncode, 0, checked.stderr)
            report = json.loads(list(out.glob("verification-*.json"))[0].read_text(encoding="utf-8"))
            self.assertEqual(report["verdict"], "host_changed")
            self.assertEqual(report["hostCapacityChanges"][0]["before"], 40960)
            self.assertEqual(report["hostCapacityChanges"][0]["after"], 81920)
            self.assertTrue(report["guestVerificationRequired"])


if __name__ == "__main__":
    unittest.main()
