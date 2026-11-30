"""Tests for consent-gated provisioning."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "provision_mcp.py"
FIXTURES = ROOT / "scripts" / "tests" / "fixtures" / "provision"


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def plan_hash(plan: dict) -> str:
    copy = {key: value for key, value in plan.items() if key != "planHash"}
    return hashlib.sha256(canonical(copy).encode("utf-8")).hexdigest()


class ProvisionTests(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_plan_pins_commit_and_carries_no_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plans = root / "plans"
            config = root / "opencode.json"
            config.write_text(json.dumps({"mcp": {"servers": {}}}), encoding="utf-8")
            result = self.run_script(
                "plan",
                "--repo",
                "example/mcp-virtualbox",
                "--fixtures",
                str(FIXTURES),
                "--config",
                str(config),
                "--plans-dir",
                str(plans),
                "--install-dir",
                str(root / "servers"),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            plan_files = list(plans.glob("prov-*.json"))
            self.assertEqual(len(plan_files), 1)
            plan = json.loads(plan_files[0].read_text(encoding="utf-8"))
            self.assertEqual(plan["pinnedSha"], "1" * 40)
            self.assertEqual(plan["planHash"], plan_hash(plan))
            self.assertTrue(plan["dryRun"])
            self.assertNotIn("token", canonical(plan).lower())
            self.assertNotIn("password", canonical(plan).lower())
            self.assertIn("git", plan["commands"][0])

    def test_apply_requires_exact_approval_token(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "opencode.json"
            original = {"mcp": {"servers": {}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            plan = {
                "id": "prov-test",
                "configPath": str(config),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["node", "index.js"]},
                "commands": [["python3", "-c", "print('ok')"]],
                "dryRun": False,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path = root / "prov-test.json"
            path.write_text(json.dumps(plan), encoding="utf-8")

            missing = self.run_script("apply", "--plan", str(path))
            self.assertEqual(missing.returncode, 1)
            self.assertIn("explicit --approve", missing.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            wrong = self.run_script("apply", "--plan", str(path), "--approve", "wrong")
            self.assertEqual(wrong.returncode, 1)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            unapproved = self.run_script("apply", "--plan", str(path), "--approve", "prov-test")
            self.assertEqual(unapproved.returncode, 1)
            self.assertIn("plan is not approved", unapproved.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            plan["commands"] = [["python3", "-c", "print('tampered')"]]
            path.write_text(json.dumps(plan), encoding="utf-8")
            tampered = self.run_script("apply", "--plan", str(path), "--approve", "prov-test")
            self.assertEqual(tampered.returncode, 1)
            self.assertIn("hash mismatch", tampered.stderr)

    def test_approve_refuses_an_unconfirmed_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "prov-unconfirmed.json"
            plan = {
                "id": "prov-unconfirmed",
                "configPath": str(root / "opencode.json"),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["<confirm>"]},
                "commands": [],
                "dryRun": True,
                "entryConfirmed": False,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path.write_text(json.dumps(plan), encoding="utf-8")

            result = self.run_script(
                "approve", "--plan", str(path), "--approve", "prov-unconfirmed"
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("entry point is not confirmed", result.stderr)
            self.assertTrue(json.loads(path.read_text(encoding="utf-8"))["dryRun"])

    def test_apply_and_rollback_with_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "opencode.json"
            original = {"mcp": {"servers": {"windows": {"type": "local"}}}}
            config.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
            plans = root / "plans"
            plans.mkdir()
            plan = {
                "id": "prov-apply-test",
                "configPath": str(config),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["node", "index.js"], "environment": {}},
                "commands": [["python3", "-c", "print('ok')"]],
                "dryRun": True,
                "entryConfirmed": True,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path = plans / "prov-apply-test.json"
            path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

            approved = self.run_script(
                "approve", "--plan", str(path), "--approve", "prov-apply-test"
            )
            self.assertEqual(approved.returncode, 0, approved.stderr)
            plan = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(plan["approvedAt"])
            self.assertFalse(plan["dryRun"])
            self.assertEqual(plan["planHash"], plan_hash(plan))

            applied = self.run_script(
                "apply", "--plan", str(path), "--approve", "prov-apply-test", "--plans-dir", str(plans)
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            after = json.loads(config.read_text(encoding="utf-8"))
            self.assertIn("example-mcp-virtualbox", after["mcp"]["servers"])
            self.assertIn("windows", after["mcp"]["servers"])
            self.assertTrue((plans / "logs" / "prov-apply-test.log").exists())

            restored = self.run_script(
                "rollback", "--plan", str(path), "--approve", "prov-apply-test"
            )
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)


if __name__ == "__main__":
    unittest.main()
